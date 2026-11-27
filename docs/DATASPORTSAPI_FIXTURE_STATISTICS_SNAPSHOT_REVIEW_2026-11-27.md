# DataSportsAPI fixture-statistics snapshots — 27 November 2026

## Purpose

Add Layer 7 provider observations from recent completed fixtures without spending calls on fixture discovery. The workflow reads the latest successful scheduled free-tier qualification artifact, selects the latest finished and fully scored fixture in each target competition from the artifact's recent seven-day window, and requests fixture statistics for at most 12 fixtures.

First-party endpoint: GET /v2/fixtures/{id}/statistics — https://datasportsapi.com/docs/fixtures/statistics/

## Daily request budget

- Existing fixture qualification: maximum 45 DataSportsAPI calls.
- Standings and squad snapshot pilot: maximum 40 calls.
- Fixture statistics snapshots: maximum 12 calls.
- Combined conservative scheduled budget: 97 calls/day, below the older 100/day internal quota reference and current DataSportsAPI Free-plan documentation of 1,000/day.
- 6.1-second spacing (under 10 calls/minute); no retries on 401/403/429.
- The first 27 November feature-snapshot run used one invalid league-name request before PR 796 fixed the mapping. That one-time failed request is retained; the corrected daily scheduled total is 97, and the 27 November total including the failed request is at most 98.

## Selection and preservation

- Input is the raw qualification report artifact from the latest successful scheduled run within 36 hours.
- Select only rows with lifecycle_raw=finished, both scores present, a target competition, a provider-native event ID, and kickoff inside the report's seven-day recent window.
- Select the latest completed fixture per competition, up to 12 competitions.
- Preserve the qualification report hash, run/artifact IDs, fixture-native IDs, raw response bytes, request URLs, retrieval timestamps, HTTP status, response headers and SHA-256.
- Keep provider-native statistic names and values. Do not map or merge them into canonical metrics until field definitions and official values are independently validated.

## Boundaries

No additional account, credential, paid call or quota override. No retries on authentication/rate-limit errors. No canonical ingestion, identity linking, source promotion, player/team impact score, model activation, training or prediction. Public accessibility remains blanket permission for private internal use; record-level quality controls still determine feature readiness.
