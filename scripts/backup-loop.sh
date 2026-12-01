#!/usr/bin/env bash
set -Eeuo pipefail
: "\${BACKUP_INTERVAL_SECONDS:=86400}"
if ! [[ "$BACKUP_INTERVAL_SECONDS" =~ ^[1-9][0-9]*$ ]]; then
  echo "BACKUP_INTERVAL_SECONDS must be a positive integer." >&2
  exit 1
fi
while true; do
  if /bin/bash /scripts/backup-production.sh; then
    echo "Next encrypted backup in $BACKUP_INTERVAL_SECONDS seconds."
  else
    echo "Backup failed; it will be retried after $BACKUP_INTERVAL_SECONDS seconds." >&2
  fi
  sleep "$BACKUP_INTERVAL_SECONDS"
done
