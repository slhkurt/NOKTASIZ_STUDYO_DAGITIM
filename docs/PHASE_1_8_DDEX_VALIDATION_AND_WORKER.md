# Phase 1.8 — DDEX validation and internal preflight worker

## What is implemented
- Offline XML Schema validation using `lxml` with entity resolution and network access disabled.
- Configurable ERN schema version and local message XSD path.
- Authenticated schema readiness endpoint: `GET /api/v1/distribution/ddex/schema-status`.
- New distribution jobs enter `queued_for_preflight`.
- A separate worker performs the existing release-readiness checks, builds the internal ERN draft and validates it against the configured local XSD.
- Results are recorded in both the distribution job and immutable distribution event history.
- Artist-owned retry endpoint: `POST /api/v1/distribution/requests/{request_id}/jobs/{job_id}/requeue`.
- Docker Compose includes an isolated worker process. The worker never calls a DSP or distribution partner.
- Stale jobs left in `processing` for more than ten minutes can be reclaimed by another worker.

## DDEX schema setup
The current DDEX ERN publication is 4.3.2 and its published Allowed Value Sets edition is 11. DDEX publishes the message XSD and the Allowed Value Sets (AVS) XSD; the message schema imports AVS. Use the official DDEX ERN Part 1 reference material to obtain the correct schema bundle under the applicable DDEX Implementation Licence.

Official references:
- ERN overview and latest version: https://kb.ddex.net/implementing-each-standard/electronic-release-notification-message-suite-%28ern%29/
- ERN Part 1 / XSD reference material: https://ern.ddex.net/electronic-release-notification-message-suite-part-1-definitions-of-messages/
- Offline validation and local XSD import guidance: https://kb.ddex.net/implementing-each-standard/best-practices-for-all-ddex-standards/guidance-on-xml-issues/offline-xml-validation/
- DDEX licensing: https://kb.ddex.net/general-implementation-guidance/licensing-the-standards/

Place the downloaded message XSD and its imported AVS XSD files in the local folder:
`ddex-schemas/ern432/`

Set:
`DDEX_ERN_SCHEMA_VERSION=4.3.2` and `DDEX_ERN_AVS_VERSION=11`
`DDEX_ERN_XSD_PATH=/app/ddex-schemas/ern432/release-notification.xsd`

The folder is mounted read-only into the API and worker containers. The schema files are intentionally excluded from Git; they are not bundled in this repository. Do not download a schema into production from a remote URL at runtime.

## Worker operation
- `docker compose up --build` starts the API, database, frontend and preflight worker.
- Production uses `docker compose -f docker-compose.prod.yml up -d --build`.
- Worker logs: `docker compose logs -f distribution-worker`.
- The worker only performs internal checks and local XSD validation. No external delivery is enabled.
- If the schema file is absent, jobs move to `blocked_schema_missing`. After installing the schema bundle, the artist can requeue the job from the dashboard.
- If XML fails XSD validation, jobs move to `xsd_validation_failed`; the validation messages are shown in the queue panel.
- Successful XSD validation moves the job to `xsd_valid_pending_profile_review`. This is not full release-profile conformance, rights clearance, recipient onboarding or DSP acceptance.

## Current limitations
The existing XML draft builder is still an internal draft builder and has not yet been fully mapped to every ERN 4.3.2 mandatory composite and profile rule. Therefore, do not interpret a successful validation of a test fixture as proof that generated commercial release messages are compliant. The actual generated draft must pass the official ERN 4.3.2 XSD and the applicable release profile before any partner submission is considered.

A DDEX Implementation Licence and DSP/partner onboarding are separate from this local validator. The system deliberately does not claim Spotify, Apple Music, YouTube Music, TikTok or Meta delivery.
