# Phase 2.4 — Account security and data portability

## Included

- Authenticated password change requires the current password and a 12–128 character new password.
- Reusing the current password is rejected.
- All active refresh sessions are revoked after a successful password change. The client signs out and requires a fresh login.
- Authenticated JSON account export is available at `GET /api/v1/account/export`.
- Export includes the account's own artist profiles, song catalogue and metadata, linked artist profiles, contributors, rights declarations and history, metadata versions, asset metadata, identifiers, royalty splits/invitations/disputes/agreement versions, distribution requests/items/jobs, Smart Links, SEO/promotional content, platform metrics, revenue reports and royalty calculations.
- Export excludes password hashes, refresh sessions, email action tokens, invitation token hashes and private storage keys. Artist image storage keys are also excluded.
- The UI exposes password change and export under **Hesap güvenliği ve verilerim**.

## Security and scope

- Both endpoints require a valid access token.
- Password changes validate the existing password before updating the Argon2id hash.
- Session revocation applies to all refresh sessions, including the current one; the UI returns to the sign-in screen.
- Export queries are scoped to the authenticated user's own records and owned artist/song IDs.
- Export is a portability snapshot, not an account deletion workflow or a legal determination of retention obligations.
- This phase does not add email address changes, profile image uploads, account deletion, KYC, tax or payouts.

## API

- `POST /api/v1/auth/password/change`
- `GET /api/v1/account/export`

## Verification

The CI workflow runs backend tests, frontend production build and production container builds. Merge only after all required jobs pass.
