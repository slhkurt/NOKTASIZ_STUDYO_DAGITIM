#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/backups"
PASS='test-passphrase-with-at-least-32-characters'
BACKUP="$TMP/backups/noktasiz-health-test.tar.gz.enc"
printf 'encrypted-test-payload' > "$BACKUP"
HMAC_KEY="NOKTASIZ-BACKUP-HMAC-v1:$PASS"
openssl dgst -sha256 -hmac "$HMAC_KEY" "$BACKUP" | awk '{print $2}' > "$BACKUP.hmac"
touch "$BACKUP" "$BACKUP.hmac"
OUTPUT="$(BACKUP_ENCRYPTION_PASSPHRASE="$PASS" BACKUP_MAX_AGE_SECONDS=300 BACKUP_DIR="$TMP/backups" bash "$ROOT/scripts/backup-healthcheck.sh")"
echo "$OUTPUT" | grep -q '"status":"healthy"'
# A modified ciphertext must fail its HMAC check.
printf 'tampered' >> "$BACKUP"
if BACKUP_ENCRYPTION_PASSPHRASE="$PASS" BACKUP_MAX_AGE_SECONDS=300 BACKUP_DIR="$TMP/backups" bash "$ROOT/scripts/backup-healthcheck.sh" >/dev/null 2>&1; then
  echo "Tampered backup unexpectedly passed health check." >&2; exit 1
fi
# An old but authentic backup must be marked stale.
touch -d '2 hours ago' "$BACKUP"
if BACKUP_ENCRYPTION_PASSPHRASE="$PASS" BACKUP_MAX_AGE_SECONDS=300 BACKUP_DIR="$TMP/backups" bash "$ROOT/scripts/backup-healthcheck.sh" >/dev/null 2>&1; then
  echo "Stale backup unexpectedly passed health check." >&2; exit 1
fi
echo "Backup health checks passed."
