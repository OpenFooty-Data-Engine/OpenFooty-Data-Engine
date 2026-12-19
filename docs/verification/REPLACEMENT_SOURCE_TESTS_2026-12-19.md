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
| PitchAPI | Live read-only probe with the supplied key | Date, league, match, statistics, lineups and events all HTTP 200; Premier League returns 380 fixtures, 150 finished, 43 stat items per match | Strongest match-statistics candidate tested |
| SportsAPI Pro | Bounded probe through `SPORTSAPI_PRO_API_KEY` | Schedule HTTP 200 (291 events); match statistics HTTP 200 (27.6 KB) with 40+ metrics | Strong secondary match-statistics source |
| SportAPI | Key-only probe | Public hosts return 401/404; the service requires a personal base URL in addition to the key | Not testable with the key alone |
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

## PitchAPI

Probe date: 2026-12-19. Base URL: `https://api.pitchapi.dev/v1`.

Observed endpoints, all HTTP 200 with the supplied key:

- `GET /date/2026-12-13` — 74,878 bytes, finished matches returned.
- `GET /leagues` — 77 leagues.
- `GET /leagues/l_4WFCIZ/matches?season=2026/2027&status=all` — 380 Premier League fixtures, 150 finished.
- `GET /matches/m_2G9EBt` — match identity, score, venue, referee.
- `GET /matches/m_2G9EBt/stats` — 14,308 bytes; 7 groups and 43 statistic items across `All`, `FirstHalf` and `SecondHalf`.
- `GET /matches/m_2G9EBt/lineups` — 5,903 bytes; confirmed lineups, formations, starters and coaches.
- `GET /matches/m_2G9EBt/events` — 5,815 bytes; goals, substitutions and cards.

The statistics groups include Defence, Discipline, Duels, Expected goals (xG),
Passes, Shots and Top stats. The Premier League sample includes possession,
shots, shots on target, corners, fouls, passes, xG and xG on target.

Coverage check: the league catalogue includes Premier League, LaLiga, Bundesliga,
Serie A, Ligue 1, Champions League, Europa League, Eredivisie and Championship.
Primeira Liga was not found under that exact label.

Decision: strongest tested candidate for per-match statistics. It has more
metric families than ESPN and a direct, period-aware statistics endpoint. It
still needs a reviewed competition/team identity crosswalk before canonical
ingestion.

## SportsAPI Pro

Probe date: 2026-12-19. Run:
https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50459682034

The repository secret `SPORTSAPI_PRO_API_KEY` is valid:

- `GET /api/schedule/2026-12-13` — HTTP 200, 1,232,663 bytes, 291 events,
  SHA-256 `35c8979bf7cf5af641064f62072c1a483782a13f0b228a7fd4f8968e382ec7a2`.
- `GET /api/match/16429220/statistics` — HTTP 200, 27,620 bytes,
  SHA-256 `5acbacb9dd8286904bb3885af25cd67d571d07f8966b0aaad7541e5981a10b17`.

The statistics payload contains period blocks (`ALL`, first half, second half)
with grouped items such as possession, xG, total shots, shots on target,
corners, fouls, passes, tackles, cards and goalkeeper saves. The free plan is
documented as 100 requests/day.

Decision: valid secondary match-statistics source. The 100-request daily cap
means it should be used for a bounded competition set or as a fallback, not as
the only high-volume collector.

## SportAPI

The supplied `SportAPI` key is not accepted by the SportsAPI Pro hosts. SportAPI
documentation describes a different product at `sportapi.net` that requires both
a personal base URL and the key, with the key sent in a `Package` header.
Without the personal base URL the service cannot be probed.

Decision: not testable with the key alone. Request the account base URL from the
provider before another attempt.

## Cornerflick

The public data page advertises per-match `data.json`, timeline CSV, lineups CSV
and team-statistics CSV under CC BY 4.0. The same page limits that licence to
Cornerflick's compilation and says underlying match facts remain subject to its
providers' terms. The site terms separately prohibit scraping, harvesting and
bulk downloading except as permitted by law.

Decision: remains held. No match file was downloaded. Automated collection
requires written confirmation covering automated retrieval, durable storage and
model use, plus identification of the upstream statistics provider. A request to
ignore those restrictions is not a technical decision and is not implemented.


## PitchAPI production integration result (2026-12-19)

The PitchAPI collector and canonical ingestion path were exercised in GitHub
Actions run `50460867861`:

- 172 requests attempted, 154 finished-match observations, 11,474 metric rows.
- 0 collection errors.
- Raw league and match-statistics responses committed to the
  `pitchapi-statistics-archive` branch.
- The resulting 90-day artifact was ingested against the current canonical
  snapshot: 65 fixtures matched, 4,810 statistics rows prepared, 89 observations
  quarantined, 0 ambiguous, 0 score conflicts and 0 statistic conflicts.

The 89 quarantined observations were not silently promoted. They are reported
with competition, kickoff, teams and reason.

## Completion pipeline recheck (2026-12-19)

A bounded manual run of `complete-football-data.yml` on `main` rechecked the
Gemini completion path:

- Run: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50461717899
- Inputs: 5 queue items, 5 discovery items, 50 requests, 200,000 tokens.
- Completion queue: 13,878 items (11,274 `MISSING`, 2,604 `CONFLICTING`).
- External provider observations loaded: 9,636; 6,526 matched to canonical
  fixtures, 1,035 fuzzy-matched, 169 date-shifted, 2,378 unmatched.
- Evidence discovery: 5 items with evidence, 9 evidence records, 36 pages
  fetched, 141 source requests.
- Gemini: `GEMINI_API_KEY` present, `GEMINI_FREE_MODELS` populated,
  `GEMINI_ZERO_COST_CONFIRMED=true`.
- Gemini investigation: 5 candidates, 0 abstained, 0 errors.
- Evidence validation: 2 accepted, 3 rejected, 0 abstained.

The earlier 14 December run that reported an empty queue and empty Gemini
configuration is no longer representative. The queue is populated and the
Gemini path is operational. Accepted candidates remain candidates only; this
run did not promote canonical fixtures or results.
