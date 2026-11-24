# Prediction-model-triggered OpenFooty integration

## Purpose

The prediction application may request an on-demand refresh for one selected
fixture. OpenFooty remains an independent collection and validation engine;
the prediction application is a downstream, read-only consumer. Public accessibility grants project permission for private model training and prediction. A request from the model does not bypass technical access controls, identity, freshness, provenance or data-quality gates.

The first milestone is a bounded preflight workflow. It validates the request
and reports whether collection and prediction use are operationally ready. The
project policy permission flag is true, but this workflow does not yet collect
or return football data.

## Trigger mechanism

The prediction application dispatches
.github/workflows/prediction-fixture-request.yml through the GitHub Actions
workflow_dispatch API, then reads the run and downloads its seven-day response
artifact. Store the token only in the prediction app hosting platform's secrets.
It needs the minimum repository permissions to dispatch a workflow and read
the run and artifact. Never commit the token or include it in request JSON.

This workflow is separate from the daily collector and cannot start the full
scheduled collection.

## Request contract

Send the workflow dispatch two inputs: request_id (the same correlation identifier) and request_json. The request_json value must be one JSON object with exactly these fields:

| Field | Type | Rule |
|---|---|---|
| request_id | string | 8–80 safe identifier characters; unique per request |
| competition_id | string | Exact ID from the configured competition catalogue |
| season_id | string | Exact catalogue ID for the configured 2026/27 season |
| home_team | string | Non-empty, at most 100 characters |
| away_team | string | Non-empty, at most 100 characters; different from home |
| kickoff_date | string | ISO date YYYY-MM-DD |

No provider name, URL, arbitrary command, file path, API key, or free-form
source instruction is accepted.

## Current safety response

The response is currently BLOCKED_NOT_PREDICTION_READY. It records the request,
UTC timestamp and integration gates, while explicitly setting
collection_started=false, data_returned=false, prediction_ready=false and
provider_requests_attempted=0.

This is intentional. Public accessibility permits private model use under the
project policy, but current sources still have unresolved freshness, identity,
provenance and model-readiness checks. No source is model-ready or enabled for
prediction use by this integration. SportsAPI Pro remains disabled under the
user's explicit no-contact instruction.

## Activation gates

Do not enable collection or prediction use until all are evidenced:

1. A current-season source passes freshness and fixture-identity checks.
2. The source is reachable through a public route without bypassing access controls; record source lineage and preserve unknowns rather than fabricating them. A separate rights approval is not required solely for private model use under the project policy.
3. The source status is COLLECTION_APPROVED or DOWNSTREAM_USE_APPROVED and its model_readiness.prediction flag is true after the Model Data Readiness Gate passes. Quarantine, technical-test, held, discovered and assessment-required sources are excluded; explicit source-specific user restrictions override the public-accessibility default.
4. The fixture resolves unambiguously; unresolved aliases are held.
5. Returned fields carry source URL, retrieval time, parser version, native
   identity where available, and verification status.
6. The prediction app rejects stale, held, conflicting, or unverified values.
7. The response contract and failure/retry behavior pass tests in both repos.

## Current implementation boundary

The preflight uses repository configuration and local Python validation only.
It makes no football-provider requests, does not run the scheduled collector,
does not change source controls, does not write canonical datasets, and does
not feed the prediction model. The next milestone is the read-only response
adapter in the prediction app and a narrowly scoped collection path, only
after at least one source is qualified for prediction use.
