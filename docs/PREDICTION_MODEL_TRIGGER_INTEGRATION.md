# Prediction model trigger integration

## Current decision: disabled

The prediction integration is disabled. on_demand_collection_enabled=false, collection_handler_implemented=false, prediction_use_authorized=false and eligible_sources=[].

No Layer 4 fixture source is currently approved for prediction. Technical-test-only and quarantine-only sources are excluded, and collection approval is not downstream-use approval.

## Required sequence

1. The user searches for and selects a stored future fixture from the approved fixture catalogue.
2. Validate competition, season, team identities, kickoff, status, provenance and freshness without calling a provider.
3. Confirm that at least one source is DOWNSTREAM_USE_APPROVED and model_readiness.prediction=true for the exact record/feature set.
4. Confirm that the fixture passes duplicate, kickoff-conflict, lifecycle and completeness checks.
5. Only then may a prediction request be considered. No automatic prediction should run on collection or fixture discovery.

## Prohibited shortcuts

- Do not use TECHNICAL_TEST_ONLY, QUARANTINE_ONLY or COLLECTION_APPROVED observations for prediction.
- Do not call providers or perform on-demand collection as a side effect of a prediction request.
- Do not treat a green parser/test, catalogue count, mirrored dataset or public endpoint as prediction approval.
- Do not impute missing values or infer scheduled/postponed/cancelled/live states from incomplete fields.
- Canonical ingestion and redistribution remain separately gated operations.

The current integration configuration intentionally contains no eligible sources.
