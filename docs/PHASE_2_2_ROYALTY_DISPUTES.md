# Phase 2.2 — Royalty dispute workflow

This phase adds a scoped dispute case workflow for song-level royalty split records.

## Included
- A song owner can open a dispute against a split record.
- A collaborator can open a dispute only when an accepted invitation links that account to the selected split.
- Only the dispute's two recorded participants can read its detail or event history.
- The respondent can add a response; the catalog owner can record a resolution.
- The opener can withdraw an unresolved case.
- Every lifecycle action creates a separate event row. The API exposes event history but provides no update/delete endpoint for events.
- Cases are owner-scoped in song lists; collaborator lists are limited to cases where that user is a participant.

## Versioned agreement snapshots
- Each accepted split creation/deletion and invitation create/accept/reject/revoke action records a new song-level version.
- Each version stores an immutable JSON snapshot of accepted split rows and currently pending invitation reservations, along with actor, revision number, action type and timestamp.
- Owners can read versions at `GET /api/v1/songs/{song_id}/royalty-agreements/versions`.
- Historical royalty calculations remain snapshots and are not recalculated when current shares change.

## API
- `POST /api/v1/royalty-disputes/songs/{song_id}/disputes`
- `GET /api/v1/royalty-disputes/songs/{song_id}/disputes`
- `GET /api/v1/royalty-disputes/{dispute_id}`
- `POST /api/v1/royalty-disputes/{dispute_id}/respond`
- `POST /api/v1/royalty-disputes/{dispute_id}/resolve`
- `POST /api/v1/royalty-disputes/{dispute_id}/withdraw`

## Important boundaries
This is an internal recordkeeping and communication workflow. It is not mediation, arbitration, legal advice, a legally binding agreement, proof of ownership, an e-signature, or a determination of copyright or neighboring-rights ownership. It does not automatically change royalty splits, reverse historical calculations, pause DSP delivery, or make payments. A resolution is a note entered by the catalog owner and should not be represented as an independent legal finding.
