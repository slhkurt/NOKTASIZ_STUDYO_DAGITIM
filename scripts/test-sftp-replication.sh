#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
BACKUP="$TMP/noktasiz-test.tar.gz.enc"
printf 'encrypted-payload' > "$BACKUP"
printf '0123456789abcdef' > "$BACKUP.hmac"

# Disabled mode must be a successful no-op after checking the HMAC pair.
env -u BACKUP_SFTP_HOST bash "$ROOT/scripts/replicate-backups-sftp.sh" "$BACKUP" | grep -q 'disabled'

# Missing sidecar is always rejected, even when replication is disabled.
if env -u BACKUP_SFTP_HOST bash "$ROOT/scripts/replicate-backups-sftp.sh" "$TMP/missing.enc" >/dev/null 2>&1; then
  echo "Missing backup unexpectedly accepted." >&2; exit 1
fi

mkdir -p "$TMP/bin"
printf 'test-private-key\n' > "$TMP/key"
printf 'example.test ssh-ed25519 AAAATEST\n' > "$TMP/known_hosts"
cat > "$TMP/bin/sftp" <<'MOCK'
#!/usr/bin/env bash
set -Eeuo pipefail
BATCH=''
while (($#)); do
  if [[ "$1" == "-b" ]]; then BATCH="$2"; shift 2; else shift; fi
done
[[ -n "$BATCH" ]]
cat "$BATCH" > "$SFTP_BATCH_CAPTURE"
MOCK
chmod +x "$TMP/bin/sftp"
export PATH="$TMP/bin:$PATH"
export SFTP_BATCH_CAPTURE="$TMP/batch.txt"
BACKUP_SFTP_HOST=example.test \
BACKUP_SFTP_USER=backupbot \
BACKUP_SFTP_PORT=22 \
BACKUP_SFTP_REMOTE_DIR=/srv/noktasiz \
BACKUP_SFTP_KEY_FILE="$TMP/key" \
BACKUP_SFTP_KNOWN_HOSTS_FILE="$TMP/known_hosts" \
  bash "$ROOT/scripts/replicate-backups-sftp.sh" "$BACKUP" | grep -q 'completed'

grep -q 'put .*uploading' "$TMP/batch.txt"
grep -q 'rename .*hmac.uploading' "$TMP/batch.txt"
grep -q 'rename .*tar.gz.enc.uploading' "$TMP/batch.txt"

# Invalid remote path must fail before the SSH client is invoked.
if BACKUP_SFTP_HOST=example.test BACKUP_SFTP_USER=backupbot BACKUP_SFTP_REMOTE_DIR=/srv/../escape \
  BACKUP_SFTP_KEY_FILE="$TMP/key" BACKUP_SFTP_KNOWN_HOSTS_FILE="$TMP/known_hosts" \
  bash "$ROOT/scripts/replicate-backups-sftp.sh" "$BACKUP" >/dev/null 2>&1; then
  echo "Unsafe remote path unexpectedly accepted." >&2; exit 1
fi
echo "SFTP replication tests passed."
