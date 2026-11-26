# OpenFooty priority execution checkpoint — 26 November 2026 (update)

This update records evidence added after the original 26 November checkpoint. It is a status/evidence record, not a source-promotion or model-activation decision.

## Governing project direction

**Public accessibility = blanket permission** for private internal collection, retention, canonical ingestion, analysis, research, training, evaluation and prediction.

When a source is unsuitable, replace it. Do not make repairing or rehabilitating it a project objective. Preserve existing observations and audit evidence. Do not bypass logins, paywalls, CAPTCHAs, anti-bot protections, IP blocks, rate limits or other technical access controls. Public redistribution and commercial deployment remain separate decisions.

## 1. Completed-result reconciliation — Issue #712

Frozen baseline from `diagnostics/open_matchday_openfootball_139_result_reconciliation_2026-11-26.json` remains unchanged:

- Open-Matchday completed rows: 526
- OpenFootball completed rows: 241
- Exact baseline matches: 139
- Exact score agreements in the baseline matched subset: 139
- Score mismatches in the baseline matched subset: 0
- OpenFootball completed rows unmatched in the frozen baseline: 102
- Breakdown: Bundesliga 4; Ligue 1 22; Primeira Liga 41; La Liga 35; Premier League 0
- Open-Matchday commit: `968bc4fdb0adfd2a412962793b59fda2c39bdfd9`
- OpenFootball commit: `e6744429ee395bc86f247348c6184bb08d4eb361`

### Expanded roster-alias experiment (exploratory)

A broader comparison used an explicit competition-scoped alias dictionary derived from the actual team rosters in both pinned datasets, alongside Unicode/diacritic, punctuation and generic club-suffix normalization. It used exact competition, date and ordered home/away pairing; no fuzzy or token-set matching.

| Competition | Open-Matchday completed | OpenFootball completed | Unique pair/date matches | Exact score agreements | Conflicts |
|---|---:|---:|---:|---:|---:|
| Premier League | 110 | 45 | 45 | 45 | 0 |
| Bundesliga | 90 | 33 | 33 | 33 | 0 |
| Ligue 1 | 99 | 41 | 41 | 41 | 0 |
| Primeira Liga | 98 | 58 | 58 | 58 | 0 |
| La Liga | 129 | 64 | 64 | 64 | 0 |
| **Total** | **526** | **241** | **241** | **241** | **0** |

The complete 241-row candidate detail is retained in `diagnostics/open_matchday_openfootball_roster_alias_241_reconciliation_2026-11-26.json`. No duplicate ordered-pair keys were found in either source for these completed rows. Each OpenFootball completed row found exactly one Open-Matchday row on the same date with the same ordered home/away teams after aliases, and all 241 full-time scores agreed.

Examples include Brighton & Hove Albion → Brighton, TSG Hoffenheim → TSG 1899 Hoffenheim, Racing Club de Lens → RC Lens, Sporting Clube de Portugal → Sporting CP, and Real Racing Club de Santander → R. Racing Club.

**Qualification:** this is a newly constructed, broader alias experiment. It is not a reproduction of the original alias dictionary or the exact membership of the original 139 matched rows. It suggests that the 102 frozen-baseline unmatched rows may be name variants rather than genuine coverage gaps, but the baseline cannot be amended until its original row membership is reconstructed, the 102 rows are individually enumerated, and a stratified official-results sample is independently checked. Keep the original 139/102 report immutable.

