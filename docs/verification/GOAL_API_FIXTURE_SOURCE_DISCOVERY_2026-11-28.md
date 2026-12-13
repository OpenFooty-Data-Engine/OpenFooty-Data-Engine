# Layer 4 — GOAL API fixture source discovery (28 November 2026)

## Discovery result

**Technical candidate only — not yet qualified or enabled.**

GOAL API publishes a football REST API with league fixtures, date-filtered fixtures, stable-looking provider match identifiers, UTC kickoff fields, status fields and pagination. Its official documentation describes:

- Base URL: https://api.goal-api.com/v1
- Authentication: Authorization: Bearer API key
- League discovery: GET /leagues?search=
- League fixtures: GET /leagues/:id/fixtures
- Date-filtered fixtures: GET /fixtures/date/:date?leagueId=&limit=&offset=
- Fixture time field: kickoffUtc (ISO-8601 UTC)
- Pagination: data plus pagination.total, limit, offset and hasMore
- Status: matchStatus, with related clock/period fields for live fixtures

The provider's official material advertises a free tier with 1,000 requests/day and no credit card. Its France Ligue 2 coverage page lists 3,026 historical/current matches and 224 upcoming fixtures for 2026/27. This makes GOAL API a useful candidate for the Layer 4 Ligue 2 gap, including testing whether it observes the official Rodez–Reims fixture that was absent from the 28 November Highlightly capture.

## Proposed bounded qualification

- Discover league IDs by exact competition name and country/region; do not accept ambiguous matches.
- Query a rolling seven-day UTC window across the 20 registered competitions.
- Planned baseline: 20 league lookups + up to 140 date-filtered fixture calls = 160 requests, plus pagination only where required.
- Enforce a local hard cap of 220 requests per run, preserve rate-limit headers, and stop immediately on 401/403/429 or malformed response shape; no blind retries.
- Preserve raw JSON response bodies, response hashes, retrieval timestamps, provider-native IDs, team IDs/names, kickoffUtc and matchStatus.
- Validate fixture identity, UTC timestamps, query-date consistency, duplicates and lifecycle status before comparing with existing providers.

## Evidence and limits

- Official documentation: https://goal-api.com/documentation
- Official France Ligue 2 coverage page: https://goal-api.com/coverage/france-ligue-2-api
- Official free-tier description: https://goal-api.com/what-is-goal-api
- Official fixture endpoint walkthrough: https://goal-api.com/blog/football-fixtures-standings-page

The public coverage page currently lists 224 upcoming Ligue 2 fixtures, but this does not prove the API will return every fixture in the requested window or that the missing Rodez–Reims record is present. The 20-competition coverage set has not yet been fully checked against GOAL API's per-competition coverage pages.

Upstream feed lineage and independence from existing providers have not been established. GOAL API must not be counted as independent corroboration until this is investigated and the fixture-level comparisons demonstrate independent observations.

## Current state

- Discovery: completed.
- API key: no key was supplied to this qualification session; the presence of a GitHub Actions secret was not inspected.
- Live API requests: none performed.
- 20-competition coverage: not qualified.
- Fixture identity and lifecycle: not qualified.
- Canonical ingestion/provider promotion/prediction use: not authorized.

## Next action

Configure the free GOAL API key as the repository Actions secret GOAL_API_KEY, then run a manual bounded qualification. Keep all output in quarantine until the 20-competition matrix, fixture identities, lifecycle states, timestamps, provenance and cross-provider comparison gates pass.
