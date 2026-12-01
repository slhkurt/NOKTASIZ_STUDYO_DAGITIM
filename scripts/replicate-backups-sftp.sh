#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
BACKUP_FILE="\${1:-}"
if [[ -z "$BACKUP_FILE" || ! -f "$BACKUP_FILE" ]]; then
  echo "Usage: replicate-backups-sftp.sh /backups/noktasiz-<timestamp>.tar.gz.enc" >&2
  exit 2
fi
SIGNATURE_FILE="$BACKUP_FILE.hmac"
if [[ ! -f "$SIGNATURE_FILE" ]]; then
  echo "Refusing replication: matching HMAC sidecar is missing." >&2
  exit 1
fi
: "\${BACKUP_SFTP_HOST:=}"
if [[ -z "$BACKUP_SFTP_HOST" ]]; then
  echo "Off-site SFTP replication is disabled; local encrypted backup retained."
  exit 0
fi
: "\${BACKUP_SFTP_USER:?BACKUP_SFTP_USER is required when SFTP replication is enabled}"
: "\${BACKUP_SFTP_REMOTE_DIR:?BACKUP_SFTP_REMOTE_DIR is required when SFTP replication is enabled}"
: "\${BACKUP_SFTP_PORT:=22}"
: "\${BACKUP_SFTP_KEY_FILE:=/run/backup-secrets/sftp_identity}"
: "\${BACKUP_SFTP_KNOWN_HOSTS_FILE:=/run/backup-secrets/known_hosts}"
if ! [[ "$BACKUP_SFTP_HOST" =~ ^[A-Za-z0-9.-]+$ ]]; then echo "Invalid SFTP host." >&2; exit 1; fi
if ! [[ "$BACKUP_SFTP_USER" =~ ^[A-Za-z0-9._-]+$ ]]; then echo "Invalid SFTP user." >&2; exit 1; fi
if ! [[ "$BACKUP_SFTP_PORT" =~ ^[1-9][0-9]{0,4}$ ]] || (( BACKUP_SFTP_PORT > 65535 )); then echo "Invalid SFTP port." >&2; exit 1; fi
if ! [[ "$BACKUP_SFTP_REMOTE_DIR" =~ ^/[A-Za-z0-9._/-]+$ ]] || [[ "$BACKUP_SFTP_REMOTE_DIR" == *".."* ]]; then echo "Remote directory must be an absolute safe path." >&2; exit 1; fi
if [[ ! -s "$BACKUP_SFTP_KEY_FILE" || ! -s "$BACKUP_SFTP_KNOWN_HOSTS_FILE" ]]; then echo "SFTP key and pinned known_hosts must both exist." >&2; exit 1; fi
BASE="$(basename "$BACKUP_FILE")"
REMOTE="$BACKUP_SFTP_REMOTE_DIR/$BASE"
REMOTE_SIG="$REMOTE.hmac"
REMOTE_TMP="$REMOTE.uploading"
REMOTE_SIG_TMP="$REMOTE_SIG.uploading"
BATCH="$(mktemp)"
trap 'rm -f "$BATCH"' EXIT
cat > "$BATCH" <<EOF
put "$BACKUP_FILE" "$REMOTE_TMP"
put "$SIGNATURE_FILE" "$REMOTE_SIG_TMP"
rename "$REMOTE_SIG_TMP" "$REMOTE_SIG"
rename "$REMOTE_TMP" "$REMOTE"
EOF
echo "Uploading encrypted backup and HMAC sidecar to pinned SFTP host $BACKUP_SFTP_HOST."
sftp -q -b "$BATCH" -oBatchMode=yes -oIdentitiesOnly=yes -oStrictHostKeyChecking=yes -oUserKnownHostsFile="$BACKUP_SFTP_KNOWN_HOSTS_FILE" -oConnectTimeout=20 -i "$BACKUP_SFTP_KEY_FILE" -P "$BACKUP_SFTP_PORT" "$BACKUP_SFTP_USER@$BACKUP_SFTP_HOST"
echo "Off-site SFTP replication completed: $BASE"
