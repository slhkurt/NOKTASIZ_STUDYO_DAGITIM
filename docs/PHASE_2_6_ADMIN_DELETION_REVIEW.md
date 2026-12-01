# Phase 2.6 — Administrator account deletion review

## Scope

This phase adds an authenticated administrator review workflow for account deletion requests. It deliberately does not execute account erasure, deactivate accounts, remove artist profiles, remove catalog assets, or delete royalty/financial/audit records.

## Authorization

- The API checks `User.role == "admin"` on every admin endpoint.
- The public registration flow always creates `artist` accounts. No public endpoint can assign an administrator role.
- Provision a named, identity-verified operator account out-of-band only after the operator's identity and access have been confirmed:
  ```sql
  UPDATE users SET role = 'admin' WHERE email = 'verified-operator@example.com';
  ```
- Use a unique operator account, MFA at the identity/email provider, least privilege, TLS and secure secrets. Never promote a public signup based only on an unverified email claim.
- Admins cannot review their own deletion request.

## Workflow

- Admin queue supports status filter and bounded pagination (max 100 per page).
- Decisions require a note of at least 10 characters.
- `approve_manual_review` changes status to `reviewed_approved`; this means only that the request is routed to a separate manual legal/operational review. It is not approval to erase data and does not trigger deletion.
- `reject` changes status to `reviewed_rejected`.
- Only `pending_review` requests can be reviewed. Repeated decisions return conflict.
- The user can see the final review status; cancelled requests cannot be reviewed.

## Audit trail

`account_deletion_events` records request creation, user cancellation, and administrator decisions with actor, before/after status, note and timestamp. The application exposes read-only event history and no update/delete API for these events.

## API

- `GET /api/v1/admin/deletion-requests?status=pending_review&limit=50&offset=0`
- `GET /api/v1/admin/deletion-requests/{request_id}/events`
- `POST /api/v1/admin/deletion-requests/{request_id}/review`

Review payload:
```json
{
  "decision": "approve_manual_review",
  "note": "Identity and legal retention requirements require a manual review."
}
```

## Migration

Alembic revision `0020_account_deletion_review` adds review metadata and the append-only event table. Apply with `alembic upgrade head`.

## Production readiness notes

The admin panel is available only after an operator account has been securely provisioned with the admin role. Do not expose a default admin password or bootstrap token. Before any eventual erasure, implement and approve a documented retention matrix for tax, payment, royalty, rights disputes, contracts, fraud/security and audit records, plus a verified requester's identity and an explicit export/closure workflow. This phase does not implement that destructive operation.
