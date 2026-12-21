# Layer 9 offline artifact review — 2026-11-21

## Scope and evidence

This review independently inspected the private GitHub Actions artifact produced by workflow run
[44876550515](https://github.com/CyGhJa002/OpenFooty-Data-Engine/actions/runs/44876550515).

- Artifact: `sportsapipro-stratified-fixture-sample-44876550515`
- Artifact ID: `14695649741`
- Artifact SHA-256: `5dbee1a2b69d84f6f4b34bf6f28c6735ea891e2c63185c6b7a596266d6e9ee11`
- Frozen frame: 6,149 events; frame SHA-256 `d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec`
- Sample: 548 fixtures, seed `20261120`, 548 non-empty strata
- Requested UTC date: 2026-11-21
- Snapshot: 2026-11-20T19:15:07.068670Z

The downloaded ZIP's SHA-256 was recomputed and matches the GitHub artifact digest. The manifest's canonical JSON SHA-256 (sorted keys, compact separators) matches the declared manifest hash `466868e1c84c2a2ec4a7c3fb9ae12775980450be3b5c90a4b0391fdbbc0f0400`. The 548 manifest event IDs match the 548 verification-record event IDs exactly, with no duplicate IDs. The six-field outcome totals recompute to 3,288, and the checked outcome count recomputes to 405; both match the verification summary.

## Current evidence coverage

- 68/548 fixtures have at least one field checked.
- 65 fixtures have all six fields checked; 3 are partial.
- 480 fixtures have no checked fields.
- 405/3,288 field outcomes are checked; 2,883 remain `not_checked`.
- 74 source-family IDs appear in the evidence; all 74 are still marked `unknown` for upstream independence. Verified-independent families: **0**.
- Identity register: 209 evidence-backed mappings.
- Unresolved identity queue: 3,137 items.
- Status adjudications: 34 classified; 514 unclassified.
- The artifact keeps canonical ingestion, model-use authorization and prediction readiness false.

### Field outcomes in the current 68-fixture evidence subset

| Field | Match | Alias-only | Mismatch | Uncertain | Not found | Not checked |
|---|---:|---:|---:|---:|---:|---:|
| Home team | 33 | 33 | 2 | 0 | 0 | 480 |
| Away team | 36 | 31 | 1 | 0 | 0 | 480 |
| Competition | 18 | 48 | 1 | 1 | 0 | 480 |
| Country | 65 | 0 | 0 | 0 | 0 | 483 |
| Kickoff UTC | 43 | 0 | 9 | 14 | 2 | 480 |
| Status | 57 | 0 | 2 | 7 | 2 | 480 |

These are field outcomes from the currently checked subset, **not** an overall provider accuracy estimate. Alias-only, uncertain, not-found and not-checked outcomes must remain distinct from exact matches.

## Statistical limitation

The current design has 548 strata and selects one event in each stratum. The artifact correctly reports confidence intervals as
`NOT_ESTIMABLE_FROM_CURRENT_DESIGN`: there is no within-stratum replication from which to estimate the required variance. Do not publish a global accuracy percentage or conventional confidence interval from this sample.

Before making a statistical accuracy claim, define and freeze a revised design with multiple independently selected events per stratum where possible, explicit treatment of singleton strata, documented inclusion probabilities and weights, and an estimator/variance method suitable for the actual multistage selection process. Preserve the current sample as a targeted diagnostic/evidence set; do not silently replace it.

## Priority actions

1. **Resolve source-family lineage and independence.** Review the 74 source families, identify the actual publisher/operator and any known upstream feed for each, and preserve evidence. An official federation or club page is valuable primary evidence, but do not label it technically independent of SportsAPI Pro unless the upstream relationship is established. Keep all unresolved families at `unknown`.
2. **Continue fixture verification.** Complete the 3 partial records and the 480 unchecked fixtures. Prioritize existing mismatches, uncertain kickoff/status cases, postponed/cancelled events, and fixtures whose official calendars disagree with provider observations.
3. **Redesign the statistical sample.** Add replication within strata or use a justified multistage design that permits valid variance estimation. Freeze the frame and seed before verification, and keep uncertain/missing cases out of the match denominator.
4. **Keep source rights separate from technical accuracy.** A fixture matching an official schedule does not by itself grant rights to collect, store, redistribute or use provider data.
5. **Keep SportsAPI Pro qualification-only.** No canonical ingestion, public redistribution, training or prediction use is authorized by this audit.
6. **Continue 11footy qualification separately.** Its prior evidence shows a mathematically valid Ed25519 signature from an unauthenticated signer and a matching archive checksum, but signer identity, upstream lineage/rights, intended model-use scope, independent reconciliation and later-release freshness remain unresolved.
7. **Re-run Layer 12 only after critical Layer 9 defects are resolved.** Production readiness must use real integration evidence and must not be inferred from successful documentation or workflow commits alone.

## Decision

Layer 9 remains **IN PROGRESS**. The identity register and unresolved queue are implemented and populated, and the offline verification artifact is internally consistent. However, only 68 fixtures have any field-level evidence, no source family has verified upstream independence, and the sample design cannot currently support confidence intervals. No provider promotion, canonical ingestion, model use or prediction-ready claim is justified.
