# OpenFooty prediction data contract v1

**Contract ID:** `openfooty-prediction-data-v1`  
**Owner:** OpenFooty Data Engine  
**Consumer:** football-prediction-app  
**Direction:** Engine → app, read-only  
**Status:** Schema defined; stored-data adapter and cross-repository acceptance tests pending.

## Boundary

The engine returns stored canonical observations for one explicitly selected fixture. The app consumes the response without modifying source observations or canonical records. The engine does not calculate prediction probabilities, model readiness, TVD, or model features.

A `DATA_AVAILABLE` response means the requested stored fixture/profile envelope was returned. It does **not** mean every model component is present or that a standard prediction is eligible. The app remains responsible for its strict component-readiness gate.

## Versioned schema

The normative JSON Schema is `contracts/prediction-data-response.v1.schema.json`.

Required envelope fields:
- `contract_version`: exact contract identifier.
- `request_id`: correlation ID matching the originating fixture request.
- `generated_at_utc`: response generation timestamp in UTC.
- `response_status`: `DATA_AVAILABLE`, `FIXTURE_NOT_FOUND`, `FIXTURE_AMBIGUOUS`, `DATA_INCOMPLETE`, or `ERROR`.
- `fixture`: canonical fixture identity, competition/season/team IDs, ordered teams, kickoff and lifecycle status; null only when no unique fixture can be returned.
- `team_profiles`: home and away profile envelopes, recent match observations, optional availability evidence and provenance.
- `diagnostics`: explicit missing fields, invalid observations, conflicts and warnings.

## Evidence and missingness

- Every contributing source observation carries source ID, retrieval timestamp and validation status.
- Source-native IDs remain separate from canonical fixture/team IDs.
- Source update timestamps, payload hashes, parser versions, source URLs and raw-evidence references are included when the source adapter has them.
- Missing values remain JSON null or are listed in diagnostics. Invalid/conflicting observations are not silently converted into valid numeric values.
- The contract does not require an upstream payload to be embedded. An evidence reference is retained when available; absence of a reference must not be described as raw-payload preservation.
- No source is fetched as a side effect of reading this response.

## Failure and retry semantics

- `FIXTURE_NOT_FOUND`: no exact stored fixture matched the request.
- `FIXTURE_AMBIGUOUS`: multiple stored fixtures match; the consumer must not guess.
- `DATA_INCOMPLETE`: a unique fixture exists but the stored context is incomplete.
- `ERROR`: processing failed; diagnostics should identify a stable error code.
- Retry is safe only for read operations. Repeating a request with the same request ID must not create or mutate canonical records.

## Compatibility

Breaking field meaning, required fields, identity rules or timestamp semantics requires a new contract major version. Additive optional fields may be introduced only when older consumers can safely ignore them. Both repositories must test the same golden response fixtures before activation.

## Activation gates

1. Engine adapter reads canonical stored data only and is independently tested.
2. The response validates against the schema and preserves source/canonical identity separation.
3. The app validates the response, request correlation, UTC timestamps, fixture identity and provenance.
4. Missing, stale, ambiguous, invalid or conflicting evidence fails closed.
5. Cross-repository golden fixtures and integration tests pass.
6. The global integration switch remains OFF until all gates pass.
