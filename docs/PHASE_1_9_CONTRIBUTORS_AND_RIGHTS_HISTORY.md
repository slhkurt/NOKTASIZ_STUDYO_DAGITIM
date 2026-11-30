# Phase 1.9 — Contributor credits and rights audit history

## Implemented
- Authenticated, owner-scoped contributor create/list/update/delete APIs.
- Contributor role validation and sort ordering.
- Contributor credits included in the internal delivery manifest and internal ERN XML draft.
- ERN draft emits message-local Party references and SoundRecording Contributor references.
- Featured-contribution flag is recorded for internal `featuring` credits.
- Each accepted rights declaration appends a separate `song_rights_history` snapshot.
- Authenticated rights history endpoint returns the newest declarations first.
- Artist dashboard now manages credits and displays the latest rights acceptance history.
- Alembic migration: `0014_song_rights_history`.
- Application version: `1.9.0`.

## API
- `GET /api/v1/songs/{song_id}/contributors`
- `POST /api/v1/songs/{song_id}/contributors`
- `PATCH /api/v1/songs/{song_id}/contributors/{contributor_id}`
- `DELETE /api/v1/songs/{song_id}/contributors/{contributor_id}`
- `GET /api/v1/songs/{song_id}/rights/history`

## DDEX role mapping
The internal application roles map to DDEX ContributorRole AVS values:
- composer → Composer
- lyricist → Lyricist
- producer → StudioProducer
- performer → Performer
- featuring → Performer with `HasMadeFeaturedContribution=true`
- arranger → Arranger
- remixer → Remixer

This mapping is a draft interchange mapping. DSP-specific display artist rules and partner-specific profile requirements may require additional structured fields and must be checked against the recipient's implementation guide.

## Rights audit semantics
The current `song_rights` row represents the latest accepted declaration. Each POST to the rights endpoint also creates an immutable-by-API history snapshot in `song_rights_history`, including the user ID, contract version, four declaration flags and acceptance timestamp. No update/delete API is exposed for history. This is an application audit trail, not a digitally signed contract or proof of legal ownership.

## DDEX version references
- ERN message schema: 4.3.2.
- Release Profiles: 2.3.1.
- Allowed Value Sets edition: 11 (DDEX data dictionary edition dated 19 December 2025).
- Official ERN contributor structure: https://service.ddex.net/dd/DD-ERN-431/dd/ern_Contributor.html
- Official ContributorRole values: https://service.ddex.net/dd/DD-AVS-CURRENT/dd/avs_ContributorRole.html
- Official Release Profile 2.3.1: https://service.ddex.net/doc/Standards/ERN431/ERN-3306%20-%20ERN%20Part%202%20Release%20profiles%20v2.3.1.pdf

## Important limits
The ERN generator remains an internal draft generator. The current XML message structure has not yet been proven fully conformant against the licensed ERN 4.3.2 XSD and the applicable release profile. Contributor-role strings are aligned to DDEX AVS vocabulary, but full recipient-specific role mapping, display artist composites, work-level writers and splits, territory-specific deals, track releases, and recipient-specific extensions still require implementation and conformance tests.

Rights history records a user-submitted declaration. It does not verify third-party permissions, samples, beat licences, ownership or legal enforceability.
