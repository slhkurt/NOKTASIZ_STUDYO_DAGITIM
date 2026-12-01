# Production deployment scaffold — updated for 2.7

This repository now includes production-oriented Docker images and a Compose topology. This is a deployment scaffold, not a live deployment. A domain, TLS termination, SMTP credentials, secure secrets and a production host are still required.

## 1. Prepare environment
1. Copy `.env.production.example` to `.env.production`.
2. Generate a unique `SECRET_KEY` with at least 32 random characters.
3. Generate a strong PostgreSQL password. Use URL-safe hexadecimal characters because the password is embedded in `DATABASE_URL`.
4. Set `PUBLIC_APP_URL` and `CORS_ORIGINS` to the final HTTPS origin.
5. Configure a real SMTP provider and sender address.
6. Set `ROYALTY_COMMISSION_RATE_BPS` from the signed artist agreement, not the development default.

Never commit `.env.production`. Restrict file permissions (for example `chmod 600 .env.production`) and store production secrets in a secret manager where available.

## 2. Build and start
Run from the repository root:
```bash
docker compose --env-file .env.production -f docker-compose.prod.yml config
docker compose --env-file .env.production -f docker-compose.prod.yml build
docker compose --env-file .env.production -f docker-compose.prod.yml up -d
docker compose --env-file .env.production -f docker-compose.prod.yml ps
```

The backend applies Alembic migrations at container startup. PostgreSQL and media are persisted in named Docker volumes. The database is not published to the host; the API is reachable through the frontend Nginx reverse proxy at `/api/`.

## 3. TLS and domain
The frontend container exposes HTTP on `WEB_PORT` (default 8080). Put a maintained TLS reverse proxy or managed load balancer in front of it, configure HTTPS, and have it overwrite/forward `X-Forwarded-Proto: https`. Restrict direct public access to the container port so clients cannot spoof proxy headers. Enable HSTS at the TLS edge after HTTPS is verified.

## 4. Operations
- Phase 2.7 adds an encrypted PostgreSQL + `media_data` backup sidecar. Configure and monitor it as described in [Phase 2.7 backup and recovery](PHASE_2_7_BACKUP_RECOVERY.md).
- Copy encrypted backups and matching HMAC files off-host; the Docker volume alone is not disaster recovery.
- Perform a restore drill before accepting production artists and repeat it periodically.
- Monitor container health, SMTP delivery, storage capacity and logs.
- Keep PostgreSQL, Python, Node, Nginx and base images patched.
- Use a secret manager and rotate credentials.
- Run staging migrations and smoke tests before production upgrades.
- Configure SPF, DKIM and DMARC for the sending domain.
- Consider S3-compatible object storage, malware scanning and CDN before handling large-scale uploads.

## 5. Production protections
- Production settings reject the development secret, SQLite, wildcard/non-HTTPS CORS, HTTP public URLs and missing SMTP.
- Interactive Swagger/OpenAPI documentation is disabled in production.
- Backend runs as a non-root user; the database is private to the Compose network.
- Nginx applies basic browser security headers and proxies API traffic.

## 6. Not included
No cloud account, domain, TLS certificate, SMTP account, external storage or production secrets have been connected. The included backup sidecar stores encrypted backups in a local Docker volume only; off-host replication and a verified restore drill remain operator responsibilities. This PR does not deploy the app or claim production readiness certification.
