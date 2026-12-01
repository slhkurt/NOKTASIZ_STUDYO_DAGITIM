# Production deployment and Android installation

This repository contains a PWA-capable frontend and a Docker Compose production stack. The PWA is installable only after the frontend is served from a secure HTTPS origin (localhost is the browser development exception). A GitHub merge alone does not publish the app.

## Required infrastructure

- Linux host or managed container host with Docker Engine and Docker Compose plugin.
- Domain with DNS A/AAAA records pointing to the host.
- HTTPS reverse proxy / ingress terminating TLS.
- Persistent storage for PostgreSQL, uploaded media, and encrypted backups.
- SMTP credentials for account verification and password-reset flows.
- Private secret store or root-readable `.env.production` file. Never commit real values.

## Production configuration

1. Copy `.env.production.example` to `.env.production` on the host only.
2. Set a real `SINGLE_USER_EMAIL` for the one owner account.
3. Generate unique, long values for `SECRET_KEY`, database password, and backup encryption passphrase.
4. Set `PUBLIC_APP_URL` and `CORS_ORIGINS` to the final HTTPS origin.
5. Configure a working SMTP provider and sender identity.
6. Safely escrow the backup encryption passphrase outside the server.
7. Review royalty commission and rights metadata before production use.

Never copy secrets into GitHub, chat, or frontend environment variables.

## Start and verify

From the repository root on the host:

```bash
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

The frontend listens on `WEB_PORT` (default 8080) over HTTP on the host. Put an HTTPS reverse proxy in front of it and configure TLS/firewall rules. Verify the existing frontend web-server API proxy before changing ingress routing.

After deployment, verify:
- HTTPS certificate and HTTP-to-HTTPS redirect.
- `/healthz` and `/api/v1/health` succeed through the public origin.
- Owner creates the first account and public registration then closes.
- Upload, audio/artwork validation, and RouteNote ZIP download work with a test release.
- Database/media backups run and can be restored in a controlled test.

## Install on Android

1. Open the deployed HTTPS address in Chrome on Android.
2. Open Chrome menu and choose **Install app** or **Add to Home screen** (wording varies).
3. Confirm installation; NOKTASIZ appears as an app icon.
4. Sign in and use the app online for uploads and RouteNote package preparation.

This is a PWA, not a native APK. The service worker caches only the app shell/static assets; it does not cache API responses, uploads, account data, or authentication tokens. Upload and distribution preparation require internet access.

## RouteNote handoff boundaries

NOKTASIZ prepares the upload kit and opens the official RouteNote website. It does not store RouteNote credentials or automatically submit releases. The artist signs in to RouteNote, uploads audio/artwork, enters metadata, chooses stores, accepts current terms, and submits for moderation. Do not claim a release is delivered or live until RouteNote confirms it.

## Deployment status

No hosting provider, domain, DNS access, SMTP credentials, or production secrets are included in this repository. Deployment must be performed by an authorized owner after those resources are provisioned.
