# Phase 1.7 — Catalog identifiers and internal distribution queue

## Catalog identifiers
- Artists may register an already assigned ISRC for a track or UPC/EAN for an album.
- ISRC syntax and UPC/EAN check digit are validated.
- Codes are globally unique within the NOKTASIZ catalog.
- Every registration records source and actor in an immutable assignment record.
- Status is deliberately `provided_unverified`: format/check digit validation does not prove that the code was allocated to the claimant.
- No ISRC or UPC/EAN is invented or automatically assigned. Obtaining identifiers requires the relevant authorized agency, label or rights-holder allocation.

## Internal distribution jobs
- Each platform item receives a durable job row as part of the distribution request transaction.
- The queue is observable by the request owner with attempt counters, retry metadata and state.
- New jobs are `awaiting_manual_review`. No worker or partner adapter is enabled in this phase, so no automatic submission or retry is claimed.
- Job state is designed for a future worker: `queued`, `processing`, `retry_wait`, `succeeded`, `failed`, `blocked`.

## API
- `POST /api/v1/identifiers/songs/{song_id}/isrc`
- `POST /api/v1/identifiers/albums/{album_id}/upc`
- `GET /api/v1/identifiers/songs/{song_id}`
- `GET /api/v1/identifiers/albums/{album_id}`
- `GET /api/v1/distribution/requests/{request_id}/jobs`

All endpoints require authentication and enforce catalog ownership.
