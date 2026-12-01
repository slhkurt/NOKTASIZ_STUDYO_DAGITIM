#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NETWORK="noktasiz-restore-test-$$"
DB_CONTAINER="noktasiz-restore-db-$$"
TMP="$(mktemp -d)"
PASS='integration-test-passphrase-at-least-32-chars'
PGPASS='integration-db-password'
cleanup(){ docker rm -f "$DB_CONTAINER" >/dev/null 2>&1 || true; docker network rm "$NETWORK" >/dev/null 2>&1 || true; sudo chown -R "$(id -u):$(id -g)" "$TMP" 2>/dev/null || true; rm -rf "$TMP"; }
trap cleanup EXIT
mkdir -p "$TMP/backups" "$TMP/media"
printf 'original-media-content' > "$TMP/media/original.wav"
docker network create "$NETWORK" >/dev/null
docker run -d --name "$DB_CONTAINER" --network "$NETWORK" --network-alias db \
  -e POSTGRES_DB=noktasiz_test -e POSTGRES_USER=noktasiz_test -e POSTGRES_PASSWORD="$PGPASS" postgres:16-alpine >/dev/null
for _ in $(seq 1 60); do
  if docker exec "$DB_CONTAINER" pg_isready -U noktasiz_test -d noktasiz_test >/dev/null 2>&1; then break; fi
  sleep 2
done
docker exec "$DB_CONTAINER" pg_isready -U noktasiz_test -d noktasiz_test >/dev/null
docker exec -e PGPASSWORD="$PGPASS" "$DB_CONTAINER" psql -U noktasiz_test -d noktasiz_test -v ON_ERROR_STOP=1 -c 'CREATE TABLE restore_probe (id integer PRIMARY KEY, value text NOT NULL); INSERT INTO restore_probe VALUES (1, '\''before-backup'\'');' >/dev/null
docker run --rm --network "$NETWORK" \
  -e PGHOST=db -e PGPORT=5432 -e PGDATABASE=noktasiz_test -e PGUSER=noktasiz_test -e PGPASSWORD="$PGPASS" \
  -e BACKUP_ENCRYPTION_PASSPHRASE="$PASS" \
  -v "$TMP/backups:/backups" -v "$TMP/media:/media" -v "$ROOT/scripts:/scripts:ro" \
  noktasiz-backup:ci /bin/bash /scripts/backup-production.sh
ARCHIVE="$(find "$TMP/backups" -maxdepth 1 -name 'noktasiz-*.tar.gz.enc' -print -quit)"
[[ -n "$ARCHIVE" && -s "$ARCHIVE.hmac" ]]
docker exec -e PGPASSWORD="$PGPASS" "$DB_CONTAINER" psql -U noktasiz_test -d noktasiz_test -v ON_ERROR_STOP=1 -c "UPDATE restore_probe SET value='after-backup' WHERE id=1; DELETE FROM restore_probe WHERE id=1;" >/dev/null
rm "$TMP/media/original.wav"
printf 'keep-existing-file' > "$TMP/media/keep.txt"
docker run --rm --network "$NETWORK" \
  -e PGHOST=db -e PGPORT=5432 -e PGDATABASE=noktasiz_test -e PGUSER=noktasiz_test -e PGPASSWORD="$PGPASS" \
  -e BACKUP_ENCRYPTION_PASSPHRASE="$PASS" -e RESTORE_FILE="$(basename "$ARCHIVE")" -e RESTORE_CONFIRM=YES \
  -v "$TMP/backups:/backups:ro" -v "$TMP/media:/media" -v "$ROOT/scripts:/scripts:ro" \
  noktasiz-backup:ci /bin/bash /scripts/restore-production.sh
VALUE="$(docker exec -e PGPASSWORD="$PGPASS" "$DB_CONTAINER" psql -U noktasiz_test -d noktasiz_test -Atc 'SELECT value FROM restore_probe WHERE id=1')"
[[ "$VALUE" == "before-backup" ]]
[[ "$(cat "$TMP/media/original.wav")" == "original-media-content" ]]
# Restore intentionally merges media rather than pruning unrelated files.
[[ "$(cat "$TMP/media/keep.txt")" == "keep-existing-file" ]]
echo "Encrypted PostgreSQL + media backup/restore integration test passed."
