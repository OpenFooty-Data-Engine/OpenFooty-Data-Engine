# Prediction response v2 producer — A3.5a

**Status:** implementation candidate; offline CI verification pending  
**Scope:** read-only v2 response production from an existing canonical CSV snapshot and separately reviewed evidence registries.

## What changed

- Added `src/openfooty/prediction_response_v2.py`.
- Added `tests/test_prediction_response_v2.py`.
- Extended `.github/workflows/prediction-fixture-request.yml` to emit `prediction_data_response_v2.json` alongside the unchanged v1 response artifact.
- The workflow still uses the latest successful canonical collection artifact under its existing 36-hour freshness policy. It does not start a collection run or call a football provider.

## Evidence rules

The producer resolves the requested source fixture only within the retained `fixtures.csv` and `teams.csv` snapshot, with exact competition, season, home/away order and source-calendar date matching. It then invokes the existing canonical fixture projection and fixture-readiness assessment.

Canonical fixture and team UUIDs are emitted only from the reviewed team identity registry and reviewed fixture identity registry. Source-native team/fixture IDs remain in their own source namespace. The source status label is not schedule confirmation: a reviewed schedule evidence record is required, and a mismatch remains conflicted.

The producer requires an explicit positive freshness limit (the workflow supplies 36 hours) and preserves the source row's HTTPS URL, retrieval timestamp and parser version. It attaches collection run, artifact and commit lineage where available. It does not reinterpret the row hash as a raw-payload hash.

If any registry is absent, an empty in-memory evidence view is used only to produce an explicitly blocked response. The missing registry is named in diagnostics; no identity, schedule approval, kickoff or freshness evidence is invented. A found exact fixture envelope returns `DATA_AVAILABLE`; the independent `fixture_readiness.selection_ready` flag remains false unless all identity, schedule, kickoff, provenance and freshness gates pass. Thus `DATA_AVAILABLE` never implies selection or prediction readiness.

## Embedded home/away evidence\n\nThe v2 response now includes an optional `home_away_evidence` object when the selected fixture has reviewed canonical fixture/team identities and both canonical history profiles are available. It is built from those profiles, preserves venue-split descriptive totals and fixture/result/statistics provenance, and is validated against the exact canonical fixture UUIDs, competition, season and kickoff. If reviewed identity or profile inputs are unavailable, the field remains null and the response diagnostics retain the blocker.\n\nThe feature is evidence only: it does not compute a home/away model score, change the existing 10% weight, or enable prediction execution. The standalone v1 feature schema remains pinned separately by the app.\n\n## Prediction remains blocked

Every response sets `prediction_action_ready=false` and model readiness to blocked because the v2 response does not provide approved model-component evidence. Team profiles remain null until their history can be joined through approved canonical team identities without crossing ID namespaces. No model call, feature snapshot, prediction or ledger write is performed.

## Verification coverage

Offline tests cover:
- fully reviewed fixture identity and schedule evidence;
- missing registries and no minted canonical IDs;
- source-reported scheduled status without reviewed schedule confirmation;
- source-record hash mismatch;
- source/canonical identity separation;
- selection readiness remaining distinct from prediction-action readiness;
- v2 JSON Schema conformance for the ready response.

## Current repository evidence limitation

At implementation time, the repository contains the reviewed team identity seed snapshot, but no checked-in reviewed fixture identity registry or reviewed schedule evidence registry at the workflow paths. Therefore ordinary workflow output will remain `DATA_INCOMPLETE` until those reviewed registries are deliberately supplied. This is intentional fail-closed behavior, not a producer failure.

## Non-goals and guardrails

- No natural collection or provider request.
- No writes to canonical datasets, databases or prediction ledger.
- No identity/schedule approvals or automatic promotions.
- No v1 schema or v1 response behavior change.
- No model weight, feature formula or TVD change.
- No app picker integration in A3.5a; that follows only after the producer and identity bridge are verified.
