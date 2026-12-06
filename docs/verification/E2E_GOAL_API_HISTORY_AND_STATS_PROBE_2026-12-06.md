# GOAL API Single-Source History and Statistics Probe

**Audit date:** 2026-12-06  
**Probe status:** NOT EXECUTED. This document records retained schedule evidence only; it does not claim a live history/statistics request.

## Retained one-source fixture evidence

- Provider namespace: goal_api
- Existing request: GET /v1/fixtures/date/2026-12-06
- Existing request outcome: HTTP 200 / COMPLETE
- Fixture: Everton vs Fulham
- Provider fixture ID: cmu74jmj3p3u8qu07wiaw9f4i
- Everton provider team ID: cmr7hvaw43yv8rx0660amc6is
- Fulham provider team ID: cmr7hvaw63yvarx06ut7n85z0
- Competition candidate: Premier League / eng-pl
- Season candidate: 2026/2027 / eng-pl:2026-27
- Kickoff: 2026-12-06T14:00:00Z
- Provider lifecycle: SCHEDULED
- Retrieved at: 2026-12-05T12:38:56.626309Z
- Retained artifact: #15932846882, raw/003_544e33edf516.json
- Response SHA-256: 544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd
- Cache marker: source=cache

This is a single-source fixture-existence candidate. No second provider is required to establish existence. The candidate is not an approved canonical fixture: GOAL API team_source_links are not approved and no canonical fixture ID is assigned.

## Requested follow-up endpoints — not queried in this probe

The retained artifact does not contain response evidence for:
- GET /v1/teams/{team_id}/results (Everton and Fulham)
- GET /v1/teams/{team_id}/statistics
- GET /v1/fixtures/{fixture_id}/statistics
- GET /v1/fixtures/{fixture_id}/lineups

No HTTP status, request timestamp, response hash, pagination details, match counts or result semantics are available for these endpoints in the retained artifact. The history/statistics probe was not run; do not infer endpoint success from API documentation or a separate workflow's generic provider smoke checks.

## History and feature readiness

- OpenFootball's separate retained 2026/27 artifact reports 4 completed results each for Everton and Fulham. This is not GOAL API history evidence.
- GOAL API 10-match history counts: unknown / not queried.
- GOAL API fixture/team statistics: unknown / not queried.
- GOAL API lineup/availability response: unknown / not queried.
- No approved model-component scores are established by this schedule-only artifact.

## Safe next action

Run a bounded read-only GOAL API workflow using the configured GOAL_API_KEY to query the listed endpoints, capture the exact HTTP status, request time, response hash, pagination and record counts, and stop safely on authorization/rate-limit/server errors. Use only GOAL API for this probe; no cross-provider corroboration is required. Do not write the database, create/approve identity links, generate model scores, predict, train or change weights.
