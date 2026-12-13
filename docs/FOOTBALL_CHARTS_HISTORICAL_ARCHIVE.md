# Football Charts historical results archive

## Source and scope

- Publisher: Football Charts / Damir Devetak.
- Dataset: *Football Match Results and Goal Timing*, release 2026.10.
- Immutable dataset revision: `58fb2c95c88635843e68639cad13d20d6f4b315d`.
- Source file: `football_charts_matches.csv` (9,800,279 bytes; SHA-256 `08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10`).
- Actual file: 76,991 completed matches, 92 leagues, 42 countries, seven season labels, 2023-02-17 through 2026-07-05.
- The pinned README says "93 leagues" in its opening paragraph and "92 leagues" in its contents section; the CSV contains 92.
- Licence: CC BY 4.0. Required attribution: **Data by football-charts.com**.
- Fields: league/country/season, UTC kickoff/date, home/away teams, half-time/full-time scores, numeric goals/result, first-goal minute and all goal minutes.

## Target coverage

The exact country/league-name audit maps **14 of 20** target competitions and 13,810 match rows:

- Present: Premier League, Championship, La Liga, Bundesliga, 2. Bundesliga, Serie A, Serie B, Ligue 1, Ligue 2, Eredivisie, Primeira Liga, Scottish Premiership, Süper Lig and Saudi Pro League.
- Absent: Segunda División, UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup and Africa Cup of Nations.
- Primeira Liga has 2025/26 only in this snapshot; the other mapped competitions have three season labels (2023/24–2025/26).
- The snapshot is historical only and cannot supply 2026/27 current-season fixtures/results.

## First integrity findings

The whole 92-league file has two duplicate-key groups, both outside the 20 target competitions:

1. An exact duplicate of Bourg-en-Bresse vs Le Puy-en-Velay in France National (2025/26).
2. A conflicting duplicate for Werder Bremen II vs Hamburger SV II in Regionalliga North (2025/26): one row says 1–1 and another says 2–1.

The target-only subset has no duplicate-key groups, no row-level score conflicts and no missing kickoff UTC values. It has 10 missing half-time scores. This target-subset result is not an official-source validation and does not qualify the source for canonical ingestion.

Goal-time audit findings for the whole file:

- 5,842 blank goal-time lists, including 57 rows where the full-time score records goals.
- Seven `Not found` sentinels, all on rows with goals.
- 71,142 parseable goal-time lists.
- 78 parseable goal-time-count/full-time-score mismatches.
- 62 rows where `first_goal_time` differs from the minimum of `all_goal_times`.
- Five rows have missing/invalid kickoff UTC; zero kickoff-date mismatches; 85 rows lack half-time scores.

For the 13,810 target-competition rows, the corrected audit finds **four** parseable goal-time-count mismatches, seven blank goal-time lists despite goals, 13 first-goal-time/minimum-list mismatches and ten missing half-time scores. There are no target-subset duplicate-key groups, row-level score conflicts or missing kickoff UTC values. Goal-time fields are not eligible for model features.

The pinned dataset card claims 71,149 rows carry goal minutes and 83 count mismatches. The actual file contains 71,142 parseable lists plus seven `Not found` sentinels, and the strict audit finds 78 parseable count mismatches. The difference from the published claims remains unresolved; the audit does not force the observed counts to match the card.

## Intended use and qualification boundary

Historical results backfill and independent cross-check only. The source may be a useful results candidate for the 14 covered target competitions after stratified official-result validation and source-lineage review. Do not use the goal-time fields. Keep the duplicate/conflicting rows preserved in raw quarantine; do not silently deduplicate or choose a score.

The first raw retrieval and source README are stored in the private `source-archive` branch under `football-charts/2026.10/`. The corrected report is `diagnostics/football-charts/historical_archive_2026-11-26_run_45753083850.md` (and JSON counterpart) on `diagnostics-reports`. It supersedes the initial report from run `45752134113`, whose parser counted `Not found` sentinels as goal-count mismatches and did not distinguish conflicting duplicate groups. The corrected audit distinguishes whole-file integrity from target-subset integrity. The source remains quarantined: no canonical ingestion, feature promotion, training or prediction is enabled.

## Audit rules

- Preserve exact downloaded bytes, pinned source revision, source README and SHA-256.
- Validate schema, match identity, duplicate groups, conflicting duplicate scores, score/result consistency, kickoff UTC/date agreement and missingness.
- Keep blank and `Not found` goal-time values distinct; never impute missing times.
- Report exact target coverage and target-only quality; do not infer a missing competition from a similar name.
- Do not use this snapshot to reconstruct the frozen 2026/27 139/102 comparison baseline.
