# P12.2 — additive cross-source fixture identity contract

**Status:** validator/schema implementation proposed; no candidate link is approved or consumed by the prediction app.

## Why this is separate from P11

P11 correctly binds an SoS payload's source-native target ID to the selected response's own `source_identity`. The retained SoS evidence is from `11footy`, while the current OpenFooty fixture catalogue uses `openfootball_football_json`. These IDs belong to different namespaces and must never be compared as if they were equal.

This contract adds an explicit relationship between two source records and a canonical fixture. It does not weaken the existing same-source equality check. The app must continue to verify the selected response against its own source ID and source fixture ID; the cross-source link is a separate, independently versioned assertion.

## Record requirements

Each link retains both source namespaces, source fixture IDs, source competition/season IDs, raw record SHA-256 hashes and source-reported UTC kickoff values. It also carries the independently established canonical competition, season and ordered home/away team UUIDs.

- `candidate`: exact explicit UTC kickoff match; no canonical fixture UUID, reviewer identities or approval timestamp.
- `approved`: exact UTC kickoff match plus canonical fixture UUID, evidence references, exactly one authenticated project-owner reviewer (`github:jacksonader003-ship-it`) and UTC review timestamp.
- `blocked`: kickoff conflict or unverifiable kickoff; no canonical fixture UUID or review metadata.
- Source keys are unique across the registry. One source-native ID is never treated as the other source's ID.
- Reversed home/away order is not equivalent.
- Names, dates, source ordering and inferred timezones are not sufficient.
- Hashes and source-native values are retained; source records are not rewritten.

## Retained P12 audit boundary

The prior offline comparison found 380/380 ordered canonical team pairings, 329 exact kickoff matches and 51 kickoff conflicts. The 329 are candidates for explicit review, not approved mappings. The 51 conflicts remain blocked. The OpenFootball artifact has no explicit timezone field; the earlier audit interpreted its local kickoff values using the recorded Europe/London competition timezone. That interpretation must be retained as an explicit evidence assumption and must not be silently generalized to other competitions or seasons.

The retained 11footy snapshot was retrieved 24 November and its latest played fixture was 8 November. It is stale for current fixture selection. This contract does not refresh it or make it eligible as current fixture evidence.

## Non-goals and safety

- No source collection or provider request.
- No source ID equality relaxation in P11.
- No automatic canonical fixture ID minting or team-link approval.
- No use of 2026/27 team membership to infer 2025/26 membership.
- No SoS calculation duplication, feature activation, prediction, training or ledger write.
- No fixture-count thresholds; any number of valid fixture records can be represented.
- No model weights, TVD or ten-match recency changes.

## App integration required before consumption

The app must validate the selected OpenFootball response using P11 as before, then separately validate the SoS source-native identity against an approved cross-source link whose canonical fixture/team/scope/kickoff tuple exactly matches the selected canonical fixture. Candidate, blocked, stale, missing, duplicate or hash-mismatched links remain ineligible. Until that consumer integration and registry review exist, no SoS payload may become feature-eligible through this contract.


## Review-control alignment

Approved links require **the authenticated project owner (`github:jacksonader003-ship-it`)**, evidence references and a UTC review timestamp. A missing, additional, or non-owner reviewer identity cannot approve a canonical fixture relationship. This applies the project's single authenticated project-owner approval control; the validator never performs the approval itself.


## Source retrieval and timezone provenance

The source schema now preserves `source_retrieved_at_utc`, `source_kickoff_timezone` and `source_kickoff_timezone_basis` for both source records. If either source kickoff timezone is derived from the other source's competition timezone, the link must carry `kickoff_assumption_review_status=UNREVIEWED` or `REVIEWED`. An approved link with a cross-source timezone assumption is rejected until that assumption is explicitly reviewed. The retained OpenFootball EPL data has a blank timezone field; the 11footy-reported `Europe/London` timezone is therefore recorded as an unreviewed assumption, not source-reported OpenFootball metadata.
