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

The first run (GitHub Actions run 45954871259) stopped after one HTTP 400 because the collector reversed the numeric league-ID/name mapping. It made no retry and sent no standings or squad requests. The raw error and hash are preserved in artifact 15178242269. PR 796 corrects the mapping and adds a regression test. The corrected run remains capped at 40 calls; combined with the fixture collector's 45-call cap, the conservative local daily budget is 85.

## Decisions

- No feature layer is activated for prediction from this archive-only coverage review.
- No source is promoted, no model weights are changed, and no missing component is imputed or renormalized.
- Public accessibility remains blanket permission for private internal use; source switches gate new retrieval only. Record-level data quality determines feature readiness.
- Next evidence: official standings snapshots, official match-statistics comparisons, repeated pre-kickoff FPL snapshots, and independent multi-competition validation.

Machine-readable detail: `data/verification/feature_layers_6_8_coverage_audit_2026-11-27.json`.


## Corrected DataSportsAPI current-season snapshots — 27 November 2026

The corrected feature-snapshot run [#45955383797](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45955383797), artifact `15179070900`, completed within its 40-request cap: 13 season lookups, 13 standings requests and 14 squad requests. All 13 mapped current seasons and 13 standings snapshots were observed. Fourteen squad snapshots returned 403 player records.

### Layer 6 — current standings snapshot

- 282 rows across 13 competitions; provider team IDs and ranks are unique in every snapshot.
- No missing required standings fields in the retained sample.
- Played = wins + draws + losses for all 282 rows; goal difference = goals for − goals against for all 282 rows.
- Two rows have points below the unadjusted 3×wins + draws total; both carry an explicit four-point federation-deduction note. After applying only those source-stated deductions, no unexplained points arithmetic difference remains.
- These are internal consistency checks, not official standings validation. The provider response did not establish a source-published as-of timestamp in the retained summary; currentness/freshness remains UNKNOWN.

### Layer 8 — current squad/availability snapshot

- Fourteen squads; 403 players; all 403 have a provider player ID and name, with no duplicate player IDs within a squad.
- Thirty-four players have a provider-listed injury object: 29 `out`, five `dayToDay`. All 34 include `updatedAt`, `since` and `expectedReturn` values.
- Seventeen of those 34 injury update timestamps were more than seven days old at retrieval; six were more than 14 days old and three more than 30 days old. No universal TTL is assumed, so this is an age distribution, not an automatic stale/fresh decision.
- One suspension entry includes both `from` and `until` dates.
- The other 369 players have no injury listed by this source. They are NOT_REPORTED/UNKNOWN, not confirmed AVAILABLE. No player-to-team impact score is produced.

## Layer 7 — corrected raw match-statistics interpretation

The bounded statistics run [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120), artifact `15178948035`, returned HTTP 200 for all 11 selected fixtures. Its original summary incorrectly reported zero statistic entries because the parser did not traverse the nested `data.periods[].groups[].items[]` response shape. Offline inspection of the retained raw bodies found:

- 1,433 provider-native metric items across 11 fixtures.
- 50 distinct provider metric keys (52 key/name pairs), with three periods (`all`, `period1`, `period2`) and seven metric groups.
- 36 metric keys appear in all 11 fixtures; the remaining 14 have partial fixture coverage, which must stay explicit.
- All 1,433 items have both home and away value objects and non-null numeric values in this sample. Display strings, ratio totals, provider keys/names, kinds, direction labels and periods are preserved as source-native fields.
- This does not validate metric definitions against official match reports or establish that similarly named fields from other providers are comparable.

This PR fixes the nested parser, adds a regression test for value and ratio metrics, and changes the statistics workflow to schedule/manual dispatch only so merging parser code does not trigger another live provider collection. The next natural run is the first acceptance check for the corrected report. The original raw artifact remains immutable.

## Updated Layer 6–8 decision

- Layer 6 has current provider standings observations and internal arithmetic/identity checks, but official table reconciliation and source freshness remain open.
- Layer 7 has a bounded provider statistics sample and a parser correction; official metric-definition/value validation and broader field coverage remain open.
- Layer 8 has a bounded squad snapshot with explicit provider-listed injury/suspension records, but source freshness, official status corroboration and player-impact validation remain open.
- All three layers remain NOT_COMPLETE. No model feature, training, prediction or weight change is enabled.
