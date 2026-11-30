# Distribution partner integration readiness — Phase 1.4

## Current state

The application has an internal review queue, not a live distribution connection. Phase 1.4 adds a safe configuration-readiness endpoint and an artist-facing status panel. It deliberately does not send releases, accept partner webhooks, or claim a partner is connected.

## Required partner decision

Before implementing a live adapter, select an authorized distributor/aggregator and obtain its official technical contract. Confirm:
- supported territories, stores and content types;
- release, update, takedown and catalog-delivery endpoints;
- authentication method, token expiry and rotation;
- required audio, artwork and metadata specifications;
- sandbox access and test release workflow;
- release identifiers and status lifecycle;
- webhook signing, event identifiers, retry policy and replay protection;
- rate limits, support escalation and commercial terms.

Do not guess endpoint URLs, OAuth scopes, request schemas or webhook signature formats.

## Server-side configuration

Optional environment variables:
- DISTRIBUTION_PROVIDER_CODE
- DISTRIBUTION_PROVIDER_API_BASE_URL
- DISTRIBUTION_PROVIDER_API_TOKEN
- DISTRIBUTION_PROVIDER_WEBHOOK_SECRET
- DISTRIBUTION_PROVIDER_SANDBOX

Keep all credentials in the deployment secret manager. Never put them in frontend variables, source control, logs, screenshots or client responses. If any of the four required values is present, configure all four. Production requires HTTPS and credentials of at least 32 characters.

## Readiness endpoint

Authenticated endpoint: GET /api/v1/distribution/integration-status.

It returns only booleans for configured fields, a readiness state and next steps. It never returns tokens or signing secrets. Even when all values are present, the state remains adapter-pending: a real vendor-specific adapter has not been implemented.

## Security and delivery gates

Before live submissions:
1. Implement the selected partner's documented authentication and request signing.
2. Use strict timeouts, bounded retries with backoff, idempotency keys and a durable submission ledger.
3. Verify webhook signatures against the raw body using the partner's maintained library/specification; enforce timestamp/replay controls when supported.
4. Persist webhook event IDs with a unique constraint and make all status transitions idempotent.
5. Validate event-to-release ownership and reject unknown or impossible state transitions.
6. Run sandbox contract tests for create/update/takedown and duplicate/out-of-order events.
7. Add operational monitoring, credential rotation and incident procedures.
8. Enable production delivery only after partner approval and end-to-end verification.

OWASP's webhook guidance recommends signature verification, replay protection where supported, durable event-ID deduplication, TLS and bounded payload handling. Provider-specific signing rules must take precedence over a generic scheme: https://cheatsheetseries.owasp.org/cheatsheets/Webhook_Security_Cheat_Sheet.html

## Explicit non-goals in 1.4

- No live Spotify, Apple Music, YouTube Music, TikTok or Meta delivery.
- No invented partner endpoint or test credentials.
- No webhook processing until a real provider protocol is selected.
- No fake release IDs, platform URLs, accepted statuses or royalty statements.
