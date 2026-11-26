# OpenFooty priority execution checkpoint — 26 November 2026

This checkpoint records the work performed after the 26 November model-readiness review. It is an evidence/status record, not a model activation or source-promotion decision.

## Governing project direction

**Public accessibility = blanket permission** for private internal collection, retention, canonical ingestion, analysis, research, training, evaluation and prediction.

When a source is unsuitable, replace it. Do not make repairing, rehabilitating, or building correction overlays for that source a project objective. Preserve existing observations and audit evidence. Continue to respect technical access controls; public redistribution and commercial deployment remain separate decisions.

## 1. Completed-result reconciliation

Frozen baseline from `diagnostics/open_matchday_openfootball_139_result_reconciliation_2026-11-26.json`:

- Open-Matchday completed rows: 526
- OpenFootball completed rows: 241
- Exact baseline matches: 139
- Exact score agreements among those matches: 139
- Score mismatches among those matches: 0
- OpenFootball completed rows unmatched: 102
- Breakdown: Bundesliga 4; Ligue 1 22; Primeira Liga 41; La Liga 35; Premier League 0
- Open-Matchday snapshot commit: `968bc4fdb0adfd2a412962793b59fda2c39bdfd9`
- OpenFootball snapshot commit: `e6744429ee395bc86f247348c6184bb08d4eb361`

### Preliminary alias investigation

A new raw-snapshot comparison identified additional same-date, ordered-pair candidates under manually specified common-name variants:

| Competition | Baseline matches | Additional alias candidates | Candidate score agreements |
|---|---:|---:|---:|
| Bundesliga | 29 | 4 | 4 |
| Ligue 1 | 19 | 9 | 9 |
| Primeira Liga | 17 | 25 | 25 |
| La Liga | 29 | 35 | 35 |
| **Total** | **139** | **73** | **73** |

Examples include TSG 1899 Hoffenheim / TSG Hoffenheim, Racing Club de Lens / RC Lens, Sporting Clube de Portugal / Sporting CP, and Real Racing Club de Santander / R. Racing Club.

A further 29 rows (13 Ligue 1 and 16 Primeira Liga) had no ordered-pair candidate under the first alias set. These are exploratory findings only. The original explicit alias implementation has not yet been reproduced exactly, so none of the 73 candidates has been silently promoted into the baseline. The frozen 139/102 report remains unchanged.

Tracking: [Issue #712 — row-level reconciliation and replacement coverage](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/712).

## 2. Tactical feature source replacement

### Existing evidence

- The retained 11footy archive contains 480 played matches across the two seasons (100 current season, 380 previous season); the current-season played slice ends 8 November 2026.
- Play-by-play exists for 479/480 matches. The archive has 11,885 tracked shots with xG and 960 team-sheet rows, but upstream per-record lineage remains unestablished.
- The latest ESPN summary archive in the readiness report contains six completed observations from Serie B and UEFA Champions League, with zero Premier League observations.
- ESPN's 23-metric team-stat mapping and the ESPN tactical feature builder exist. ESPN summary does not supply tracked xG, shot locations, play-by-play event rows or formations in the audited samples. Those fields remain missing; the tactical group remains incomplete until a suitable replacement passes.
- ESPN and 11footy are not counted as independent upstream origins.

Tracking:
- [Issue #680 — incrementally archive completed ESPN team summaries](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/680)
- [Issue #714 — find and qualify a current-season event-level tactical replacement](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/714)

### Rejected replacement candidate

The separate `nlbair/openplay` 2025/26 historical event dataset was already assessed in the repository under `openplay_event_dataset`. Its existing audit records 39 event gaps, 58 affected matches and 11 confirmed event-goal deficits, plus a conflicting match-table score for Union Berlin–Bochum. Only the affected subset of the release was hash-verified. It is not accepted as a clean replacement. We will not repair it or build correction overlays.

[Issue #713 — candidate qualification closed as not planned](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/713).

Other public event datasets inspected do not fit the current+previous-season window for the target leagues:
- [StatsBomb Open Data](https://github.com/hudl/open-data): event/lineup data, but no 2025/26 coverage for the target big-five men's leagues in the inspected catalogue.
- [Wyscout/Pappalardo event dataset](https://figshare.com/collections/Soccer_match_event_dataset/4415000): 2017/18 top-five leagues plus older international tournaments.
- [IMPECT Open Data](https://github.com/ImpectAPI/open-data): Bundesliga 2023/24 only.
- [Metrica Sports sample data](https://github.com/metrica-sports/sample-data): a few anonymized sample matches, not competition/team-level season coverage.

No event-level replacement has passed qualification. Do not extend the active season window to use older data.

## 3. Player availability

The latest readiness report records one FPL snapshot: 674 player records across 20 Premier League teams.

- 283/674 lack next-round chance-of-playing and a news timestamp.
- 294/674 lack current-round chance-of-playing.
- Some team news timestamps were more than two weeks old at retrieval.
- No historical archive exists yet to validate availability accuracy.
- No validated player-role importance or team-impact formula exists.

The FPL collector is scheduled daily at 23:00 UTC and writes to the private archive branch. Let natural scheduled runs build the archive; do not manually dispatch to manufacture acceptance evidence.

Tracking: [Issue #673 — qualify and archive FPL availability](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/673).

## 4. Tactical compatibility

The current tactical builder produces directional attack-versus-defence context but emits no compatibility score. The proposed next design is to learn directional interactions between a team's attack profile and the opponent's defensive-weakness profile, using competition/season-standardized features and strictly pre-kickoff histories. Do not assume that higher tackle or clearance counts automatically mean stronger defence.

A scalar score requires a versioned formula, chronological out-of-sample evaluation, stable incremental signal, and calibration. If event/xG fields are unavailable, compatibility remains null and the tactical group remains incomplete.

## 5. Future fixtures and model boundaries

- Future fixtures remain quarantine-only until identity, kickoff and lifecycle validation pass.
- The model runs only after the user searches for and selects a stored future fixture.
- OpenScores is not used for future-fixture discovery.
- The next eligible natural Open-Matchday collection noted in the tracker is 3 December 2026 at 01:40 EAT. No manual dispatch or budget bypass is to be used as acceptance evidence.

The original model contract remains unchanged:
- Recent form 20%
- Goals scored 10%
- Goals conceded 10%
- Home/away 10%
- Strength of schedule 15%
- Player availability 5%
- Tactical analysis 30% (playing style 6%, defensive structure 7%, attacking approach 7%, tactical compatibility 10%)
- Ten-match history; latest five weighted 60%, preceding five weighted 40%

Weighted scoring, missing-component renormalization, imputation, training and prediction remain disabled. No weights or canonical model data were changed in this work.

## Execution status

- Created/updated durable GitHub tracking: Issues #712 and #714; progress comments on #654, #673 and #680.
- Closed #713 as not planned after finding the existing openplay quality failures; no repair work was started.
- No source was promoted, no model code or weights were changed, and no PR merge or new CI pass is claimed.
