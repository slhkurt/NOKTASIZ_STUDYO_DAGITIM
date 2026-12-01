#!/usr/bin/env bash
set -Eeuo pipefail

# The backup service may be the first container to create media_data.
# Ensure the volume root is writable by the backend's pinned non-root UID/GID.
mkdir -p /media
chown 999:999 /media
exec /bin/bash /scripts/backup-loop.sh
