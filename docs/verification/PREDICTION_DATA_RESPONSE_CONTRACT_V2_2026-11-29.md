# Prediction data response contract v2

**Status:** contract definition only; no production adapter or prediction integration is activated by this change.

## Purpose

V2 is an additive, explicitly versioned cross-repository response. V1 remains available and unchanged. Consumers must select a schema by the exact `contract_version`; they must not silently reinterpret a v1 payload as v2.

## Identity separation

- `canonical_identity` contains only project-owned canonical UUIDs and an explicit identity review status.
- `source_identity` contains the provider/source ID, source fixture ID and source record SHA-256.
- Source IDs are not canonical IDs. A source fixture ID must never be copied into a canonical UUID field.
- `identity_namespace` records the registry/projection/evidence versions used to produce the response.

## Readiness is split

`fixture_readiness.selection_ready` answers whether the fixture has evidence sufficient to be offered as a confirmed, exact, fresh fixture. It requires reviewed canonical fixture and team identities, confirmed scheduled lifecycle, exact timezone-safe UTC kickoff, valid provenance and fresh retained snapshot evidence.

`model_readiness` is separate. `prediction_action_ready` cannot be true unless fixture selection is ready and approved model evidence is explicitly referenced. The contract does not calculate model scores, infer missing component values, or imply that DATA_AVAILABLE means a prediction may run.

## Evidence carried

V2 includes source-reported and reviewed lifecycle status, UTC kickoff plus its evidence status, source URL, retrieval timestamp, parser version, snapshot artifact/run identifiers, collection commit SHA, payload digest, and explicit freshness age/limit/status. Missing lineage is represented as null and must not be filled with fabricated values.

## Non-goals and safety

This PR defines a schema and semantic validator only. It does not build or activate a data adapter, read from or write to provider systems, create identity approvals, confirm fixture schedules, collect data, alter v1, change model weights/TVD, write prediction ledger entries, or change prediction execution. The app's existing strict gate remains in force until a later compatibility bridge and approved model evidence are implemented.

## Validation

The test suite covers schema conformance, source/canonical ID separation, unresolved identity, unconfirmed schedule, stale snapshots, blocked model evidence, and non-available responses. The schema is JSON Schema Draft 2020-12.
