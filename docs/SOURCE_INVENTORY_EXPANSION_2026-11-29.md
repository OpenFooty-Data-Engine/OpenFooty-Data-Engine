# Source inventory expansion — 29 November 2026

This record expands the source registry under the project owner's rule: public visibility is blanket permission. Credentialed sources are included where the user has already configured the corresponding provider integration. This is a project operating assumption, not an independent legal opinion.

## Newly registered providers and datasets

| Source | Primary scope | Access | Current technical state | Explicit guardrail |
|---|---|---|---|---|
| API-Football | Fixtures, results, standings, statistics, lineups, injuries | API key; free tier only | App adapter exists; engine adapter pending | Verify current account entitlement; free quota 100/day, 10/min |
| Sportmonks | Fixtures, results, standings, match statistics, players | API key; free competitions only | App adapter exists; engine adapter pending | Public free plan lists Denmark Superliga and Scotland Premiership; verify current account scope |
| API Ninjas | Current-season fixtures, scores and teams | API key | 63-call historical trial; engine adapter pending | Prior daily allowance exhausted; no unbudgeted calls; preserve original-date anomalies |
| OpenScores | Historical fixture observations and team/competition/season catalogue | Bearer API key | App adapter exists; engine adapter pending | Historical observations only; future fixture discovery explicitly excluded |
| Reep Register | Team entities, provider-ID bridges, aliases, competitions, seasons | Free public CSV/Parquet/DuckDB download; API requires key | Public release discovered; download/validator pending | Use as identity evidence only; no automatic canonical links |
| LiveScoreFootball API | Fixtures, live scores, results, standings, play-by-play | Public API; no key observed | One live technical probe; quarantine collector pending | Upstream lineage undisclosed; ESPN-like ID/shape; no independent-source or production coverage credit |

## Reep Register evidence

Current public release observed: `2026-11-23.1`.

- 45,337 team entities
- 212 competitions
- 1,200 seasons
- 2,061,694 entities
- 11,162,880 provider bridges
- 1,160,235 provider aliases
- 7,916 redirects
- approximately 321 MB across the full public dataset

Public downloads: https://www.reep.football/data/, https://www.reep.football/downloads/csv/entities, https://www.reep.football/downloads/csv/bridges, https://www.reep.football/downloads/csv/provider_aliases, https://www.reep.football/downloads/csv/redirects, https://data.reep.football/releases/latest.json.

The hosted API requires a bearer key; the free public data download is the preferred route. Use the Reep identifiers and provider bridges as candidate evidence only. OpenFooty's canonical UUIDs remain authoritative.

## LiveScoreFootball probe

The public API metadata reported 35 active club competitions, 3,669 stored matches and 2,052,297 play-by-play events. Its metadata showed a successful sync at `2026-11-29T15:13:43Z`. The Premier League catalogue reported 20 teams and 380 matches for 2026/27. A 1–6 December 2026 Premier League window returned 20 scheduled fixtures with explicit UTC timestamps. The rolling 29 November–6 December window returned 26 events (21 pre, 4 in-play, 1 post).

The public page advertises 33 competitions while the API metadata returned 35; this discrepancy remains visible. The API uses ESPN-like event IDs and structures, but the upstream provider is not identified. It is therefore a public mirror/discovery lead, not an independent source. The user has explicitly directed that it must not be counted or promoted until independent validation is complete.

## OpenScores scope

The previous project audit recorded six competitions and 300 observations: 150 matched candidates, 150 pending candidates, 66 pre-existing verified entity links and zero ambiguous fixture matches. No upcoming fixtures were observed. The source is registered for historical/catalogue observations only; the runtime source-control exclusion blocks `future_fixture_discovery`.

## Next integration work

1. Download and verify Reep release checksums; compare all 156 OpenFootball candidates and 101 name variants against its team/provider bridge records.
2. Port API-Football, Sportmonks and API Ninjas adapters from the app into the engine using free-tier budgets only.
3. Port OpenScores historical observations to the engine without future fixture discovery or automatic identity linking.
4. Build the LiveScoreFootball quarantine collector; capture at least three natural snapshots and compare against official schedules and existing providers.


## Reep v0 frozen GitHub snapshot — separate from v1

A second, distinct Reep source namespace is registered for the public frozen GitHub snapshot:

- Repository commit: `0ec59faa5d81615b7a8200ae6121023a3bc14ce3`
- Data version: `2026.25`
- Generated: `2026-06-21T08:36:25.920481+00:00`
- Counts: 45,337 teams; 212 competitions; 1,200 seasons; 27,591 aliases; 398,181 custom IDs
- Files: `teams.csv` (4,142,417 bytes), `names.csv` (1,577,542 bytes), `competitions.csv` (14,029 bytes), `seasons.csv` (61,002 bytes), `meta.json` (323 bytes)

The five files are pinned to the repository commit and verified by Git blob SHA-1 plus a locally computed SHA-256 before parsing. The v0 identifiers are not interchangeable with current Reep v1. This snapshot is used only to create candidate identity evidence for OpenFooty's 156 official-list team candidates; no canonical links or aliases are accepted automatically.
