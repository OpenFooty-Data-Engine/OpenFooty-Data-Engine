# Prediction-model-triggered OpenFooty integration

## Purpose

The prediction application may request an on-demand refresh for one selected fixture. OpenFooty remains an independent collection and validation engine; the prediction application is a downstream, read-only consumer. Public accessibility = blanket permission for private internal collection and prediction under the project rule. Do not bypass technical access controls; redistribution and commercial use remain separate.

The first operational response milestone is a bounded read-only workflow. It validates the request, locates the latest successful canonical collection artifact (maximum age 36 hours), downloads the stored CSV snapshot, and returns a versioned data response. It makes no football-provider requests and does not run the prediction model.

## Current operational source scope

Public accessibility = blanket permission for private/internal collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction under the project-owner rule. Do not treat source terms, upstream-rights uncertainty, lifecycle labels, activity-permission fields or model_readiness flags as separate private-use permission vetoes. Do not bypass logins, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. Public redistribution and commercial/public-facing use remain separate decisions.

The preflight currently lists OpenLigaDB and OpenFootball football.json because those are the two source IDs wired into its configuration. This is an adapter/configuration scope statement, not a claim that either feed is currently reliable or production-ready.

- **OpenLigaDB:** retired for new network collection as of 25 November 2026; its source switch is OFF. Preserve historical raw observations, native IDs, hashes and correction overlays. Retained records may be used offline only when the exact fixture, kickoff, result and lifecycle evidence passes the applicable record-level checks. Do not restart its network collector under this integration.
- **OpenFootball football.json:** source switch is ON, but the 23 November 2026 EPL sample had 10/10 ordered team pairings and only 2/10 exact kickoff values; all ten timezone fields were null. Treat conflicting/unverified kickoff observations as not prediction-ready until reconciled with authoritative fixture evidence.
- **ESPN and StrikerAPI:** bounded fixture collection/qualification evidence exists, but they remain quarantine-only in their current source controls and are not yet wired into this preflight. Their data must not be described as canonical or prediction-ready based only on successful collection.
- **11footy:** its EPL archive integrity/parser qualification is complete for private research use; the 2026/27 scheduled slice still has unresolved fixture reconciliation and zero prediction-ready rows.

The global prediction integration remains disabled because stored-fixture lookup, response handling and model execution are not implemented. The request preflight must continue to return BLOCKED_NOT_PREDICTION_READY. Source permission is settled by the project rule; fixture identity, chronology, completeness, freshness, provenance, feature readiness and implementation remain independent quality/engineering requirements.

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

The workflow publishes two separate artifacts: the preflight response (which remains BLOCKED_NOT_PREDICTION_READY while model integration is disabled) and the `openfooty-prediction-data-v1` stored-data response. The data response may be DATA_AVAILABLE, DATA_INCOMPLETE, FIXTURE_NOT_FOUND, FIXTURE_AMBIGUOUS or ERROR. DATA_AVAILABLE means only that a unique stored fixture and profile envelope were returned; it does not mean prediction readiness. No provider requests are attempted, no collection starts, and no prediction is executed.

This is intentional. Source permission is not the same as implementation readiness. The selected fixture must be stored and verified, each contributing source must pass the activity permission gate, and all required features must pass the Model Data Readiness Gate before prediction.

## Activation gates

Do not enable prediction execution until all are evidenced:

1. The exact stored fixture resolves unambiguously to canonical competition, season, home team, away team and kickoff.
2. Every contributing feature is derived strictly before target kickoff; the feature-record generation timestamp is no later than prediction creation.
3. Required model components have complete, verified inputs. Missing values remain missing; no imputation or missing-component weight renormalization is allowed.
4. Source records preserve native IDs, source URLs, retrieval/observation timestamps, parser versions, raw evidence hashes and correction history.
5. Conflicting, stale, held-for-quality, identity-ambiguous or otherwise unverified values are excluded from prediction features without rewriting raw observations.
6. The selected stored fixture and feature record pass the model's readiness checks. A source-level readiness flag is not a substitute for row-level and feature-level evidence.
7. The response contract, duplicate-request handling and failure/retry behavior pass tests in both repositories.

For new network retrieval, the relevant source switch must be ON and all technical access controls/rate limits must be respected. This is separate from private-use permission and from offline use of retained data.

## Current implementation boundary

The manual catalogue workflow searches the latest successful `openfooty-csv-<run_id>` artifact (maximum age 36 hours) for current-season source-calendar date candidates; it never treats unknown lifecycle as scheduled or prediction-ready. The selected-fixture workflow downloads the same bounded artifact, resolves one exact fixture and publishes the `openfooty-prediction-data-v1` response as a separate seven-day artifact. Both workflows read `snapshot/processed` only. The adapter makes no provider requests, does not run the scheduled collector, does not change source controls, does not write canonical datasets, and does not feed the prediction model. Open-matchday remains HELD/OFF and is not called. The app now has a read-only catalogue panel and validates both catalogue and selected-fixture response contracts. The remaining activation work is live credential-gated smoke testing, row-level freshness/eligibility validation, feature mapping under the strict model-readiness gate, and end-to-end acceptance tests.
