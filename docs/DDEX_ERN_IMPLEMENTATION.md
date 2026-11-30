# Phase 1.6 — DDEX ERN draft generation

## Delivered in this phase
- Internal XML draft builder using the DDEX ERN 4.3 namespace.
- Uses the release metadata and uploaded asset hashes already stored by NOKTASIZ.
- XML is generated only for an authenticated owner of the distribution request.
- The endpoint returns an XML attachment for review and partner-mapping work.

## Important interoperability boundary
This output is explicitly an **internal draft**, not a declaration of DDEX conformance.
A namespace and schema-version attribute do not prove conformance. Before sending to a DSP,
NOKTASIZ must obtain the exact applicable ERN XSD and release profile, validate against
that XSD, complete all mandatory profile-specific fields, map sender/recipient party IDs,
and pass the recipient's implementation and certification process. No external submission
or live delivery is enabled by this phase.

The generator currently uses safe XML serialization and includes the resource/release/deal
sections, identifiers when present, asset hashes and release metadata. Some partner-specific
and profile-specific structures remain to be mapped against the licensed current schema.

## Next implementation steps
1. Add the exact ERN 4.3.2 XSD/profile bundle and record its provenance/version.
2. Add XSD validation and reject export as ready when validation fails.
3. Add contributor, territory, commercial-model, takedown and language mappings.
4. Add UPC/EAN and ISRC assignment workflows with agency-authorized ranges.
5. Add partner contract tests only after a real partner API contract is supplied.

## Endpoint
`GET /api/v1/distribution/requests/{request_id}/ddex-ern`

Returns `application/xml`. It is an internal draft download only.
