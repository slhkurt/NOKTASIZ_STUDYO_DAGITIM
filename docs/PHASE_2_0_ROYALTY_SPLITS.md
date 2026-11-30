# Phase 2.0 — Song royalty splits

## Scope
This phase adds a song-level allocation agreement for the artist share already calculated by the royalty ledger.

## API
- GET /api/v1/songs/{song_id}/royalty-splits
- POST /api/v1/songs/{song_id}/royalty-splits
- DELETE /api/v1/songs/{song_id}/royalty-splits/{split_id}

The endpoints are authenticated and scoped to the owning account. The sum of current beneficiary shares cannot exceed 10,000 basis points (100%). Share writes lock the song row while checking the aggregate, preventing concurrent over-allocation on PostgreSQL.

## Calculation
1. Gross reported revenue is calculated per report row and currency.
2. The platform commission is deducted using the configured commission basis points.
3. Each beneficiary receives their configured basis-point percentage of the post-commission artist share.
4. The unallocated remainder is recorded as catalog_owner_amount.
5. Each calculation item stores a snapshot of the beneficiary name, role, share, amount and currency.

A calculation is idempotent per revenue report. Editing or deleting a song's current split agreement does not rewrite existing calculation snapshots.

## Data model
- song_royalty_splits: current song-level allocation agreements.
- royalty_calculation_splits: immutable-by-API per-calculation split snapshots.
- Migration: 0015_royalty_splits.

## Important limits
- A split record is an instruction entered by the account owner; it does not verify a beneficiary's identity, consent, legal ownership, publishing rights, tax status or bank details.
- No beneficiary account, KYC, tax calculation, invoice, payment gateway, wallet, payout instruction or bank transfer is implemented.
- These calculations are estimates based on imported platform reports, not verified statements from DSPs.
- The feature does not change or override platform, label, publisher or distributor agreements.
