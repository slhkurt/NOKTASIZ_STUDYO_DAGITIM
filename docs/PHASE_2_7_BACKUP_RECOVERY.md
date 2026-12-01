# Phase 2.7–2.9 — Encrypted backups, monitoring and guarded recovery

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
docker compose --env-file .env.production -f docker-compose.prod.yml stop backend distribution-worker backup
docker compose --env-file .env.production -f docker-compose.prod.yml --profile manual-ops run --rm \
  -e RESTORE_FILE=noktasiz-YYYYMMDDTHHMMSSZ.tar.gz.enc \
  -e RESTORE_CONFIRM=YES restore
docker compose --env-file .env.production -f docker-compose.prod.yml up -d
```

The restore command requires the exact `RESTORE_CONFIRM=YES` guard and a matching HMAC. It refuses path traversal, missing signatures, and tampered/wrong-key backups before database restore. PostgreSQL is restored with `pg_restore --clean --if-exists`. Media is merged into the existing `/media` volume; files not present in the selected backup are not automatically deleted. The restore service assigns the files to the backend media owner (UID/GID 999, matching the production backend image). Review the restored database and media before reopening traffic.

## Important limitations

- This is a local Docker-volume backup, not off-site disaster recovery. Copy encrypted `.enc` and matching `.enc.hmac` files to a separate provider/location with independent credentials and retention.
- CI now performs an isolated real PostgreSQL + media backup/restore drill; this is not a production-host restore exercise.
- The backup container healthcheck validates the newest local backup's HMAC and age (default maximum age: 36 hours). If SFTP is enabled, it also checks that both remote filenames are reachable on the pinned host.
- No external alert delivery, point-in-time recovery/WAL archiving, or immutable/WORM retention is included.
- The backup sidecar shares the host and Docker trust boundary. A host or volume compromise can destroy both production data and local backups.
- Backups include personal data and uploaded master recordings/artwork. Treat them as confidential personal/copyright material.
- A backup is only operationally reliable after an operator has performed and documented a restore test.
- This phase does not deploy the application to a live host or connect an external storage provider.


## Phase 2.8 — Optional off-site SFTP replication

The backup sidecar can optionally copy each newly created encrypted archive and its matching HMAC sidecar to an independently administered SFTP server. It is disabled when `BACKUP_SFTP_HOST` is empty; local backups continue to work as before.

1. Configure `BACKUP_SFTP_HOST`, `BACKUP_SFTP_USER`, `BACKUP_SFTP_PORT` and the pre-created `BACKUP_SFTP_REMOTE_DIR` in the host-only `.env.production` file.
2. Put a dedicated private key at `secrets/backup-sftp/sftp_identity` (mode `0600`) and an independently verified SSH host-key entry at `secrets/backup-sftp/known_hosts` (mode `0644`). This directory is mounted read-only into the backup container.
3. Obtain the host-key fingerprint over an independent trusted channel. Do not trust a key obtained only by unauthenticated `ssh-keyscan`.
4. Recreate the backup service: `docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build backup`.
5. Confirm the log says `Off-site SFTP replication completed` and verify both files exist on the remote server.

The SFTP transfer uses strict host-key checking, public-key authentication, batch mode and a 20-second connection timeout. It uploads to temporary remote names, publishes the HMAC sidecar first, and renames the encrypted archive last so the final archive name is not exposed until both uploads complete. Only ciphertext and its HMAC are transferred; the encryption passphrase is never sent to SFTP. If remote replication fails, the local backup is retained and the backup run reports failure. The next scheduled run does not automatically replay older failed uploads: operators must manually retry the affected archive with `docker compose ... exec backup /bin/bash /scripts/replicate-backups-sftp.sh /backups/<archive>.enc`.

Use a dedicated remote account restricted to this directory, with no interactive shell where supported. Configure remote retention, quotas, monitoring and access logs on the SFTP host itself. This integration does not provision storage, verify provider-side durability, or automatically delete remote backups. Protect the remote host independently and keep the decryption passphrase outside both backup locations.

The CI suite checks shell syntax and exercises the transfer protocol with a local fake SFTP client. It does not contact a real SFTP host or prove provider-side durability.


## Phase 2.9 — Backup health monitoring and restore drill

The backup sidecar has a Docker healthcheck that emits a compact JSON status document and exits non-zero if no complete backup exists, the newest backup exceeds `BACKUP_MAX_AGE_SECONDS` (default 129600 / 36 hours), or its HMAC does not match. If SFTP is enabled, the healthcheck also verifies that the matching encrypted archive and HMAC sidecar can be listed on the pinned remote host. The check does not download the remote file or prove remote media durability.

Inspect status:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml ps backup
docker inspect --format='{{json .State.Health}}' "$(docker compose --env-file .env.production -f docker-compose.prod.yml ps -q backup)"
docker compose --env-file .env.production -f docker-compose.prod.yml exec backup /bin/bash /scripts/backup-healthcheck.sh
```

CI now runs an isolated integration drill using a disposable PostgreSQL 16 container. It creates a database row and media file, creates the encrypted backup, changes/deletes the source data, invokes the guarded restore, and asserts that the original row and media file return. It also confirms that unrelated media files are preserved because restore merges rather than prunes. The CI test uses temporary containers and does not touch a production database.

Health status is suitable for Docker monitoring and external monitoring agents. No email, SMS, Telegram, PagerDuty or other outbound alert transport is configured by this phase; connect the Docker health state to an independently operated alerting system before production.
