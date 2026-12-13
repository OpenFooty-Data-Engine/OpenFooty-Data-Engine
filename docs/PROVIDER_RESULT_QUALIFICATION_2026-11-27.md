# Provider result qualification — 27 November 2026

## Run identity

- Natural scheduled workflow run: [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065)
- Result: success; scheduled run, not manual dispatch
- Commit: `772e24ad358bafbebe45d0c7e57017e74ca07162`
- Started: `2026-11-27T04:20:26Z`; completed: `2026-11-27T04:25:49Z`
- Artifact ID: `15172465291`
- Artifact SHA-256: `7682feaebd0404eff008c8803f7dd73643a18dfb2b6fa292bbb74729fd914bb9`

The artifact contains the qualification report, reconciliation, activity matrix, recent-result diagnostics, raw response files and provenance manifest.

## Provider capture

| Provider | Requests | Raw records | Recent observations | Upcoming observations | Future target observations | Target competitions |
|---|---:|---:|---:|---:|---:|---:|
| DataSportsAPI | 45/45 | 8,274 | 2,109 | 6,165 | 64 | 11 |
| Highlightly | 40/45 | 3,650 | 1,416 | 2,234 | 150 | 13 |
| football-data.org | 3/3 | 189 | 99 | 90 | 90 | 9 |

The total 12,113 is provider observations, not unique fixtures. All 12,113 passed the run's identity/time validation checks and had no duplicate provider event IDs. This is not an independent accuracy or rights approval.

### Request windows and pagination

- DataSportsAPI used its full 45-request local cap: 30 upcoming and 15 recent. All responses were HTTP 200. It stopped at the local cap; 28 November remains pagination-incomplete.
- Highlightly used 25 upcoming and 15 recent requests (40 total). All responses were HTTP 200; observed plan tier was BASIC. 22 November remains pagination-incomplete.
- football-data.org used one catalogue, one upcoming and one recent request; no pagination truncation was reported.
- No retries were made around authentication, permission or rate-limit failures. No extra live provider calls were made for this audit.

### Recent lifecycle evidence

The run reported 1,976 DataSportsAPI recent score-pair observations and 1,399 Highlightly recent score-pair observations. A score pair alone is not evidence of a final result.

- DataSportsAPI: `finished` 1,980; `notstarted` 63; `postponed` 53; `canceled` 12; `interrupted` 1. Four finished rows lacked a complete score pair.
- Highlightly: `Finished` 1,387; `Finished after penalties` 8; `Finished after extra time` 3; `Abandoned` 1; `Postponed` 14; `Not started` 3. The abandoned event is excluded from completed-result validation; penalty and extra-time states remain distinct.
- football-data.org: 99 recent `FINISHED` records with score pairs.

These are provider-reported lifecycle states, not a substitute for official-source validation.

## Upcoming reconciliation

The strict upcoming reconciliation selected 304 target observations: DataSportsAPI 64, Highlightly 150 and football-data.org 90.

- 277 exact identity groups
- 25 exact cross-provider groups
- 252 source-only groups
- 0 exact kickoff-conflict groups
- 0 ambiguous-duplicate groups
- 81 new manual-review candidate pairs

Matching required exact target competition, season, ordered home/away names and exact UTC instant. No fuzzy matching, alias inference, kickoff tolerance or source ranking was used. The 81 are new run candidates; they do not undo the 68 earlier candidates closed against official fixture contexts in PR #782. No automatic links were created.

The 20-competition activity matrix recorded 14 `OBSERVED_IN_WINDOW`, four `NO_TARGET_OBSERVATIONS_IN_WINDOW`, one `COMPLETED_NO_UPCOMING_FIXTURES` and one `WAITING_FOR_FINALS_DRAW_AND_MATCH_SCHEDULE`.

## Official completed-result sample

The run's recent records were compared with official competition/league results. The detailed machine-readable audit is retained in artifact `15172465291` as `official_result_audit_datasports_highlightly_2026-11-27.json`.

- 24 completed fixtures across nine competitions
- 24 DataSportsAPI observations and 24 Highlightly observations
- 48/48 provider score pairs agreed with the official final scores
- 0 score conflicts
- Exact UTC kickoff and ordered event context checked
- Explicit final lifecycle states required
- Each selected observation has provider-native event ID, raw response manifest entry/hash and raw-record SHA-256

Competition sample: 2. Bundesliga (2), Bundesliga (1), Championship (2), La Liga (2), Premier League (4), Scottish Premiership (2), Segunda División (2), Serie A (3), Serie B (6).

