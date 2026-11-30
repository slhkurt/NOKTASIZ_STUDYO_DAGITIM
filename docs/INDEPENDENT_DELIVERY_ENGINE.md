# Phase 1.5 — Independent Delivery Engine

## Scope

This phase adds release-readiness validation and a deterministic internal delivery manifest to the existing FastAPI/PostgreSQL application. It does not create a false claim of delivery to Spotify, Apple Music, YouTube Music, TikTok or Meta.

## API

All routes require an authenticated artist account.

- `GET /api/v1/distribution/songs/{song_id}/readiness`
  - Verifies song ownership.
  - Checks required release metadata, audio and cover assets, asset checksums, cover dimensions and the saved rights declaration.
  - Returns missing fields, blocking errors and non-blocking warnings.
- `GET /api/v1/distribution/requests/{request_id}/package`
  - Verifies request and song ownership.
  - Refuses export until readiness passes.
  - Returns a versioned JSON metadata manifest with target platforms and asset fingerprints.
  - Explicitly marks `external_delivery=false` and `platform_submission_status=not_submitted`.

The artist workspace exposes the readiness result and a manifest download action for each internal distribution request.

## DDEX boundary

The manifest is an internal NOKTASIZ handoff format, **not a DDEX ERN message**. The response deliberately sets `message_generated=false` and `schema_validated=false`. A later ERN implementation must use the current DDEX message schema, the applicable release profile and choreography, validate against the official XSD and complete conformance testing before it is described as DDEX-compliant.

DDEX currently publishes ERN baseline XSD 4.3.2, release profiles 2.3.1, cloud choreography 1.8.1 and web-services choreography 1.8. DDEX states that its standards are free to implement once an Implementation Licence is completed; DDEX membership is not required. The licence does not provide DSP onboarding, commercial acceptance, credentials or delivery endpoints.

References:
- https://kb.ddex.net/reference-material/standards-specifications/
- https://kb.ddex.net/about-ddex-standards/ddex-standards/
- https://ddex.net/standards/electronic-release-notification-message-suite/

## Production integration gates

The platform adapters remain disabled until a direct DSP relationship and written technical onboarding are available. Do not mark a release as submitted, delivered or live based on an internal queue event. Credentials must remain in a server-side secret manager. Vendor-specific API contracts, authentication, webhook signatures, retry rules and status mappings require independent contract tests.

## Operational notes

- No schema migration is required in this phase.
- The manifest includes metadata and asset fingerprints, not raw audio or cover bytes.
- ISRC absence is a warning, not an automatic identifier assignment. Identifiers must be assigned by an authorized rights holder/agency process.
- A successful readiness result means only that NOKTASIZ's current internal checks passed.
