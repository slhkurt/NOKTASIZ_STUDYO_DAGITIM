# Phase 2.5 — Account lifecycle and artist profile images

## Email address change

- Authenticated request requires the current password and a syntactically valid, currently unused address.
- A one-time, hashed-token action is stored with the pending destination address.
- The confirmation link is sent to the new address and expires after the configured email verification interval.
- The email address is not changed until the new-address link is opened.
- Confirmation re-checks uniqueness, marks the action token used, updates the email and revokes all refresh sessions.
- The confirmation page is `/account/confirm-email-change?token=...`.
- Delivery status is reported accurately; development without SMTP does not pretend that an email was sent.

## Artist profile image

- Owner-scoped upload, retrieval and deletion endpoints.
- JPEG, PNG and WEBP are accepted based on actual decoded image format, not only filename or browser MIME.
- Maximum upload size: 5 MB; minimum dimensions: 256×256; pixel count capped at 40 million.
- Images are cropped/resized to 512×512 and stored as optimized JPEG.
- File access requires an authenticated owner session; storage paths are never exposed in the API response.
- Replacing/removing an image cleans up the previous file after the database change succeeds.

## Account deletion request

- Requires current password and exact confirmation phrase `HESABIMI SİL`.
- Request is persisted with status and timestamp; duplicate pending requests are rejected.
- User can inspect the latest request and cancel it while pending.
- This is deliberately a request workflow, not immediate account deletion. The app does not physically delete the user, catalogue, royalty/financial ledgers or audit history.
- A production operator must review the request, confirm identity and resolve applicable contractual, financial, tax and legal retention requirements before any erasure/pseudonymization action. No admin deletion console or automatic erasure job is included in this phase.

## API

- `POST /api/v1/auth/email/change/request`
- `POST /api/v1/auth/email/change/confirm`
- `POST /api/v1/uploads/artists/{artist_id}/image`
- `GET /api/v1/uploads/artists/{artist_id}/image`
- `DELETE /api/v1/uploads/artists/{artist_id}/image`
- `POST /api/v1/account/deletion-request`
- `GET /api/v1/account/deletion-request`
- `POST /api/v1/account/deletion-request/cancel`

## Migration and tests

- Alembic revision: `0019_account_lifecycle`.
- Adds `email_action_tokens.action_value` and `account_deletion_requests`.
- Regression tests cover token confirmation/replay, session revocation, password/confirmation checks, request cancellation, image normalization and owner-only image access.

## Deployment note

This work is merged into the repository only after CI passes. The live app must still be deployed with migration `alembic upgrade head`, SMTP configured and persistent private media storage mounted.
