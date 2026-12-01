# Phase 3.0 — Central Operations Overview

## Delivered
- Administrator-only, read-only `GET /api/v1/admin/operations/overview` endpoint.
- API/database availability, media-volume capacity, encrypted-backup archive presence/age, distribution-job and request counts, failed job summaries, failed analytics imports, and recent distribution event metadata.
- Dedicated admin operations screen at `/admin/operations`.
- Backend tests for authentication gating and backup status classification.

## Security and operational boundaries
- The endpoint requires the existing explicit `admin` role. It does not return credentials, raw error payloads, absolute filesystem paths, artist PII, or event message bodies.
- Production Compose mounts the encrypted backup volume into the backend as read-only for metadata inspection. The API does not decrypt or cryptographically validate archives; the backup container healthcheck remains responsible for HMAC verification.
- Distribution queue metrics are internal workflow state, not proof of delivery to Spotify, Apple Music, YouTube Music, TikTok, or Meta.
- Worker heartbeat and external alert delivery are not configured in this phase.
- The screen is read-only and does not restart services, requeue jobs, restore backups, or mutate artist/catalogue data.

## Configuration
- `BACKUP_DIR` defaults to `/backups`.
- `BACKUP_MAX_AGE_SECONDS` defaults to `129600` (36 hours).
