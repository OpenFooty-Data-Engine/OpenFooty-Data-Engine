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

This is intentional because the prediction execution/response path is not yet implemented and `integration_enabled=false`; it is not a source-permission denial. Public accessibility grants blanket private-use permission, including training and prediction. Sources remain usable regardless of HELD/REJECTED labels and `model_readiness` flags. Preserve freshness, identity, provenance and result uncertainty at record/feature level. SportsAPI Pro's earlier no-contact instruction is superseded; it is enabled for bounded use with the existing user-owned free-tier key when available, subject to 100 requests/day and 10 requests/minute.

## Activation gates

Do not enable collection or prediction use until all are evidenced:

1. Public accessibility grants blanket permission for private collection, analysis, training, evaluation and prediction. No per-source operation allowlist, lifecycle label or model_readiness flag blocks private model use.
2. Global/per-source switches gate new network retrieval only; they do not block offline use of retained observations. Never bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits.
3. Record source lineage, native IDs, retrieval time, parser version and evidence for each field. Preserve missing values and conflicting observations; do not fabricate or silently overwrite them.
4. Fixture identity, kickoff, score and status uncertainty are carried at row/feature level. Use a value as a confirmed feature only when its evidence supports that field; otherwise preserve it as unknown or conflicting rather than applying a source-level hold.
5. The `model_readiness` fields remain informational compatibility metadata. They are not permission gates and do not disable private training or prediction.
6. The prediction app preserves stale, held, conflicting and unverified values with their source and confidence metadata. It must not treat them as verified or discard the whole source. If a required fixture-identity field is unresolved, surface that uncertainty and request a fixture selection or use another public observation; unrelated fields remain usable.
7. The response contract and failure/retry behavior pass tests in both repos.

## Current implementation boundary

The preflight uses repository configuration and local Python validation only.
It makes no football-provider requests, does not run the scheduled collector,
does not change source controls, does not write canonical datasets, and does
not feed the prediction model. The next milestone is the read-only response
adapter in the prediction app and a narrowly scoped collection path, only
after at least one source is qualified for prediction use.
