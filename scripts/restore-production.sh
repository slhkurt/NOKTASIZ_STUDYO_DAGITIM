#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

: "${PGHOST:=db}"
: "${PGPORT:=5432}"
: "${PGDATABASE:?PGDATABASE is required}"
: "${PGUSER:?PGUSER is required}"
: "${PGPASSWORD:?PGPASSWORD is required}"
: "${BACKUP_ENCRYPTION_PASSPHRASE:?BACKUP_ENCRYPTION_PASSPHRASE is required}"
: "${RESTORE_FILE:?Set RESTORE_FILE to an existing backup filename in /backups}"
: "${RESTORE_CONFIRM:?Set RESTORE_CONFIRM=YES after taking a current safety backup and stopping application writes}"
: "${MEDIA_OWNER_UID:=999}"
: "${MEDIA_OWNER_GID:=999}"

if [[ "$RESTORE_CONFIRM" != "YES" ]]; then
  echo "Restore cancelled: RESTORE_CONFIRM must equal YES." >&2
  exit 1
fi
if (( ${#BACKUP_ENCRYPTION_PASSPHRASE} < 32 )); then
  echo "BACKUP_ENCRYPTION_PASSPHRASE must contain at least 32 characters." >&2
  exit 1
fi
if [[ "$RESTORE_FILE" == */* || "$RESTORE_FILE" != noktasiz-*.tar.gz.enc ]]; then
  echo "RESTORE_FILE must be a backup filename, not a path." >&2
  exit 1
fi
INPUT="/backups/$RESTORE_FILE"
if [[ ! -s "$INPUT" || ! -s "$INPUT.hmac" ]]; then
  echo "Backup file or its integrity signature is missing: $RESTORE_FILE" >&2
  exit 1
fi

HMAC_KEY="NOKTASIZ-BACKUP-HMAC-v1:$BACKUP_ENCRYPTION_PASSPHRASE"
EXPECTED_HMAC="$(cat "$INPUT.hmac")"
ACTUAL_HMAC="$(openssl dgst -sha256 -hmac "$HMAC_KEY" "$INPUT" | awk '{print $2}')"
if [[ -z "$EXPECTED_HMAC" || "$ACTUAL_HMAC" != "$EXPECTED_HMAC" ]]; then
  echo "Backup integrity verification failed; restore aborted before decryption or database changes." >&2
  exit 1
fi

WORKDIR="$(mktemp -d)"
cleanup(){ rm -rf "$WORKDIR"; }
trap cleanup EXIT

echo "Backup integrity verified. Decrypting archive."
openssl enc -d -aes-256-cbc -pbkdf2 -iter 250000 \
  -pass env:BACKUP_ENCRYPTION_PASSPHRASE -in "$INPUT" \
  | tar -xzf - -C "$WORKDIR"

if [[ ! -s "$WORKDIR/database.dump" || ! -d "$WORKDIR/media" ]]; then
  echo "Backup archive is incomplete; restore aborted before database changes." >&2
  exit 1
fi

pg_restore --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE" \
  --clean --if-exists --no-owner --no-acl --exit-on-error "$WORKDIR/database.dump"

if ! [[ "$MEDIA_OWNER_UID" =~ ^[0-9]+$ && "$MEDIA_OWNER_GID" =~ ^[0-9]+$ ]]; then
  echo "MEDIA_OWNER_UID and MEDIA_OWNER_GID must be numeric." >&2
  exit 1
fi
mkdir -p /media
cp -a "$WORKDIR/media/." /media/
chown -R "$MEDIA_OWNER_UID:$MEDIA_OWNER_GID" /media
echo "Restore completed. Media files were merged into /media and assigned to the backend media owner; review storage contents before reopening traffic."
