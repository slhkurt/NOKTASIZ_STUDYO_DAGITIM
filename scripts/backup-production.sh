#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

: "\${PGHOST:=db}"
: "\${PGPORT:=5432}"
: "\${PGDATABASE:?PGDATABASE is required}"
: "\${PGUSER:?PGUSER is required}"
: "\${PGPASSWORD:?PGPASSWORD is required}"
: "\${BACKUP_ENCRYPTION_PASSPHRASE:?BACKUP_ENCRYPTION_PASSPHRASE is required}"
: "\${BACKUP_RETENTION_DAYS:=30}"

if (( \${#BACKUP_ENCRYPTION_PASSPHRASE} < 32 )); then
  echo "BACKUP_ENCRYPTION_PASSPHRASE must contain at least 32 characters." >&2
  exit 1
fi
if ! [[ "$BACKUP_RETENTION_DAYS" =~ ^[1-9][0-9]*$ ]]; then
  echo "BACKUP_RETENTION_DAYS must be a positive integer." >&2
  exit 1
fi

BACKUP_DIR=/backups
mkdir -p "$BACKUP_DIR"
WORKDIR="$(mktemp -d)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT="$BACKUP_DIR/noktasiz-$STAMP.tar.gz.enc"
TEMP_OUTPUT="$OUTPUT.tmp"
TEMP_HMAC="$OUTPUT.hmac.tmp"
cleanup(){ rm -rf "$WORKDIR"; rm -f "$TEMP_OUTPUT" "$TEMP_HMAC"; }
trap cleanup EXIT

echo "[$(date -u +%FT%TZ)] Starting encrypted database and media backup."
pg_dump --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" --format=custom --no-owner --no-acl --file="$WORKDIR/database.dump"
tar -czf - -C "$WORKDIR" database.dump -C / media \
  | openssl enc -aes-256-cbc -salt -pbkdf2 -iter 250000 \
      -pass env:BACKUP_ENCRYPTION_PASSPHRASE -out "$TEMP_OUTPUT"

HMAC_KEY="NOKTASIZ-BACKUP-HMAC-v1:$BACKUP_ENCRYPTION_PASSPHRASE"
HMAC_VALUE="$(openssl dgst -sha256 -hmac "$HMAC_KEY" "$TEMP_OUTPUT" | awk '{print $2}')"
printf '%s\n' "$HMAC_VALUE" > "$TEMP_HMAC"
mv "$TEMP_OUTPUT" "$OUTPUT"
mv "$TEMP_HMAC" "$OUTPUT.hmac"
chmod 600 "$OUTPUT" "$OUTPUT.hmac"

# Remote replication is optional. Local encrypted files remain available if the
# SFTP destination is not configured. When enabled, a failed transfer is loud.
if [[ -n "\${BACKUP_SFTP_HOST:-}" ]]; then
  /bin/bash /scripts/replicate-backups-sftp.sh "$OUTPUT"
fi

while IFS= read -r expired; do rm -f "$expired" "$expired.hmac"; done \
  < <(find "$BACKUP_DIR" -maxdepth 1 -type f -name 'noktasiz-*.tar.gz.enc' -mtime "+$BACKUP_RETENTION_DAYS")

echo "[$(date -u +%FT%TZ)] Backup completed: $(basename "$OUTPUT") ($(du -h "$OUTPUT" | cut -f1))."
