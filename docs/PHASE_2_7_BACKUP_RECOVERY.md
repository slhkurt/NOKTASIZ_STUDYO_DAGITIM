# Phase 2.7 — Encrypted backups and guarded recovery

## Included

- The production Compose stack runs a dedicated backup sidecar.
- A backup is taken immediately when the sidecar starts and then every `BACKUP_INTERVAL_SECONDS` (default: 86400 seconds / 24 hours).
- Each backup contains a PostgreSQL custom-format dump and the complete `media_data` volume.
- The archive is compressed, encrypted with AES-256-CBC using PBKDF2 (250,000 iterations), and authenticated with a separate HMAC-SHA256 before it is accepted for restore. This adds integrity/authenticity because `openssl enc` itself does not provide authenticated encryption.
- Backup files and HMAC sidecars are stored in the persistent `backup_data` Docker volume with restrictive permissions.
- Retention removes paired backup and HMAC files after `BACKUP_RETENTION_DAYS` (default: 30).
- A separate, manually invoked restore service verifies HMAC before decrypting or touching the database.

## Required secret

Set `BACKUP_ENCRYPTION_PASSPHRASE` in `.env.production` to a unique random value of at least 32 characters. Keep a copy in an independent password manager or secret manager. It is not recoverable from the backup. If it is lost, encrypted backups cannot be restored. Never commit the production env file or share the passphrase with the backup volume.

## Start and monitor

The backup service starts with the normal production stack:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml up -d
docker compose --env-file .env.production -f docker-compose.prod.yml logs -f backup
docker compose --env-file .env.production -f docker-compose.prod.yml exec backup ls -lh /backups
```

The service performs its first backup at startup and retries on the next interval after a failure. Monitor logs and free disk capacity; a running container is not proof that a recent backup succeeded.

## Restore procedure

A restore is destructive to the current database. First take and verify a separate current safety backup, put the application into maintenance mode, stop the backend and distribution worker so no writes occur, and select a known backup file. Keep the database service running.

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml stop backend distribution-worker
docker compose --env-file .env.production -f docker-compose.prod.yml --profile manual-ops run --rm \
  -e RESTORE_FILE=noktasiz-YYYYMMDDTHHMMSSZ.tar.gz.enc \
  -e RESTORE_CONFIRM=YES restore
docker compose --env-file .env.production -f docker-compose.prod.yml up -d backend distribution-worker frontend
```

The restore command requires the exact `RESTORE_CONFIRM=YES` guard and a matching HMAC. It refuses path traversal, missing signatures, and tampered/wrong-key backups before database restore. PostgreSQL is restored with `pg_restore --clean --if-exists`. Media is merged into the existing `/media` volume; files not present in the selected backup are not automatically deleted. The restore service assigns the files to the backend media owner (UID/GID 999, matching the production backend image). Review the restored database and media before reopening traffic.

## Important limitations

- This is a local Docker-volume backup, not off-site disaster recovery. Copy encrypted `.enc` and matching `.enc.hmac` files to a separate provider/location with independent credentials and retention.
- No automated restore drill, remote replication, alerting, point-in-time recovery/WAL archiving, or immutable/WORM retention is included.
- The backup sidecar shares the host and Docker trust boundary. A host or volume compromise can destroy both production data and local backups.
- Backups include personal data and uploaded master recordings/artwork. Treat them as confidential personal/copyright material.
- A backup is only operationally reliable after an operator has performed and documented a restore test.
- This phase does not deploy the application to a live host or connect an external storage provider.
