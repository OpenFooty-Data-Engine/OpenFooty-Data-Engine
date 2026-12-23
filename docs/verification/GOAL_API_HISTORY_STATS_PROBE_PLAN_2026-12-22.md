# GOAL API History and Statistics Probe — 2026-12-22

## Purpose

Run a bounded, read-only technical probe of the history, team-statistics, fixture-statistics and lineup endpoints. This is the next step explicitly identified in the 6 December source audit. It is not a canonical-ingestion or model-use approval.

## Fixed sample

- Everton provider team ID: `cmr7hvaw43yv8rx0660amc6is`
- Fulham provider team ID: `cmr7hvaw63yvarx06ut7n85z0`
- Retained fixture provider ID: `cmu74jmj3p3u8qu07wiaw9f4i`

## Bounded request plan

Six requests maximum, with a 250 ms gap and a 25-second timeout:

1. `GET /teams/{Everton ID}/results?limit=10&offset=0`
2. `GET /teams/{Fulham ID}/results?limit=10&offset=0`
3. `GET /teams/{Everton ID}/statistics`
4. `GET /teams/{Fulham ID}/statistics`
5. `GET /fixtures/{fixture ID}/statistics`
6. `GET /fixtures/{fixture ID}/lineups`

The collector records each HTTP status, retrieval timestamp, response byte count, SHA-256, rate-limit headers, response shape, record count and pagination metadata. Raw response bodies are retained in a workflow artifact. It stops immediately on HTTP 401, 403, 429, 5xx, network failure or invalid JSON. HTTP 400/404 is recorded as an endpoint-level failure and does not imply that the other endpoints are absent.

## Safety

- Uses the configured `GOAL_API_KEY` secret; no key is printed or persisted in artifacts.
- Requires the source-control `technical_evaluation` permission.
- No database writes, identity mapping, canonical promotion, training, prediction, model scores or weight changes.
- All data remains quarantine-only.
- Endpoint success does not establish upstream rights, source independence, accuracy or permission for downstream use. Those remain separate review gates.
