# Feature Layers 6–8 coverage audit — 27 November 2026

**Decision:** `INTERNAL_ARCHIVE_COVERAGE_ONLY_NOT_PRODUCTION_VALIDATED`

## Source and scope

- Retained 11footy EPL archive `11footy-2026-11-10`; no new network download.
- Archive SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`.
- Scope: 480 played matches across 2025/26 (380) and 2026/27 (100), ending 8 November 2026.
- Upstream per-record lineage is unresolved. This affects independence/confidence, not the project's blanket private-use permission.

## Layer 6 — standings and team performance

- 960 standings rows: 38 snapshots × 20 teams for 2025/26 and 10 snapshots × 20 teams for 2026/27.
- Zero duplicate `season_id + after_matchday + team_id` keys.
- Zero points-formula conflicts (`3 × wins + draws − deductions`).
- Position ties occur in four 2025/26 snapshots and three 2026/27 snapshots; tie-break ordering has not been independently adjudicated.
- **Status:** internal coverage and points consistency pass; official table validation and fresh current-season coverage remain pending.

## Layer 7 — match statistics

- Feed layer: 960 team-match rows across all 480 matches, no duplicate match/team keys, and zero nulls across 14 core fields.
- Report layer: 960 rows, but advanced defensive/possession/passing fields are 100% null. Do not blend it with the feed layer.
- Tracked shots: 11,885 rows across 468 matches; tracked xG has zero nulls. Twelve matches have no tracked-shot rows; keep those features null.
- Commentary shots: 1,318 rows across 410 matches; xG is null for all commentary rows. Keep this layer separate.
- Match events: 41,033 rows across all 480 matches (31,486 play-by-play; 9,547 summary). Keep layers separate.
- Team sheets: 960 rows across all 480 matches.
- **Status:** internal feed-layer coverage pass; official field-definition/value validation remains pending.

## Layer 8 — player information and availability

- Player match statistics: 19,189 rows across all 480 matches. Minutes, goals, assists, shots and shots-on-target are complete; key passes are 26.1% missing, saves 89.7% missing, and shots faced 5% missing.
- 323 retained player-absence rows across the two seasons are all `kind=unknown`, `certainty=inferred`, and have one source each (277 inferred from team sheets; 46 from roster evidence). They are **not** injury or suspension ground truth.
- FPL snapshot (Premier League only): two retained snapshots, 674 unique players across 20 teams. The 26 November snapshot has 283/674 missing news timestamps, zero future news timestamps, and no missing minutes/starts. Latest-snapshot raw status-code counts: a=482, d=13, i=67, n=1, s=5, u=106.
- **Status:** player availability impact is not ready. Two snapshots and incomplete news timestamps are insufficient to validate pre-kickoff status changes or team impact.

## DataSportsAPI feature-snapshot pilot

The first run (45954871259) stopped after one HTTP 400 because the collector reversed the numeric league-ID/name mapping. PR 796 corrected the mapping. The corrected run (45955383797) completed 40 calls: 13 season lookups, 13 standings snapshots and 14 squad snapshots. It observed 403 players, 34 listed injuries (29 out, 5 dayToDay) and one suspension entry. Injury updatedAt ages: 17 within 7 days, 11 within 8–14 days, 3 within 15–30 days and 3 over 30 days. No rate-limit quota headers were returned. The sample is one team per competition, not full squad coverage.

## Official standings validation

The 27 November DataSportsAPI standings snapshot was compared with official tables. Bundesliga matched 18/18 rows and Serie A 20/20 rows exactly across position, played, W/D/L, goals for/against, goal difference and points. LaLiga's current official page matched the top four rows (4/4); a full 20-row page crawled three days earlier also matched but is excluded from the same-day denominator. Same-day total: 42/42 exact, zero conflicts. See DATASPORTSAPI_STANDINGS_OFFICIAL_AUDIT_2026-11-27.md.

## Fixture statistics status

The first statistics workflow downloaded the qualification artifact and selected 11 recent finished fixtures across 11 competitions, but skipped because the collector did not load DATASPORTSAPI_API_KEY from the environment. It sent zero provider requests. PR 800 fixes this and adds an environment-key regression test. No statistics observations are claimed yet.

## Decisions

- No feature layer is activated for prediction from this archive-only coverage review.
- No source is promoted, no model weights are changed, and no missing component is imputed or renormalized.
- Public accessibility remains blanket permission for private internal use; source switches gate new retrieval only. Record-level data quality determines feature readiness.
- Next evidence: official standings snapshots, official match-statistics comparisons, repeated pre-kickoff FPL snapshots, and independent multi-competition validation.

Machine-readable detail: `data/verification/feature_layers_6_8_coverage_audit_2026-11-27.json`.


## Layer 7 — corrected DataSportsAPI raw statistics interpretation

The bounded statistics run [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120), artifact `15178948035`, returned HTTP 200 for all 11 selected fixtures. Its original summary incorrectly reported zero statistic entries because the parser did not traverse the nested `data.periods[].groups[].items[]` response shape. Offline inspection of the retained raw bodies found:

- 1,433 provider-native metric items across 11 fixtures.
- 50 distinct provider metric keys (52 key/name pairs), with three periods (`all`, `period1`, `period2`) and seven metric groups.
- Metric-key fixture coverage: 36 keys occur in all 11 fixtures; the remaining 14 have partial fixture coverage, which remains explicit.
- All 1,433 items have both home and away value objects and non-null numeric values in this sample. Display strings, ratio totals, provider keys/names, kinds, direction labels and periods are preserved as source-native fields.
- This does not validate metric definitions against official match reports or establish that similarly named fields from other providers are comparable.

PR #803 fixes the nested parser, adds a regression test for value and ratio metrics, and changes the statistics workflow to schedule/manual dispatch only so merging parser code does not trigger another live provider collection. The next natural run is the first acceptance check for the corrected report. The original raw artifact remains immutable.

## Updated Layer 7 decision

Layer 7 now has a bounded provider statistics sample and a parser correction in review. Official metric-definition/value validation and broader field-level coverage remain open. No feature activation or prediction use is enabled.


## Official field-level match-statistics validation — 27 November 2026

The retained DataSportsAPI statistics for Newcastle United 2–2 Arsenal were checked against the Premier League's official Matchweek 11 live reporting. The official report gives first-half shots/on-target as Newcastle 3/0 and Arsenal 11/3, and second-half values as Newcastle 9/3 and Arsenal 2/1. DataSportsAPI matches all 12 home/away scalar values across `totalShots` and `shotsOnGoal`, for first half, second half and the full match. Full-match official values are derived by summing the two published halves. This is one fixture and two metric families only; the remaining fields and fixtures are not thereby validated. See [the machine-readable audit](../data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json).


## Additional official standings comparison — 27 November 2026

A further 52 DataSportsAPI standings rows were compared against official DFL/Bundesliga, LALIGA and UEFA table snapshots: 2. Bundesliga 18/18 exact; LaLiga Hypermotion 19/22 exact with three row conflicts; UEFA Conference League 12/12 exact for the 12 official positions exposed in the available snapshot. Overall, 49/52 rows are exact. The LaLiga Hypermotion conflicts concern Albacete BP, R. Sociedad B (rank only) and AD Ceuta FC. The official pages did not expose exact as-of timestamps; all three conflicts remain unresolved and raw provider data is unchanged. See [the full comparison audit](../data/verification/datasportsapi_standings_official_expansion_2026-11-27.json).


## Additional SPFL and Saudi standings checks — 27 November 2026

A further 18 standings rows were compared against official sources: Scottish Premiership 12/12 exact for position, played, goal difference and points; Saudi Pro League top six 6/6 exact for position, points, played, W/D/L and goal difference. The SPFL page explicitly says it was updated 25 November 2026 at 21:51 UTC, so this is a recent pre-snapshot comparison rather than a timestamp-locked same-day check. The Saudi page did not expose an as-of timestamp and only six of 18 teams were visible. See [the audit](../data/verification/datasportsapi_standings_official_expansion_2_2026-11-27.json).


## Superseding Layer 7 raw-coverage and official-comparison update — 27 November 2026

The prior raw coverage note is now superseded by the machine-readable raw audit and the two official comparison audits:

- The 11 raw DataSportsAPI response bodies contain 1,433 metric items across 50 unique source-native keys. Each fixture has 21 groups (seven per period) and periods `all`, `period1`, and `period2`. All 11 raw body hashes match the manifest; all 1,433 items have non-null home and away numeric values.
- PR [#814](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/814) records the per-fixture and per-field coverage, preserving the old report's zero-entry summary as historical evidence rather than overwriting it. See [raw coverage audit](../data/verification/datasportsapi_statistics_raw_coverage_2026-11-27.json).
- PR [#815](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/815) adds official match-statistics comparisons for Real Madrid–Celta (LALIGA) and Napoli–Torino (Lega Serie A). LALIGA: 12/12 scalar values match across six fields, including documented whole-percent possession rounding. Serie A: 8/14 scalar values match; six conflicts remain in possession, xG and total shots. See [official comparison expansion](../data/verification/datasportsapi_official_match_statistics_expansion_2026-11-27.json).
- Combined with Newcastle United–Arsenal's earlier 12/12 scalar check, the sample now covers three fixtures and three competitions, with 34/40 scalar values matching and six conflicts.

The corrected parser is merged in PR [#804](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/804). The raw response artifact is immutable; corrected parsing and comparisons are overlays. Layer 7 remains **partial** because the sample is small and several provider/official differences remain. No model feature is prediction-ready solely because it is present in a raw response.


## Superseding Layer 6–8 evidence update — 27 November 2026

### Layer 6 — standings

- UEFA Europa League official table comparison: top eight plus bottom twelve, 20/20 sampled rows and 180/180 field values exact across nine fields. The middle sixteen rows were not checked; official table date is 26 November and provider snapshot date is 27 November. See [audit](../data/verification/datasportsapi_uefa_europa_standings_official_2026-11-27.json).

### Layer 7 — statistics

- Raw presence audit: 11 fixtures, 1,433 items, 50 source-native keys, 21 groups per fixture across three periods, 11/11 hashes verified.
- Official directly comparable field checks: three fixtures across three competitions, 40 scalar comparisons, 34 matches and six conflicts. The separate Bundesliga xG comparison is excluded from this count because the official and provider models are not established as equivalent. See [xG comparability audit](../data/verification/datasportsapi_bundesliga_xg_definition_comparison_2026-11-27.json).

### Layer 8 — player availability

- One snapshot covers 14 teams/14 competitions and 403 unique players. 34 injury records (29 out, five dayToDay), one suspension; all 34 injury records contain since, expectedReturn and updatedAt.
- 17 injury updates are older than seven days; six are older than fourteen days; oldest is 78.46 days. 369 players without injury objects are unknown/not reported, not available.
- No repeated timeline or official pre-kickoff validation exists. See [availability audit](../data/verification/datasportsapi_player_availability_snapshot_2026-11-27.json).

Layer 6–8 remain partial. None of these audits authorizes canonical ingestion, feature activation, training or prediction.


## Additional partial official standings comparison — Premier League, 27 November 2026

The official Premier League Matchweek 11 reporting page exposes the top eleven rows and position, played, goal difference and points. All 11 positions and 44 scalar values match the DataSportsAPI snapshot exactly. The remaining nine rows and the other table fields are not claimed as checked. The official page does not expose a precise as-of timestamp, so this is not timestamp-locked. See [the audit](verification/DATASPORTSAPI_PREMIER_LEAGUE_STANDINGS_PARTIAL_2026-11-27.md) and [machine-readable evidence](../data/verification/datasportsapi_premier_league_standings_official_partial_2026-11-27.json).


## Superseding Premier League standings comparison — full table, 27 November 2026

The official Premier League Matchweek 11 reporting excerpt exposes all 20 rows. DataSportsAPI matches all 20 positions and 80 scalar values across position, played, goal difference and points. This supersedes the earlier top-11/44-value partial comparison, while retaining that earlier audit as a historical first pass. The official page does not expose a precise as-of timestamp and does not show W/D/L or GF/GA in the excerpt. See [full-table audit](verification/DATASPORTSAPI_PREMIER_LEAGUE_STANDINGS_FULL_2026-11-27.md) and [machine-readable evidence](../data/verification/datasportsapi_premier_league_standings_official_full_2026-11-27.json).


## Official FPL statistics addendum — Newcastle United 2–2 Arsenal, 27 November 2026

The official Fantasy Premier League match-detail page provides two additional match-total checks against the retained DataSportsAPI response: yellow cards 6/6 and saves 3/3. The source lists player-level events, so the comparison intentionally uses match totals only and does not infer home/away allocation. This is one fixture and two extra metric families, not a competition expansion; it remains separate from the existing aggregate scalar denominator pending a consolidated de-duplicated audit. See [addendum](verification/DATASPORTSAPI_NEWCASTLE_ARSENAL_FPL_STATISTICS_ADDENDUM_2026-11-27.md) and [machine-readable evidence](../data/verification/datasportsapi_newcastle_arsenal_fpl_statistics_addendum_2026-11-27.json).


## Additional Layer 7 official statistics check — St. Pauli 2–0 Bochum, 27 November 2026

The official Bundesliga live ticker records five yellow cards. DataSportsAPI's match total is also five, but its home/away split is 3–2 while the official player/team evidence yields 4–1. The match-total scalar matches; both team-split scalars conflict. Preserve the provider response unchanged and do not adjudicate without a documented counting convention. The official Bundesliga xGoals (3.33–1.24) and provider expectedGoals (2.67–1.35) remain non-comparable because provider methodology is undocumented. This adds a fourth competition to the bounded statistics sample, but only one metric family. See [audit](verification/DATASPORTSAPI_ST_PAUL_BOCHUM_YELLOW_CARD_AUDIT_2026-11-27.md) and [machine-readable evidence](../data/verification/datasportsapi_st_pauli_bochum_yellow_card_audit_2026-11-27.json).