Official sources used:
- [DFL / Bundesliga 2. Bundesliga Matchday 12](https://www.bundesliga.com/en/2bundesliga/news/second-division-matchday-12-highlights-cottbus-hertha-wolfsburg-kiel-40013)
- [DFL / Bundesliga Matchday 10](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/10)
- [EFL Championship results and stats](https://www.efl.com/news/2026/november/21/sky-bet-championshi-results-table-and-stats/)
- [LALIGA Matchday 13](https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-13)
- [Premier League Matchweek 11 results](https://www.premierleague.com/en/matchweek/2026_11/blog/saturday?tab=reporting)
- [SPFL official results/highlights](https://spfl.co.uk/videos?pl=PLGfJRL-9Z9gY&v=WyFr2ZYSRBg)
- [LALIGA HYPERMOTION Matchday 15](https://www.laliga.com/laliga-hypermotion/resultados/2026-27/jornada-15)
- [Lega Serie A results](https://www.legaseriea.it/serie-a)
- [Lega Serie A: Como–Cagliari](https://www.legaseriea.it/serie-a/news/como-cagliari-2026-2027-2-0-cronaca-risultato-gol)
- [Lega Serie A: Lazio–Lecce](https://www.legaseriea.it/serie-a/news/lazio-lecce-2026-2027-3-0-cronaca-risultato-gol)
- [Lega Serie A: Parma–Roma](https://www.legaseriea.it/serie-a/news/parma-roma-2026-2027-1-5-cronaca-risultato-gol)
- [Lega B Serie BKT Matchday 12](https://www.legab.it/seriebkt/calendario/2026-2027/stagione-regolare/12)

**This does not yet meet the prior 30-result sample target for DataSportsAPI and Highlightly.** The next result-validation step is to add at least six more official event contexts for each provider, then extend across more competitions. Per-record upstream lineage remains undisclosed, so agreement between two APIs is not treated as independent upstream corroboration.

## Updated priority order

1. **Complete the provider-specific result sample:** expand from 24 to at least 30 unique official results with DataSportsAPI and Highlightly observations. Preserve lifecycle evidence, exact event context, raw response hashes and row hashes.
2. **Review the 81 new upcoming manual-review candidates:** confirm only with official fixture evidence, exact competition/season, ordered teams and exact UTC kickoff. Keep unresolved cases unlinked. This is separate from the 68 prior pairs closed in PR #782.
3. **Keep lineage and rights decisions explicit:** no provider-independence claim without per-record upstream evidence; no promotion or expanded use based only on technical capture or score agreement. Apply the revised Data Access & Rights Guideline separately to discovery, technical evaluation, collection/retention, redistribution, training and prediction.
4. **Refresh the 20-competition activity matrix** on each natural run and distinguish inactivity, not-yet-published fixtures, mapping gaps and missing observations.
5. **Complete standings and team-performance coverage** with competition/date-level freshness, provenance and explicit missingness.
6. **Expand match-statistics coverage** by field, competition, provider and fixture; retain nulls and conflicts.
7. **Establish timestamped player availability history** before estimating injury/suspension/lineup impact.
8. **Harden production automation and diagnostics:** verify natural runs, runner identity, artifact publication, pagination gaps, request allocations and timestamped reports.
9. **Keep prediction integration gated:** user searches/selects a stored future fixture; every required feature must pass identity, chronology, completeness, provenance and calibration gates. Preserve agreed weights and latest-five 60% / preceding-five 40%; no imputation or weight renormalization.

## Decision and safeguards

- Provider observations remain quarantined; reconciliation is not canonical ingestion.
- No source was promoted, no provider was declared independent, and no feature, score, training or prediction was activated.
- No model weights changed.
- This sample validates only the exact event contexts and scores tested.
- Public visibility is not blanket permission. The revised Data Access & Rights Guideline governs each activity separately. Access controls and rate limits remain respected.


---

## Superseding result-validation update — 27 November 2026, 11:46 UTC

The earlier 24-fixture paragraph above describes the first pass and is superseded by the expanded audit merged later on 27 November.

- [PR #822](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/822) validates the same 30 official fixtures against DataSportsAPI and Highlightly across five competitions: Premier League, Bundesliga, Serie B, La Liga and Scottish Premiership.
- DataSportsAPI: **30/30 exact official score pairs**, zero score conflicts.
- Highlightly: **30/30 exact official score pairs**, zero score conflicts.
- Both provider observations have explicit final lifecycle states in the selected rows. Official UTC kickoff was not verified for every official league source; this is a score-validation sample, not complete fixture-schedule certification.
- [PR #823](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/823) records the result in the source capability matrix and adds a regression test that score-sample success does not promote a source or enable canonical ingestion.
- The earlier 30/30 football-data.org sample is separate. The earlier nine-competition DataSportsAPI/Highlightly sample is also retained separately; do not add denominators without checking fixture overlap.

### Current 27 November run and remaining limitations

Natural run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact 15172465291, completed with:
- DataSportsAPI: 45 requests, 8,274 records, 64 upcoming target observations; local request cap reached and 28 November pagination incomplete.
- Highlightly: 40 requests, 3,650 records, 150 upcoming target observations; HTTP 429 stop without retry and 22 November pagination incomplete.
- football-data.org: three requests, 189 records, 90 upcoming target observations; no pagination truncation reported.
- 304 upcoming target observations are not deduplicated unique fixtures. Strict reconciliation found 277 groups, 25 cross-provider groups, 252 source-only groups and zero exact kickoff-conflict groups.

Recent target rows were filtered by explicit lifecycle before candidate reconciliation: DataSportsAPI 75 (66 finished with scores, nine postponed), Highlightly 105 finished with scores, and football-data.org 99 FINISHED. Across providers, 270 score-bearing target observations formed 198 candidate event groups; 62 groups had multiple providers and all 62 agreed on scores. This remains candidate reconciliation, not canonical identity or upstream-independence proof.

### Next actions

1. Inspect the 28 November natural date-balanced run; verify per-date allocation, unqueried dates, pagination, raw hashes, lifecycle and artifact publication. Do not manually dispatch.
2. Expand official completed-result samples beyond the current bounded fixtures and competitions; keep missing provider observations separate from score conflicts.
3. Keep upstream lineage and independence unresolved until per-record/per-field evidence exists.
4. Keep all observations quarantined. No source promotion, canonical ingestion, training, prediction or model-weight change follows from score validation alone.
