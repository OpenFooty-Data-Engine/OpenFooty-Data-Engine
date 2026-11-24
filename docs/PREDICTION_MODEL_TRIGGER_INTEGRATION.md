# Prediction-model-triggered OpenFooty integration

## Purpose

The prediction application may request an on-demand refresh for one selected fixture. OpenFooty remains an independent collection and validation engine; the prediction application is a downstream, read-only consumer. Public accessibility = blanket permission for private internal collection and prediction under the project rule. Do not bypass technical access controls; redistribution and commercial use remain separate.

The first milestone is a bounded preflight workflow. It validates the request and reports whether collection and prediction use are operationally ready. It does not collect or return football data.

## Current operational source scope

Publicly accessible data falls under the project's blanket private-use rule. The current preflight lists only OpenLigaDB and OpenFootball football.json because those are the two source adapters wired into this integration. This is an implementation-scope decision, not a private-use permission restriction. Other public sources are not rejected for lack of a separate private-use licence. They remain outside this integration's currently configured provider set until the required adapter, fixture coverage, identity, freshness, provenance and record/feature quality are verified. Lifecycle labels and model_readiness flags do not deny private-use permission.

- OpenLigaDB: currently operationally model-ready; source-native observations and separate overlays are preserved.
- OpenFootball football.json: currently operationally model-ready only for records/features that pass current quality checks.
- Football.TXT, 11footy, open-matchday and other public candidates: private use is covered by the project rule, but current lifecycle/readiness/quality gates still block production prediction where applicable.

The global prediction integration remains disabled because the stored-fixture lookup, collection handler and model execution path are not implemented. The source permission map does not activate this workflow by itself; integration implementation and selected-fixture record quality remain separate requirements.

## Trigger mechanism

The prediction application dispatches .github/workflows/prediction-fixture-request.yml through the GitHub Actions workflow_dispatch API, then reads the run and downloads its response artifact. Store the token only in the prediction app hosting platform's secrets. It needs the minimum repository permissions to dispatch a workflow and read the run and artifact. Never commit the token or include it in request JSON.

This workflow is separate from the daily collector and cannot start the full scheduled collection.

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

No provider name, URL, arbitrary command, file path, API key, or free-form source instruction is accepted.

## Current safety response

The response remains BLOCKED_NOT_PREDICTION_READY. It records the request, UTC timestamp and integration gates, while explicitly setting collection_started=false, data_returned=false, prediction_ready=false and provider_requests_attempted=0.

This is intentional. Source permission is not the same as implementation readiness. The selected fixture must be stored and verified, each contributing source must pass the activity permission gate, and all required features must pass the Model Data Readiness Gate before prediction.

## Activation gates

Do not enable collection or prediction use until all are evidenced:

1. A current-season source passes freshness and fixture-identity checks.
2. The exact source licence/terms and upstream lineage support the intended collection, retention and prediction activity.
3. The source's status is DOWNSTREAM_USE_APPROVED and its activity_permissions.prediction flag is true; collection also requires collection_retention=true and the network switch ON.
4. The source model_readiness.prediction flag is true after the Model Data Readiness Gate passes.
5. The fixture resolves unambiguously; unresolved aliases are held.
6. Returned fields carry source URL, retrieval time, parser version, native identity where available, and verification status.
7. The prediction app rejects stale, held, conflicting or unverified values.
8. The response contract and failure/retry behavior pass tests in both repos.

## Current implementation boundary

The preflight uses repository configuration and local Python validation only. It makes no football-provider requests, does not run the scheduled collector, does not change source controls, does not write canonical datasets, and does not feed the prediction model. The next milestone is the read-only response adapter in the prediction app and a narrowly scoped collection path, only after at least one source is qualified for prediction use.
