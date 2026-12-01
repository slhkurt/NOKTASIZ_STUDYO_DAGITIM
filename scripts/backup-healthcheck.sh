#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
: "${BACKUP_DIR:=/backups}"
: "\${BACKUP_ENCRYPTION_PASSPHRASE:?BACKUP_ENCRYPTION_PASSPHRASE is required}"
: "\${BACKUP_MAX_AGE_SECONDS:=129600}"
: "\${BACKUP_SFTP_HOST:=}"
: "\${BACKUP_SFTP_USER:=}"
: "\${BACKUP_SFTP_PORT:=22}"
: "\${BACKUP_SFTP_REMOTE_DIR:=}"
: "\${BACKUP_SFTP_KEY_FILE:=/run/backup-secrets/sftp_identity}"
: "\${BACKUP_SFTP_KNOWN_HOSTS_FILE:=/run/backup-secrets/known_hosts}"

fail() {
  printf '{"status":"unhealthy","reason":"%s"}\n' "$1"
  exit 1
}
if ! [[ "$BACKUP_MAX_AGE_SECONDS" =~ ^[1-9][0-9]*$ ]]; then fail "invalid_max_age"; fi
if (( \${#BACKUP_ENCRYPTION_PASSPHRASE} < 32 )); then fail "invalid_passphrase"; fi
[[ -d "$BACKUP_DIR" ]] || fail "backup_directory_missing"

LATEST=""
while IFS= read -r candidate; do
  [[ -n "$candidate" ]] || continue
  if [[ -s "$candidate" && -s "$candidate.hmac" ]]; then LATEST="$candidate"; break; fi
done < <(find "$BACKUP_DIR" -maxdepth 1 -type f -name 'noktasiz-*.tar.gz.enc' -printf '%T@ %p\n' | sort -nr | cut -d' ' -f2-)
[[ -n "$LATEST" ]] || fail "no_complete_backup"

EXPECTED="$(cat "$LATEST.hmac")"
HMAC_KEY="NOKTASIZ-BACKUP-HMAC-v1:$BACKUP_ENCRYPTION_PASSPHRASE"
ACTUAL="$(openssl dgst -sha256 -hmac "$HMAC_KEY" "$LATEST" | awk '{print $2}')"
[[ -n "$EXPECTED" && "$ACTUAL" == "$EXPECTED" ]] || fail "integrity_check_failed"

NOW="$(date +%s)"
MTIME="$(stat -c %Y "$LATEST")"
AGE="$((NOW - MTIME))"
(( AGE >= 0 && AGE <= BACKUP_MAX_AGE_SECONDS )) || fail "backup_stale"

REMOTE_STATUS="disabled"
if [[ -n "$BACKUP_SFTP_HOST" ]]; then
  [[ "$BACKUP_SFTP_HOST" =~ ^[A-Za-z0-9.-]+$ ]] || fail "invalid_sftp_host"
  [[ "$BACKUP_SFTP_USER" =~ ^[A-Za-z0-9._-]+$ ]] || fail "invalid_sftp_user"
  [[ "$BACKUP_SFTP_PORT" =~ ^[1-9][0-9]{0,4}$ ]] && (( BACKUP_SFTP_PORT <= 65535 )) || fail "invalid_sftp_port"
  [[ "$BACKUP_SFTP_REMOTE_DIR" =~ ^/[A-Za-z0-9._/-]+$ && "$BACKUP_SFTP_REMOTE_DIR" != *".."* ]] || fail "invalid_sftp_remote_dir"
  [[ -s "$BACKUP_SFTP_KEY_FILE" && -s "$BACKUP_SFTP_KNOWN_HOSTS_FILE" ]] || fail "sftp_credentials_missing"
  [[ -n "$BACKUP_SFTP_USER" && -n "$BACKUP_SFTP_REMOTE_DIR" ]] || fail "sftp_configuration_incomplete"
  REMOTE_BATCH="$(mktemp)"
  trap 'rm -f "$REMOTE_BATCH"' EXIT
  printf 'ls "%s/%s"\nls "%s/%s.hmac"\n' "$BACKUP_SFTP_REMOTE_DIR" "$(basename "$LATEST")" "$BACKUP_SFTP_REMOTE_DIR" "$(basename "$LATEST")" > "$REMOTE_BATCH"
  if ! sftp -q -b "$REMOTE_BATCH" -oBatchMode=yes -oIdentitiesOnly=yes -oStrictHostKeyChecking=yes -oUserKnownHostsFile="$BACKUP_SFTP_KNOWN_HOSTS_FILE" -oConnectTimeout=10 -i "$BACKUP_SFTP_KEY_FILE" -P "$BACKUP_SFTP_PORT" "$BACKUP_SFTP_USER@$BACKUP_SFTP_HOST" >/dev/null 2>&1; then
    fail "remote_backup_missing_or_unreachable"
  fi
  REMOTE_STATUS="verified_present"
fi

SIZE="$(stat -c %s "$LATEST")"
printf '{"status":"healthy","backup_file":"%s","age_seconds":%s,"size_bytes":%s,"integrity":"verified","remote":"%s"}\n' "$(basename "$LATEST")" "$AGE" "$SIZE" "$REMOTE_STATUS"
