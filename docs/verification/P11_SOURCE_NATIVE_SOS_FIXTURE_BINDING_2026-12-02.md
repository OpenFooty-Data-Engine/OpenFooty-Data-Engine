# P11 — Source-native strength-of-schedule fixture identity binding

**Date:** 2 December 2026  
**Status:** Technical identity bridge complete; current SoS evidence coverage remains blocked.

## Defect identified

The engine's strength-of-schedule feature producer emits `target_fixture.fixture_id` as the source-native fixture ID and separately includes `source_id`. The v2 selected-fixture response carries both a canonical fixture UUID and an explicit `source_identity` object. The P10 bundle initially compared the SoS source-native fixture ID directly with the canonical fixture UUID.

That comparison was incorrect and would mark a legitimate SoS payload as mismatched even when its exact source record, canonical teams, competition, season and kickoff all agreed.

## Merged corrections

### Engine PR #1106

- Added `source_id` and `source_fixture_id` to the bundle's fixture identity schema and wrapper binding.
- Updated the SoS matcher to compare the feature's source-native target fixture ID and source namespace to the v2 response's `source_identity`.
- Kept canonical fixture ID separate and independently preserved.
- Continues to verify source competition and season IDs, exact timezone-aware UTC kickoff, canonical home/away team IDs and pre-kickoff as-of time.
- Added a regression test that builds a schema-valid SoS feature using a source-native target ID and proves it binds to the exact canonical v2 fixture while remaining ineligible when both team histories are empty.

### App PR #696

- Extended the bundle schema and validator to require both source and canonical fixture identity.
- Compares source identity against the v2 response and the app's adapted selected-fixture context.
- Updates offline bundle and client fixtures; no source-native ID is accepted as a canonical ID.

## Validation

- Engine PR #1106: **1,663 tests passed, 87 subtests passed, Ruff passed**.
- App PR #696: **1,399 Python tests passed**.
- Both PRs merged to main.
- Post-merge main checks are running separately.

## Existing SoS evidence audit

The existing successful canonical SoS build artifact from workflow run [46688352293](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46688352293) was inspected offline.

| Measure | Result |
|---|---:|
| History input rows | 760 |
| History projected rows | 0 |
| Exact approved source links | 0 |
| Target fixtures | 270 |
| Emitted SoS features | 0 |
| Blocked target fixtures | 270 |

The build's blockers identify `NO_EXACT_SCOPED_SOURCE_LINK` for both sides. This is an evidence/identity-link coverage blocker, not a defect in the new bundle transport. No artificial or substitute feature payload was created.

The current competition-season scope catalogue also reports `NOT_JOINABLE_NO_APPROVED_APP_TO_ENGINE_COMPETITION_SEASON_CROSSWALK`. That crosswalk must be independently established before standings-family labels can be treated as canonical scope.

## Guardrails

- No provider calls or natural collection were initiated.
- No source-link approvals, canonical IDs or competition-season mappings were fabricated.
- No fixture volume constraints introduced.
- No duplicate SoS calculations, model score, prediction, training or ledger write.
- No imputation or weight redistribution.
- Model weights, TVD, ten-match history and 60/40 recency policy unchanged.

## Next priority: P12

Resolve the exact reviewed app-to-engine competition-season crosswalk and exact source-to-canonical team links from retained evidence. Only then populate fixture-scoped contract wrappers. Until those links exist, all missing/unverified evidence remains blocked.
