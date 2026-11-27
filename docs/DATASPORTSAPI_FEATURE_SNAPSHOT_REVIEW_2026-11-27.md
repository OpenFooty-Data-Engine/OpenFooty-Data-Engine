# DataSportsAPI feature snapshots — source and request-budget review

## First-party endpoint evidence

The reviewed DataSportsAPI v2 documentation describes these football endpoints as available on all plans:

- Seasons: GET /v2/leagues/{id}/seasons — https://datasportsapi.com/docs/leagues/seasons/
- Standings: GET /v2/leagues/{id}/standings?season={seasonId}&group=all — https://datasportsapi.com/docs/leagues/standings/
- Team squad: GET /v2/teams/{id}/squad — https://datasportsapi.com/docs/teams/squad/
- Team statistics: GET /v2/teams/{id}/statistics — https://datasportsapi.com/docs/teams/statistics/
- Fixture statistics: GET /v2/fixtures/{id}/statistics — https://datasportsapi.com/docs/fixtures/statistics/
- Fixture lineups: GET /v2/fixtures/{id}/lineups — https://datasportsapi.com/docs/fixtures/lineups/
- Limits: https://datasportsapi.com/docs/limits/

The squad endpoint documents a current injury object with status, description, since, expected return and provider updatedAt. A null injury means no injury is listed, not proof of fitness. Suspension entries are preserved as provider observations; an empty list is not proof of no suspension.

The standings endpoint supports group=all, reports whether the table is overall, and identifies whether the table is upstream or computed. It is updated daily. The collector preserves this metadata rather than assuming all returned rows are a complete official league table.

## Bounded daily plan

- 13 mapped league-season lookups.
- Up to 13 current-season standings snapshots.
- One sampled team squad for each of 14 competitions in the verified DataSportsAPI team-alias register (including a competition without a current standings mapping).
- Maximum feature-snapshot requests: 40.
- Existing fixture qualification local cap: 45.
- Combined conservative local budget: 85 requests/day, below the older 100/day internal quota reference and the current first-party documentation's 1,000/day Free-plan statement.
- 6.1-second spacing (below 10 requests/minute), no retries on 401/403/429, and raw response hashes/headers captured.

This is a bounded pilot, not complete team coverage. The existing 45-request fixture collector cap is unchanged. The feature collector does not create accounts, add credentials, make paid calls, or alter source promotion/model gates.

## Data handling

- Raw response bytes, request URLs, retrieval timestamps, HTTP status, rate-limit headers and SHA-256 are retained in the GitHub Actions artifact.
- Standings and squads remain provider-native observations; no automatic identity linking or canonical ingestion.
- No injury/availability impact score is produced. Repeated snapshots and official evidence are required before a team-impact feature can be considered.
- Public accessibility remains blanket permission for private internal use. Source switches gate new network retrieval only; record-level quality controls determine feature readiness.
