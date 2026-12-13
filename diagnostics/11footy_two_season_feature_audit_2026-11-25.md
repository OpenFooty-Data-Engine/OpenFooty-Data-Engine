# 11footy two-season feature-quality audit — 25 November 2026

**Evidence:** retained 11footy release `11footy-2026-11-10`, archive SHA-256 `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`. Parser v2 was run offline in [workflow run #45607663382](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45607663382); the scope artifact is [#15018312949](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45607663382/artifacts/15018312949). No upstream request was made.

## Active scope

| Season | Match rows | Played | Scheduled | Notes |
|---|---:|---:|---:|---|
| 2025/26 (ID 269) | 380 | 380 | 0 | Complete previous-season match set |
| 2026/27 (ID 270) | 380 | 100 | 280 | Last played kickoff: 8 Nov 2026, 16:30 UTC |
| **Active normalized total** | **760** | **480** | **280** | 9,120 older rows excluded from normalized output but preserved in raw archive |

Of the 280 current-season scheduled rows, 270 were future-dated and 10 were already past-dated at the original retrieval timestamp. None is prediction-ready until reconciled with the current fixture source.

## Match-level feature coverage

| Dataset layer | Coverage | Findings |
|---|---|---|
| Match events | 480/480 matches have a summary or event record | Play-by-play exists for 479/480; match 57959 is missing that layer. Summary layer exists for all 480. |
| Team statistics | 480/480 have two feed rows | Feed layer has 960 rows; only two missing woodwork values, both for match 57959. Report layer has many fields absent and must remain separate. |
| Shots | 480/480 have shot rows | 11,885 tracked shots have xG; 1,318 commentary shots have no xG. There are 14 cross-layer duplicate signatures. |
| Player match records | 480/480 | 19,190 rows; exactly 11 starters per team across all 960 match/team groups; no duplicate player keys. |
| Team sheets | 480/480 | 960 rows; every team sheet reports 11 starters. |
| Player match statistics | 480/480 | 19,189 rows. |
| Player event counts | 480/480 | 16,057 rows. |

### Layer handling

- **Events:** 31,486 play-by-play rows and 9,547 summary rows. There are 1,648 identical event signatures across the layers. Preserve layer provenance; do not blindly combine or double-count them. Event IDs are unique. Final event scores agree with the match ledger in all 480 played matches.
- **Team statistics:** keep `feed` and `report` separate. Feed is materially more complete. Its possession sums, pass counts, shot-on-target bounds and non-negative numeric values passed the tested invariants. The report layer is sparse and has some differing values; do not silently coalesce.
- **Shots:** use the tracked layer for xG. Commentary-layer shots have no xG; preserve them separately and deduplicate cross-layer matches before any combined count.
- **Lineups:** the release has 11 starters per team, but the lineups are post-match records. Use them only for historical matches; future lineup features need a separately verified pre-kickoff source.

## Leakage controls

1. Derive recent form, tactical, attacking and defensive features only from matches completed before the target kickoff.
2. Use 2025/26 season aggregates only as prior-season baselines for 2026/27; do not use current-season aggregates as historical pre-match features.
3. Treat `standings.after_matchday` and `form_last_five` as post-round snapshots. Use only a snapshot strictly before the target fixture's matchday.
4. Rebuild head-to-head from dated match rows; do not use the pre-aggregated table until it can be filtered by target kickoff.
5. Exclude `player_absences` and other personal-data-heavy tables from initial features.
6. Keep current-season match features stale after 8 November until the current fixture/result feed refreshes and reconciles them.
7. Keep all 270 future scheduled rows prediction-ineligible until exact fixture identity is verified.

## Decision

The previous season and available current-season played slice are structurally rich enough for offline feature engineering. This audit does not promote rows to production features or predictions. Temporal joins, layer provenance, current-season refresh and fixture reconciliation remain mandatory.
