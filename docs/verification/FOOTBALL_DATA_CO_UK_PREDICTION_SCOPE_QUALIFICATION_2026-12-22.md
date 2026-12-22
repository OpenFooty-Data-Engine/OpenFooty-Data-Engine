# Football-Data.co.uk Prediction Scope Qualification — 2026-12-22

## Decision

Enable **prediction only** for the exact competition-season-metric scopes listed below. Training remains disabled. The source is not a future-fixture provider. This qualification is based on retained canonical data and the existing project-owner policy in `config/source_controls.json`; it does not enable redistribution or commercial use.

## Data audit

- Accepted statistics: **46,324 rows**
- Fixtures represented: **6,116**
- Canonical metrics: `corners`, `fouls`, `shots`, `shots_on_target`
- Conflicting accepted slots within this source: **0**
- Accepted statistic rows with non-verified evidence: **0**
- Negative values: **0**
- `shots_on_target > shots`: **0**
- Evidence rows with an accepted canonical result: **5,320**, all **5,320/5,320** scores match exactly.
- Evidence rows without an accepted canonical result: **829**; these remain excluded from accepted-result history.
- Provisional evidence rows: **33**, with **0** accepted statistic rows.

The four metric ranges are plausible: corners 0–21, fouls 0–31, total shots 0–43, shots on target 0–17. 5,682 fixtures have all four metrics; 434 fixtures have only fouls and therefore cannot satisfy the four-metric history threshold.

## Exact prediction eligibility scopes

Eligibility is created only for competition-season pairs with all four metrics present in accepted canonical statistics. Each listed scope receives four prediction-only eligibility records.

| Competition | Season | Fixtures with accepted stats |
|---|---:|---:|
| 2. Bundesliga | 2025/26 | 306 |
| 2. Bundesliga | 2026/27 | 50 |
| Bundesliga | 2025/26 | 306 |
| Championship | 2025/26 | 552 |
| Premier League | 2025/26 | 380 |
| La Liga | 2025/26 | 380 |
| Segunda División | 2025/26 | 457 |
| Segunda División | 2026/27 | 147 |
| Ligue 1 | 2025/26 | 306 |
| Ligue 1 | 2026/27 | 126 |
| Ligue 2 | 2025/26 | 306 |
| Ligue 2 | 2026/27 | 49 |
| Serie A | 2025/26 | 379 |
| Serie B | 2025/26 | 380 |
| Serie B | 2026/27 | 137 |
| Eredivisie | 2025/26 | 306 |
| Eredivisie | 2026/27 | 72 |
| Primeira Liga | 2025/26 | 306 |
| Primeira Liga | 2026/27 | 74 |
| Scottish Premiership | 2025/26 | 184 |
| Scottish Premiership | 2026/27 | 105 |
| Süper Lig | 2025/26 | 305 |
| Süper Lig | 2026/27 | 69 |

The 2026/27 Bundesliga (58 fixtures), Championship (187), La Liga (44) and Serie A (145) scopes currently have only one metric and are deliberately excluded. No eligibility is created for those partial scopes.

## Prediction safety

- All eligibility rows set `prediction_allowed=true` and `training_allowed=false`.
- Scope is exact to source, competition, season and metric.
- Fixtures still require accepted canonical results and exact team identity.
- The existing readiness gate still requires at least three stat-bearing matches in each team's last ten and the relevant tactical profile.
- The 829 evidence rows without accepted canonical results and the 33 provisional records do not enter prediction history.
- Other providers remain ineligible unless separately qualified. PitchAPI's explicit training/prediction exclusion is unchanged; Cornerflick's API-Football lineage is not treated as independent.
- No production database was changed; eligibility records are applied only to Neon `rebuild-schema-dev`.


## Applied prediction-scope result

After inserting 92 exact prediction-only eligibility rows (23 competition-season scopes × four metrics) into Neon `rebuild-schema-dev`, the corrected fail-closed prediction view contains only `football-data-co-uk` and `premier-league-pulselive` statistics. Readiness is **1,211 of 2,894** upcoming fixtures; **1,682** remain statistics-blocked and **1** remains tactical-profile-blocked. No unapproved PitchAPI, FBref or Cornerflick rows appear in the qualified statistics view. Training remains disabled for Football-Data.co.uk.
