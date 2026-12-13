# P10 — Engine-to-app prediction feature bundle integration review

**Date:** 2 December 2026  
**Status:** Technical transport and app consumption complete; optional evidence payload coverage remains blocked.

## Scope

P10 connected the already implemented OpenFooty v1/v2 selected-fixture response to the app's deterministic feature-evidence snapshot through a separate versioned contract bundle. It deliberately did not modify the v1/v2 response contracts or rebuild the existing feature producers.

## Merged changes

### Engine PR #1104

- Added `openfooty-prediction-feature-bundle-v1` and its strict JSON Schema.
- Added an offline builder and CLI that reads the existing v2 response and fixture-scoped wrappers under `data/prediction_feature_contracts/<canonical_fixture_id>/`.
- Supports four existing contracts: strength of schedule, standings reconstruction, official standings comparison and table ranking.
- Checks schema validity, exact fixture/team/competition/season/kickoff binding and strictly pre-kickoff timing.
- Retains payload SHA-256, bundle SHA-256 and explicit statuses: `NOT_SUPPLIED`, `INVALID`, `MISMATCHED`, `NOT_PRE_KICKOFF`, `SCOPE_UNVERIFIED` and `VALIDATED`.
- Adds the companion bundle to the existing read-only prediction fixture workflow artifact. The existing v1/v2 response contracts remain unchanged.

### App PR #694

- Reads the companion bundle from the same workflow artifact as the v1/v2 responses.
- Validates the bundle schema, request correlation, exact fixture identity, envelope SHA-256, per-contract payload SHA-256 and status/payload consistency.
- Reuses the existing app-side contract consumers to validate the payloads again.
- Passes the validated bundle and contract payloads into the deterministic evidence snapshot before the standard prediction gate.
- Keeps missing, invalid, mismatched, scope-unverified and non-feature-eligible evidence fail-closed.

## Defects found and corrected before merge

1. The engine builder initially treated the v2 validator's validation-summary return value as the response itself. It now validates the input and continues with the original response object.
2. The workflow initially pointed at a non-existent temporary response path and did not include the new bundle in the uploaded artifact. It now reads `prediction_data_response_v2.json`, writes `prediction_feature_contract_bundle_v1.json` and uploads it.
3. The app test suite uses `unittest`, not pytest. Bundle tests were converted to the repository's test runner and the snapshot regression helper was connected.
4. App validation now verifies each payload hash and rejects a `VALIDATED` entry without an actual bound payload.
5. The snapshot now blocks a contract that is schema-valid but explicitly not feature-eligible.

## Validation

- Engine PR #1104: **1,662 tests passed, 87 subtests passed, Ruff passed**.
- App PR #694: **1,397 Python tests passed**.
- App deployment verification on the merged app main commit: **105 checks passed**.
- Engine and app PRs were both merged to main.
- Post-merge main validation is tracked independently from the PR checks.

## Current evidence coverage

The engine's `data/prediction_feature_contracts/` currently contains the input-format README but no fixture-scoped payload wrappers. Therefore the bundle correctly emits all four optional entries as `NOT_SUPPLIED` for current selected-fixture requests.

When wrappers are supplied:
- Strength-of-schedule evidence can be fixture-bound to canonical team IDs and exact UTC kickoff, but incomplete ten-match or opponent-rating histories cannot be feature eligible.
- Standings reconstruction, official standings comparison and table ranking currently lack a verified canonical competition/season ID mapping in their payloads. The engine marks these `SCOPE_UNVERIFIED`, not eligible.
- Missing source evidence, incomplete points/event coverage, unsupported tie-break rules, stale snapshots and mismatched fixture identities remain explicit blockers.

The transport is complete; the underlying evidence is not being represented as complete.

## Guardrails

- No provider calls or natural collection were initiated for P10.
- No fixed daily fixture volume, minimum or maximum is imposed.
- No duplicate calculation or direct app provider fallback was introduced.
- No missing data is imputed and no approvals or canonical IDs are fabricated.
- No prediction, training or ledger write was performed by the bundle workflow.
- Model weights, TVD, feature formulas, ten-match history and 60/40 recency policy remain unchanged.
- Prediction remains disabled until all existing standard component and readiness gates independently pass.

## Next priority: P11

Populate fixture-bound contract wrappers from already retained, approved artifacts. First resolve competition/season display labels to exact canonical IDs using reviewed registries; then package existing contract outputs only when their provenance, as-of times, fixture identities and schemas validate. Do not initiate natural collection solely to complete the technical work.


## P11 follow-up — source-native fixture identity bridge

The subsequent P11 review identified and corrected a source/canonical fixture ID mismatch for SoS. See [P11 source-native SoS fixture binding review](P11_SOURCE_NATIVE_SOS_FIXTURE_BINDING_2026-12-02.md). The new bundle identity retains both source and canonical fixture namespaces. The existing retained SoS build still emits zero features because it has zero approved exact-scoped source links.
