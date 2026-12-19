# Replacement statistics source tests — 19 December 2026

Scope: bounded, read-only qualification of the sources proposed to replace
DataSportsAPI for match statistics. No observation in this record is promoted to
canonical data, training or prediction.

## Result summary

| Source | Test performed | Result | Statistics role |
|---|---|---|---|
| ESPN | Production ingestion implemented in PR #1371 | 23-key team summary map; exact fixture, alias and score gates | Primary `match_statistics` source |
| GOAL API | Four-request history/statistics probe, run 50458553149 | 4/4 HTTP 200; results history and aggregate team statistics only | Team-form evidence, not per-match statistics |
| LiveScoreFootball | Public event probe, event 401879205 | Event payload reports `provider: espn`; same ESPN event ID and boxscore keys | ESPN mirror; not independent corroboration |
| Cornerflick | Public data-page and terms review | Per-match stats advertised, but automated bulk retrieval prohibited and upstream rights unresolved | Held; no data downloaded |
| StatsBomb Open Data | Catalogue qualification, run 50458671580 | 80 catalogue rows; zero 2026/27 competition rows | Historical research only |
| SportsAPI Pro | Not contacted | Explicit no-contact instruction remains in source and provider policy | Strongest untested match-statistics candidate |
| PitchAPI | Not contacted | Registered only as a screen candidate; no adapter | Fixtures/results/lineups, not statistics |
| DataSportsAPI | Retired | HTTP 402 entitlement failure | No new collection |

## GOAL API

Run: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50458553149

Four requests, all HTTP 200:

- `GET /teams/cmr7hvaw43yv8rx0660amc6is/results` — 50 rows
- `GET /teams/cmr7hvaw63yvarx06ut7n85z0/results` — 50 rows
- `GET /teams/cmr7hvaw43yv8rx0660amc6is/statistics` — aggregate team block
- `GET /teams/cmr7hvaw63yvarx06ut7n85z0/statistics` — aggregate team block

The statistics response contains `overall`, `home`, `away`, `form`,
`recentFixtures`, `season` and `totalMatches`. It does not contain a
fixture-level `match_statistics` payload. The recent-fixture badge URLs point at
`apiv3.apifootball.com`, so GOAL API lineage may overlap API-Football; it cannot
be counted as independent without further evidence.

Decision: useful for team-form and result-history features; not a DataSportsAPI
match-statistics replacement.

## LiveScoreFootball

Public event `401879205` (Tottenham Hotspur vs Hull City) returned a full event
payload. Its metadata block reports:

```json
{"dataSource": "database", "provider": "espn"}
```

The event ID is the same ESPN event ID used by the engine's ESPN tests. The
boxscore exposes nine team metrics (`appearances`, `foulsCommitted`, `wonCorners`,
`goalAssists`, `possessionPct`, `shotAssists`, `shotsOnTarget`, `totalGoals`,
`totalShots`), a subset of the ESPN summary fields already collected.

Decision: an ESPN mirror, not an independent source. It may be useful as a
transport fallback, but it must not be counted as a second corroborating source
and does not add statistics beyond ESPN.

## Cornerflick

The public data page advertises per-match `data.json`, timeline CSV, lineups CSV
and team-statistics CSV under CC BY 4.0. The same page limits that licence to
Cornerflick's compilation and says underlying match facts remain subject to its
providers' terms. The site terms separately prohibit scraping, harvesting and
bulk downloading except as permitted by law.

Decision: remains held. No match file was downloaded. Automated collection
requires written confirmation covering automated retrieval, durable storage and
model use, plus identification of the upstream statistics provider.

## StatsBomb Open Data

Run: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50458671580

The competition catalogue returned HTTP 200 with 80 rows and SHA-256
`e6cd42f5d8956d6aa30fb917ce8d4c3b3df1879a93f02f8feba820930a6971fa`. It contains
no 2026/27 competition-season row; the only 2025/26-or-later entry is UEFA
Women's Euro 2025.

Decision: historical event research only. It cannot fill current-season
`match_statistics` or prediction features.

## SportsAPI Pro

The provider documentation describes `GET /match/{matchId}/statistics` with 40+
team metrics per period (`ALL`, `1ST`, `2ND`), plus lineups, shotmaps, xG and
player statistics. The free plan is documented as 100 requests/day with the same
competitions and endpoints as paid plans.

No request was sent. `config/source_controls.json` and
`config/provider_policy.json` still record an explicit owner instruction not to
contact SportsAPI Pro, and `SPORTSAPI_PRO_API_KEY` is present in repository
secrets. Lifting that instruction requires a new explicit owner decision; this
record does not treat the existence of a key as permission.

Decision: strongest untested candidate for per-match statistics. A bounded
qualification should cover one current-season match: match details, statistics,
lineups and incidents, with raw hashes and quota headers retained.

## PitchAPI

`config/provider_candidates.json` lists PitchAPI as `SCREEN_REQUIRED` for
fixtures, results and lineups. No adapter, probe or statistics mapping exists.

Decision: not tested; not a statistics candidate until a screen establishes a
match-statistics endpoint and free-tier scope.