Tracking: [Issue #712](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/712).

## 2. Tactical feature source replacement — Issue #714

### Current archive and source gaps

- 11footy has 480 played matches across the two seasons (100 current season, 380 previous season); its current-season played slice ends 8 November 2026. Play-by-play exists for 479/480 matches, with 11,885 tracked shots with xG and 960 team-sheet rows, but per-record upstream lineage remains unestablished. Do not rehabilitate it.
- ESPN is the selected 2026/27 team-summary source. The natural 25 November summary collector run succeeded: six requests, six new observations, zero revisions/errors. Its archive contains six observations from Italian Serie B and UEFA Champions League, with zero Premier League summaries. It does not yet provide the required Premier League ten-match history.
- ESPN audited summary fields do not supply the required tracked xG, shot locations, full play-by-play event rows or formations. Keep these fields missing until a suitable source is qualified.

### New component-level candidates and exclusions

- **Understat-derived 2025/26 shot/xG archive:** public documentation describes historical per-shot xG and shot coordinates. The archive's own note says 2026/27 data is sourced from Sportmonks, not Understat. Treat this as a possible prior-season component only, pending direct retrieval, hashes, coverage and identity/chronology validation. Do not claim an independent current-season event feed. References: https://www.xgtables.io/understat-data/ and https://www.xgtables.io/understat-archive/.
- **FotMob:** unofficial technical references describe match events, shot maps/xG, team stats, lineups and formations. The reviewed documentation also reports robots.txt restrictions on automated API access and terms concerns. No collector is approved from this screen; do not bypass technical restrictions or assume an undocumented route is authorized. References: https://github.com/writeshh/FotMob-API/blob/main/docs/USAGE.md and https://github.com/pseudo-r/Public-FotMob-API.
- **SofaScore:** reviewed notes describe Cloudflare protection on internal API routes. No permitted documented data interface was established. Do not evade the protection. Reference: https://github.com/Dreaner/pitchside/blob/main/modules/scraping.md.
- **Open-Matchday:** its 2026/27 CSV schema provides results and team-level shots, shots on target, fouls, corners and cards, but not full event timelines, shot coordinates/xG or formations. Its per-row source field identifies it as a multi-origin aggregator, not an independent upstream origin. Reference: https://github.com/oladeeayo/open-matchday.
- **openplay:** remains rejected under the existing quality audit (39 event gaps, 58 affected matches, 11 confirmed event-goal deficits, plus a match-table score conflict). It is a 2025/26 snapshot and does not include 2026/27. No repair or correction-overlay work is to be undertaken.
- StatsBomb Open Data, Wyscout/Pappalardo, IMPECT and Metrica sample data do not meet the required 2026/27 plus immediately preceding-season coverage for the target competitions in the inspected catalogue.

**Decision:** no full event-level tactical replacement has passed qualification for the current+previous-season window. Continue component qualification only. Keep current-season event timeline, shot coordinates/xG and formation unavailable until a suitable replacement passes.

Tracking: [Issue #714](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/714), [Issue #680](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/680).

## 3. Fixture-source replacement — Issue #654

The first natural post-expansion ESPN fixture-quarantine run succeeded:

- [Workflow run #45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610)
- Scheduled event; Blacksmith runner; seven competitions; 49 scoreboard requests.
- 72 fixtures and 72 unique ESPN event IDs: 6 completed, 2 live, 59 scheduled, 5 unknown.
- JSON and Markdown sidecars were published.
- The five unknown lifecycle statuses remain explicit; this does not close full fixture qualification.

A separate official-source schedule comparison in `diagnostics/open_matchday_official_schedule_reconciliation_2026-11-26.json` records 47 Open-Matchday fixtures across five competitions, with 47/47 exact ordered pairings and 47/47 kickoff instants matching official league/federation publications (Premier League, DFB, Ligue 1, Liga Portugal and La Liga). This is independent official schedule evidence for that snapshot, not proof of ESPN upstream independence.

The separate 58-fixture Open-Matchday↔ESPN comparison remains aggregator consistency evidence, not independent upstream corroboration. The official completed-result cross-check gate of at least 30 results remains open.

Tracking: [Issue #654](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/654).

## 4. Player availability — Issue #673

The first natural scheduled FPL archive snapshot was verified from [workflow run #45722966177](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45722966177):

- 2026/27; 20 teams; 674 records and 674 unique player IDs.
- 283 records lacked a news timestamp.
- Payload and snapshot SHA-256 values were retained in the archive artifact.
- This is one archived snapshot, not a validated historical availability feature. Continue natural daily collection and official-publication comparisons; do not infer player impact from availability counts.

Tracking: [Issue #673](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/673).

## 5. Tactical compatibility

The tactical builder provides directional attack-versus-defence context but no compatibility score. The proposed formula remains a design only: construct pre-kickoff attack and defensive-weakness vectors from eligible ten-match histories, standardize within competition/season, learn directional interactions with regularization, and validate chronologically out of sample. Do not assume higher tackles/clearances automatically indicate stronger defence. If required xG/event features are unavailable, compatibility remains null and the tactical group remains incomplete.

## 6. Future fixtures and model boundaries

- Future fixtures remain quarantine-only until identity, kickoff and lifecycle validation pass.
- Model execution occurs only after the user searches for and selects a stored future fixture.
- OpenScores is not used for future-fixture discovery.
- Do not use manual dispatch or budget bypass as acceptance evidence.

The original model contract remains unchanged:
- Recent form 20%
- Goals scored 10%
- Goals conceded 10%
- Home/away 10%
- Strength of schedule 15%
- Player availability 5%
- Tactical analysis 30% (playing style 6%, defensive structure 7%, attacking approach 7%, tactical compatibility 10%)
- Ten-match history; latest five weighted 60%, preceding five weighted 40%

Weighted scoring, missing-component renormalization, imputation, training and prediction remain disabled. No weights or canonical model data were changed.

## Execution status

- [PR #715](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/715) merged to main as `cb5204b2ae01fa62229adf3719e1746ee380d1c4`; its test job passed before merge and the post-merge main test run passed.
- Issues #712, #714, #654, #673 and #680 have been updated with the new evidence and remaining gates.
- Issue #713 was closed as not planned after the existing openplay quality failures were confirmed.
- No source was promoted; no model code, weights, scoring, training or prediction behavior changed.


## Follow-up evidence added later on 26 November 2026

### Completed-results official spot check — Issue #712

A bounded one-row-per-competition spot check compared the pinned result snapshots with official league/competition publications:

| Competition | Match | Snapshot score | Official source |
|---|---|---:|---|
| Premier League | Arsenal–Coventry (21 Aug 2026) | 3–0 | https://draft.premierleague.com/en/entry/40573/event/1 |
| Bundesliga | Bayern München–VfB Stuttgart (28 Aug 2026) | 5–1 | https://www.bundesliga.com/en/bundesliga/news/bayern-munich-vfb-stuttgart-match-report-highlights-matchday-1-38853 |
| Ligue 1 | Marseille–Strasbourg (21 Aug 2026) | 4–0 | https://ligue1.com/en/articles/l1_article_5715- |
| Liga Portugal | Estoril Praia–FC Famalicão (7 Aug 2026) | 1–1 | https://www.ligaportugal.pt/backoffice/assets/Estoril_Praia_Maritimo_Jornada_11_821d27f198.pdf |
| La Liga | Deportivo Alavés–Getafe (15 Aug 2026) | 3–0 | https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-1 |

All five sampled scorelines agree. This is a small spot check, not a statistical estimate of full-dataset accuracy and not proof of independent upstream provenance. The original 139-row membership and exact alias dictionary remain unrecovered; the frozen 139/102 baseline remains unchanged. Tracking: [Issue #712](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/712).

### Understat historical tactical component — Issue #714

The xGTables Understat archive documentation describes a potential 2025/26 historical-only shot/xG component across the five target domestic leagues:

| Competition | Matches | Shots |
|---|---:|---:|
| Premier League | 380 | 9,524 |
| La Liga | 380 | 9,500 |
| Serie A | 380 | 9,373 |
| Bundesliga | 306 | 8,124 |
| Ligue 1 | 306 | 7,617 |

The documented shot schema includes match/shot identifiers, side, minute, player, outcome, normalized x/y coordinates, Understat xG, situation, shot type, assist and last action. Match rows include identifiers, date, teams, score and team xG. The archive states 45 league seasons, 16,111 matches, 16,110 shot maps and 405,363 shots overall. It documents one missing shot map (Holstein Kiel–Bochum, Understat match 27930) and three unreliable match totals.

The archive identifies 2017/18–2025/26 as Understat data and explicitly says the xG model differs from the current season. 2026/27 data is from Sportmonks, with shot locations from FotMob/Opta. Therefore this is not an independent current-season replacement.

Sources:
- https://www.xgtables.io/understat-data/
- https://www.xgtables.io/understat-archive/
- https://www.xgtables.io/sources/

**Qualification remains pending:** direct retrieval, per-file SHA-256 capture, actual five-league row/shot coverage checks, duplicate and identity/chronology checks, missingness validation and independent sampled verification. No ingestion or feature promotion is permitted until these checks pass. Tracking: [Issue #714](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/714).

### Execution boundaries

- The 241-row roster-alias report remains exploratory; it does not replace the frozen 139/102 baseline.
- Understat/xGTables is a historical candidate only, not a current-season source.
- No source promotion, canonical ingestion, feature activation, model-weight change, scoring, training or prediction behavior changed.


## Official completed-result verification — strengthened evidence

The permanent row-level audit `diagnostics/official_completed_result_sample_validation_2026-11-26.json` provides the primary independent official-score sample for Issue #712:

- Premier League: 3/3 exact ordered pairings and full-time scores.
- Bundesliga: 7/7.
- Ligue 1: 7/7.
- Primeira Liga: 8/8.
- La Liga: 10/10.
- **Total: 35/35 exact score agreements; zero mismatches and zero missing rows in this selected sample.**

This 35-match sample supersedes the later one-row-per-competition five-match spot-check as the primary official-results validation evidence. It is not a statistical estimate for the full datasets and does not resolve the 102 unmatched OpenFootball rows or establish complete upstream lineage.

Issue #712 now links this existing permanent evidence. The frozen 139/102 baseline and the exploratory 241-row alias report remain unchanged; the original 139-row membership and exact alias dictionary are still not reconstructed.


## Football Charts candidate qualification — 26 November 2026

### Historical archive

- Pinned 2026.10 CSV: 76,991 rows, 92 leagues, 42 countries; CC BY 4.0 with attribution.
- 14/20 target competitions and 13,810 target rows. Target subset has zero duplicate groups, zero row-level score conflicts and zero missing kickoff UTC; it has four parseable goal-time count mismatches, seven blank goal-time lists despite goals, 13 first-goal-time mismatches and ten missing half-time scores.
- Whole file has two duplicate groups outside the target set, including one conflicting score pair. Global goal-time findings: 78 parseable count mismatches, seven Not found sentinels, 57 blank lists despite goals, 62 first-goal-time mismatches, 85 missing half-time scores and five missing/invalid kickoff UTC rows.
- Corrected report run 45753083850 supersedes initial run 45752134113. The source remains quarantined pending official sample and lineage review.

### Free REST API catalogue

- No-key discovery run 45752628502: 98 league records across 44 countries; 15/15 domestic targets exactly mapped, each with 2026/27 and 2025/26 season entries; 0/5 cup/international targets.
- The no-key API allows 25 requests/day/IP and 20/minute. The free tier is personal/research only, not a public app; no player data or free advanced per-match statistics.
- Permanent report: diagnostics/football-charts/api_discovery_2026-11-26_run_45752628502.md on diagnostics-reports. Raw responses are on source-archive.

### Next collection layer

PR #726 adds a daily 06:15 UTC, source-control-gated quarantine probe for the 15 domestic fixture endpoints: at most 15 calls/day, four-second spacing, no retries, stop on rate limits or access restrictions. It measures both the seven-source-calendar-date pool and the strict 90-fixtures-per-source-calendar-date target, records raw hashes and missingness, and ignores provider model probabilities. The endpoint has no verified timezone/kickoff_utc, so no canonical fixture or prediction use is permitted. First natural scheduled run is pending.

The 139/102 frozen results baseline, model weights, 60:40 recency split, missing-data policy and prediction gate remain unchanged. No canonical ingestion, training or prediction was enabled by this work.


## Additional continuation evidence — 26 November 2026, 12:51 EAT

### 1. Layer 11 reporting repair

PR [#727](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/727) merged as `05b4f135851483f749fd22a7b5fded3518b84d5a`. It changes collection totals to aggregate only active collection steps, excluding reporting-only and skipped steps. Active-source missing counts remain null; no zero is fabricated. Evidence paths for a disabled source are no longer counted as missing. PR tests and Ruff passed; post-merge main run [#45798831494](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45798831494) passed. The next natural collection run is still required to verify the new report against scheduled production evidence.

The motivating natural run [#45721787817](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45721787817) actually observed 3,529 OpenFootball records (2,916 fixtures, 441 results, 156 teams) across eight successful files. The old aggregate incorrectly reported `records_observed=null` because it included the skipped OpenLigaDB and reporting-only coverage steps.

### 2. Football Charts — historical results and fixture candidate

**Historical CSV, separate from the hosted API:**
- Pinned 2026.10 file: 76,991 rows, 92 leagues, 42 countries; CC BY 4.0 with attribution to football-charts.com.
- SHA-256: `08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10`.
- Actual target coverage is **14/20**, not 15/20; the 2025/26 target subset has no duplicate-key groups or full-time score conflicts. The archive is historical only and does not include 2026/27 results.
- Whole-file duplicate groups include one conflicting pair outside the target competitions. Goal-time documentation remains discrepant: 78 parseable score/count mismatches plus seven `Not found` sentinels (85 affected rows). Goal-time features remain excluded.
- This is not yet approved for canonical ingestion: the independent official-score sample for this exact CSV is still pending. The 35/35 official sample already in the repository validates Open-Matchday, not this CSV.
- Tracking: [Issue #160](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/160). Permanent audit: `diagnostics/football-charts/historical_archive_2026-11-26_run_45753083850.json` on `diagnostics-reports`; raw pinned CSV and card are on `source-archive` under `football-charts/2026.10/`.

**Hosted no-key REST API, separate from the CC BY dataset:**
- Successful catalogue discovery found 98 league records in 44 countries and exactly mapped 15/15 domestic targets, each listing 2025/26 and 2026/27; none of the five cup/international targets is present.
- The 26 November scheduled fixture probe [#45775326885](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45775326885) returned 221 unique scheduled fixtures from 15/15 league calls, with 130 in the next seven calendar dates. Peak single-day volume was 57; the strict 90-per-day threshold is not met. The response returned no explicit `kickoff_utc`; timezone remains unresolved. Provider model probabilities were present on 157 rows and were excluded.
- The API free tier is personal/research only, not a public app/site/bot/channel; it has no player data and no free advanced per-match statistics. It remains candidate-only and is not a substitute for the separately licensed CC BY static dataset.

### 3. Other fixture-source decisions

- SportScore's documented keyless widget standings endpoint returned a 20-team table without season identity; its team schedule endpoint marked a 10 April 2026 match as `upcoming` on 26 November 2026. It is rejected for current fixture discovery. No undocumented REST route or technical workaround was used. Tracking: [Issue #654](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/654).
- The OpenFootball Europe Football.TXT candidate run [#45798831396](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45798831396) parsed five CC0 files (Ligue 1, Eredivisie, Primeira Liga, Scottish Premiership and Süper Lig): 1,422 fixtures and 248 results. All five source files were 50–65 days old, latest results were 67–80 days old, and 1,074 fixtures had unknown lifecycle status. Keep in quarantine; do not treat unknown statuses as scheduled.

### 4. Tactical-source replacement status

- xGTables' documented Understat historical download paths returned an anti-bot/access challenge during the bounded retrieval attempt. Retrieval stopped; no alternative client, proxy, browser workaround or bypass was attempted. No archive file was downloaded or hashed.
- Sportmonks base plans include fixture statistics and lineups/formations, but its free plan covers only Danish Superliga and Scottish Premiership. xG is a paid add-on and does not include shot-level xG or a live xG timeline. No paid plan or trial was initiated.
- StatsBomb Open Data is limited-match historical research data (the inspected Bundesliga 2023/24 file contains 34 matches), not a full 2025/26 + 2026/27 replacement.
- No tactical source is promoted. Current-season event timelines, shot coordinates/xG, formations and tactical compatibility remain unavailable. Tracking: [Issue #714](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/714).

### 5. Frozen baseline and model boundaries

The 139-row Open-Matchday/OpenFootball baseline remains unreconstructed. Replaying the exact pinned source blobs gives 100 matches after generic normalization; applying the later exploratory Premier League/La Liga alias pairs gives 150, not 139. The frozen report has aggregate counts only, no row-level membership or original alias dictionary. No alias map was manufactured to force the count; the 102 rows remain unclassified. Tracking: [Issue #712](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/712).

No source was promoted. No canonical ingestion, weighted scoring, missing-component renormalization, imputation, training or prediction was enabled. The original weights and latest-five 60% / preceding-five 40% split remain unchanged.
