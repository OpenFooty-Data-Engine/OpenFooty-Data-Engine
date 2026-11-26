# Football Charts historical results archive audit

- Retrieved: 2026-11-26T04:06:35.898668+00:00
- Source revision: `58fb2c95c88635843e68639cad13d20d6f4b315d`
- File SHA-256: `08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10`
- Licence: CC BY 4.0
- Qualification: **QUARANTINE_ONLY**

## Snapshot

- Rows: 76,991
- Leagues: 92
- Countries: 42
- Seasons: 7
- Date range: 2023-02-17 to 2026-07-05
- Target competitions: 14/20
- Rows in target competitions: 13,810

## Match integrity

- Duplicate-key groups: 2
- Duplicate rows beyond first occurrence: 2
- Exact duplicate groups: 1
- Conflicting duplicate groups: 1
- Duplicate groups with score conflicts: 1
- Row-level score conflicts: 0
- Target-subset duplicate groups: 0
- Target-subset score integrity: **PASS**
- Whole-file score integrity: **FAIL**
- Missing/invalid kickoff UTC: 5
- Kickoff/date mismatches: 0
- Missing half-time scores: 85

## Goal-time quality (not model eligible)

- Blank goal-time rows: 5842
- Blank goal-time rows despite goals scored: 57
- 'Not found' sentinel rows: 7
- 'Not found' rows despite goals scored: 7
- Parseable goal-time lists: 71142
- Parseable goal-time count mismatches: 78
- Dataset-card count-mismatch claim: 83
- First-goal-time/minimum-list mismatches: 62

## Target competition coverage and quality

| Target | Present | Rows | Seasons | Goal-count mismatches | Blank with goals | First-goal mismatches |
|---|---:|---:|---|---:|---:|---:|
| Premier League | yes | 1140 | 2023-2024, 2024-2025, 2025-2026 | 0 | 0 | 1 |
| Championship | yes | 1662 | 2023-2024, 2024-2025, 2025-2026 | 0 | 1 | 0 |
| La Liga | yes | 1140 | 2023-2024, 2024-2025, 2025-2026 | 0 | 0 | 0 |
| Segunda División | no | 0 | — | 0 | 0 | 0 |
| Bundesliga | yes | 919 | 2023-2024, 2024-2025, 2025-2026 | 0 | 1 | 0 |
| 2. Bundesliga | yes | 921 | 2023-2024, 2024-2025, 2025-2026 | 0 | 0 | 3 |
| Serie A | yes | 1140 | 2023-2024, 2024-2025, 2025-2026 | 2 | 0 | 1 |
| Serie B | yes | 1150 | 2023-2024, 2024-2025, 2025-2026 | 0 | 1 | 1 |
| Ligue 1 | yes | 921 | 2023-2024, 2024-2025, 2025-2026 | 0 | 0 | 3 |
| Ligue 2 | yes | 995 | 2023-2024, 2024-2025, 2025-2026 | 1 | 1 | 0 |
| UEFA Champions League | no | 0 | — | 0 | 0 | 0 |
| UEFA Europa League | no | 0 | — | 0 | 0 | 0 |
| UEFA Conference League | no | 0 | — | 0 | 0 | 0 |
| Eredivisie | yes | 930 | 2023-2024, 2024-2025, 2025-2026 | 1 | 0 | 1 |
| Primeira Liga | yes | 308 | 2025-2026 | 0 | 0 | 0 |
| Premiership | yes | 630 | 2023-2024, 2024-2025, 2025-2026 | 0 | 0 | 0 |
| Süper Lig | yes | 1028 | 2023-2024, 2024-2025, 2025-2026 | 0 | 2 | 1 |
| Saudi Pro League | yes | 926 | 2023-2024, 2024-2025, 2025-2026 | 0 | 1 | 2 |
| FIFA World Cup | no | 0 | — | 0 | 0 | 0 |
| Africa Cup of Nations | no | 0 | — | 0 | 0 | 0 |

## Duplicate groups

- EXACT_DUPLICATE: National — Bourg en Bresse vs Le Puy-en-Velay (lines 21169, 21175); score conflict=False; target=outside target set.
- CONFLICTING_DUPLICATE: Regionalliga North — Werder Bremen II vs Hamburger SV II (lines 25160, 25163); score conflict=True; target=outside target set.

## Qualification boundary

This snapshot remains quarantined. The target subset has no observed duplicate-key groups or row-level score conflicts, but independent official sampling and source-lineage review are still required. Goal-time fields remain excluded from model features. No canonical ingestion, training, feature promotion or prediction is enabled.

## Attribution

Data by football-charts.com (CC BY 4.0).
