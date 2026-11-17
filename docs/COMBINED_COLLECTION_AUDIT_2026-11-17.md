# Combined collection audit — 2026-11-17

## Execution evidence

- Workflow: `.github/workflows/collect-football-data.yml`
- GitHub Actions run: [44060793385](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44060793385)
- Event: `workflow_dispatch`
- Branch: `main`
- Commit: `f3274b2a49d591dd4abc2e7e3f3263111d56e816`
- Run result: `success`
- Artifact: `openfooty-csv-44060793385`
- Artifact ID: `14316714630`
- Artifact size: 405,810 bytes
- Artifact retention: until 2027-02-15
- Both collection commands, the audit, and artifact upload completed successfully.
- First-run cache behavior: no prior cache was found (expected for the initial run); the post-job cache action saved `openligadb-state-44060793385` successfully at 10:01:00 UTC.

The downloaded artifact contains eight CSV datasets and two JSON reports:
- `competitions.csv`
- `seasons.csv`
- `teams.csv`
- `fixtures.csv`
- `results.csv`
- `standings.csv`
- `team_performance.csv`
- `provider_match_observations.csv`
- `collection_audit.json`
- `openligadb_collection_report.json`

## OpenFootball collection findings

The v3 audit reported:
- 8 competitions and 8 seasons
- 156 teams
- 2,916 fixtures
- 441 completed results
- 156 provisional standings rows and 156 team-performance rows
- 0 structural errors and 16 warnings

All eight competitions' latest completed result was 2026-09-20, 58 days before retrieval. There were 447 past-dated fixtures without result rows. Across the collection, 441/2,916 fixtures had result rows (15.12%). Of the 888 past-dated fixtures, 441 had results (49.66%).

The old `coverage_percent=100` field did **not** mean that 100% of fixtures had results. It measured normalized fixture rows divided by the expected source-row count. The audit now reports separate fields for `fixture_catalogue_coverage_percent`, `result_coverage_percent`, `past_result_coverage_percent`, and past/future fixture counts. The legacy field remains as an explicitly documented compatibility alias for fixture-catalogue coverage only.

| Competition | Fixtures | Results | Result coverage | Past fixtures with results | Past fixtures missing results |
|---|---:|---:|---:|---:|---:|
| Premier League | 380 | 45 | 11.84% | 45/100 (45.00%) | 55 |
| Bundesliga | 306 | 33 | 10.78% | 33/81 (40.74%) | 48 |
| La Liga | 380 | 64 | 16.84% | 64/120 (53.33%) | 56 |
| Serie A | 380 | 50 | 13.16% | 50/110 (45.45%) | 60 |
| Ligue 1 | 306 | 41 | 13.40% | 41/90 (45.56%) | 49 |
| Championship | 552 | 88 | 15.94% | 88/180 (48.89%) | 92 |
| Eredivisie | 306 | 62 | 20.26% | 62/108 (57.41%) | 46 |
| Primeira Liga | 306 | 58 | 18.95% | 58/99 (58.59%) | 41 |

OpenFootball remains `parser_tested`, not `validated` or `active`. Its successful retrieval and structurally clean output do not make its results current or complete enough for prediction use.

## OpenLigaDB collection findings

The same workflow successfully collected 1,066 provider-native observations:
- Premier League (`pl`): 380 rows; 100 finished flags and 100 result objects.
- La Liga (`la1`): 380 rows; 109 finished flags and 109 result objects.
- Bundesliga (`bl1`): 306 rows; 81 finished flags and 81 result objects.
- Serie A, Ligue 1, Eredivisie and Primeira Liga were absent from the 2026 catalogue probe.

The 1,066 observations had unique compound keys, no missing match IDs, kickoff values or team identifiers/names, and no malformed result JSON. All 290 result-bearing rows retained both `HalfTime` and `After90Minutes` result kinds. Every observation remains `result_verification_status=unverified`; the report explicitly says `prediction_ready=false`. These checks establish parser/structure integrity only, not fixture or score correctness.

## Critical La Liga competition-identity failure

The OpenLigaDB `la1` payload contains 20 distinct clubs, but its roster does not match the official 2026/27 LALIGA EA SPORTS roster.

The provider's four non-La-Liga clubs are:
- AFC Ajax
- AZ Alkmaar
- Excelsior Rotterdam
- SC Cambuur

The four official La Liga clubs missing from the provider roster are:
- Athletic Club
- Atlético de Madrid
- CA Osasuna
- FC Barcelona

The other 16 clubs match the official roster after common name/alias normalization. Each foreign club appears in 38 provider fixtures. In total, 140 of the 380 `la1` fixture rows involve at least one of those foreign clubs (12 fixtures are foreign-club vs foreign-club pairings).

Official roster reference: https://www.laliga.com/en-US/laliga-easports/clubs  
Official 2026/27 calendar reference: https://www.laliga.com/calendar-2026-2027/laliga-easports

This is a competition/team-identity failure, not a harmless naming variation. It supersedes the earlier small first-ten sample comparison as the relevant qualification finding. Do not create team links, canonical fixtures, standings, scores, training examples or predictions from these observations.

## Premier League and Bundesliga roster checks

The same provider-native team rosters were checked against the official 2026/27 competition club lists, using common provider-name aliases:

- Premier League: 20/20 provider clubs correspond to the official Premier League roster. Official list: https://www.premierleague.com/en/news/4365156
- Bundesliga: 18/18 provider clubs correspond to the official Bundesliga roster. Official list: https://www.bundesliga.com/en/bundesliga/clubs

These are team-roster checks only. They do not validate individual fixtures, kickoff times, result scores, or the accuracy of the provider's finished flags. The La Liga roster failure remains decisive: that competition has only 16/20 roster identities aligned and 140/380 fixtures involving foreign clubs.

## Acceptance decision

- **M1 first-run execution and artifact delivery: VERIFIED.** The manual combined workflow ran successfully and the artifact was downloaded and inspected.
- **M1 first-run cache save: VERIFIED; repeat restore: OPEN.** The first run had the expected cache miss and successfully saved cache key `openligadb-state-44060793385`. A second run is still required to prove that this cache is restored, unchanged markers skip full-season retrieval, and all prior observations are retained.
- **OpenFootball current-data qualification: NOT PASSED.** The 58-day stale result snapshot and 447 missing past results remain blockers.
- **OpenLigaDB qualification: NOT PASSED.** Its La Liga competition roster is materially contaminated; all observations remain quarantined.
- **Prediction readiness: NO.** Neither source is approved as an active prediction feed.

## Next actions

1. Run the next collection and verify cache restore, unchanged-marker behavior, persistence of all 1,066 observations, and artifact upload.
2. Investigate the OpenLigaDB `la1` season/league identity and its four foreign team records without creating canonical mappings.
3. Reconcile team rosters and fixtures against independent, permitted official/authoritative sources.
4. Reconcile `After90Minutes` scores independently and measure corrections over repeated runs.
5. Keep OpenFootball stale results and all OpenLigaDB observations out of current predictions.
