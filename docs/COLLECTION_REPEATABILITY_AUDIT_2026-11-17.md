# Collection repeatability audit — 2026-11-17

## Purpose

Record reproducible evidence for the first combined OpenFootball + OpenLigaDB collection and the second default-branch run. This audit separates workflow repeatability from source validation: successful collection does not make stale or unverified records prediction-ready.

## Run 1 — manual baseline

- Workflow: `Collect Football Data`
- Run: [#44060793385](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44060793385)
- Event/branch: `workflow_dispatch` on `main`
- Commit: `f3274b2a49d591dd4abc2e7e3f3263111d56e816`
- Conclusion: success
- Artifact: [openfooty-csv-44060793385](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44060793385/artifacts/14316714630), ID `14316714630`
- Artifact SHA-256: `7ff6d456a13eb116bcdd68816eb79f7593f420851b4c9b1a85b7154953df6703`
- OpenLigaDB cache: initial miss, followed by successful save of `openligadb-state-44060793385`.

The artifact contained 10 files: eight CSV datasets and two JSON reports. OpenFootball produced 8 competitions, 8 seasons, 156 teams, 2,916 fixtures and 441 completed results. OpenLigaDB produced 1,066 provider-native observations across Premier League, La Liga and Bundesliga.

## Run 2 — repeatability check

- Workflow: `Collect Football Data`
- Run: [#44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971)
- Event/branch: controlled `push` trigger on `main`
- Commit: `f377ec1e7bb66967d1088a3db73d04c447dc3778`
- Conclusion: success
- Artifact: [openfooty-csv-44079406971](https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine/actions/runs/44079406971/artifacts/14327160033), ID `14327160033`
- Artifact SHA-256: `594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78`

### Cache and idempotence evidence

The job log confirms:

- Cache lookup restored key `openligadb-state-44060793385`.
- Cache extraction completed successfully.
- Premier League (`pl`), La Liga (`la1`) and Bundesliga (`bl1`) were each skipped with `unchanged_since_last_poll`.
- Serie A (`it1`), Ligue 1 (`fr1`), Eredivisie (`nl1`) and Primeira Liga (`pt1`) remained explicitly `not_in_season_catalogue`.
- OpenLigaDB report: `records_retained=1066`, `records_seen=0`, `records_written_or_updated=0`, `prediction_ready=false`, `result_verification_status=unverified`.
- The job saved the next cache key, `openligadb-state-44079406971`.

The first- and second-run `provider_match_observations.csv` files are byte-for-byte identical:

- SHA-256: `5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6`
- Data rows: 1,066 (1,067 lines including header)
- Unique compound keys (`source_id, league_shortcut, league_season, match_id`): 1,066
- Duplicate compound keys: 0

All eight CSV datasets in the second artifact were checked for duplicate primary keys; no duplicates were found. The audit summary reports 8 competitions, 8 seasons, 156 teams, 2,916 fixtures, 441 results, 156 standings rows, 156 team-performance rows, 0 structural errors and 16 freshness/missing-result warnings.

## Data-quality limitations retained

- OpenFootball's latest completed result in each of its eight configured competitions was 2026-09-20 (58 days old in the inspected 2026-11-17 snapshot).
- 447 past-dated fixtures had no result row.
- OpenLigaDB remains a probe-only source. All 1,066 observations remain unverified and quarantined; no canonical fixture/result, derived standings, training or prediction promotion is authorized.
- The full La Liga roster audit found four foreign clubs, four missing official clubs and 140/380 fixtures involving at least one foreign club.
- A successful repeatable workflow does not establish source accuracy, freshness, completeness or prediction readiness.

## Acceptance result

**M1 first-run and repeatability acceptance: PASSED.** The manual baseline, second default-branch run, cache restore, unchanged-marker skip, byte-identical observation preservation, zero duplicate keys and artifact upload are verified.

**Layer 10 scheduled-trigger acceptance: pending.** The normal daily 06:15 UTC schedule and manual `workflow_dispatch` remain configured. A one-time scheduled probe is being used to verify that the scheduled event itself starts the same collection workflow on the default branch; that temporary cron entry will be removed after the run is inspected.

The OpenFootball source remains `parser_tested`, not `validated` or `active`. Keep freshness warnings visible and do not use stale or unverified data as current prediction inputs.
