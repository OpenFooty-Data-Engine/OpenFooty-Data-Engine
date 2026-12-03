# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-12-01T22:22:36.554283Z
- Newer snapshot: 2026-12-03T03:34:23.641096Z
- Teams matched: 28/28 older teams
- Player records: 851 → 810
- Matched player records: 802
- Player records added/removed within matched teams: 8/49
- Listed injury records: 54 → 59
- Suspension entries: 11 → 5
- Matched players with injury-record changes: 36
- Matched players with suspension-record changes: 3

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 26 |
| listed -> none | 2 |
| none -> listed | 8 |

## Injury timestamp quality

| Check | Count |
|---|---:|
| Missing updatedAt | 0 |
| Future updatedAt | 0 |
| Missing/invalid expectedReturn | 3 |
| expectedReturn before snapshot | 0 |

## Team-level changes

| Competition | Team | Squad size | Listed injuries | Suspension entries |
|---|---|---:|---:|---:|
| UEFA Europa League | AC Sparta Praha | 32 → 30 | 0 → 2 | 0 → 0 |
| UEFA Europa League | AZ Alkmaar | 32 → 30 | 4 → 4 | 0 → 0 |
| Premier League | AFC Bournemouth | 30 → 28 | 2 → 3 | 2 → 1 |
| 2. Bundesliga | 1. FC Heidenheim | 29 → 28 | 2 → 3 | 0 → 0 |
| 2. Bundesliga | 1. FC Nürnberg | 30 → 31 | 1 → 3 | 0 → 0 |
| Premiership | Dundee FC | 32 → 27 | 4 → 4 | 0 → 0 |
| Championship | Bristol City | 27 → 27 | 2 → 2 | 1 → 1 |
| Bundesliga | Borussia Mönchengladbach | 31 → 30 | 5 → 4 | 1 → 0 |
| Süper Lig | Corendon Alanyaspor | 36 → 29 | 0 → 0 | 0 → 0 |
| Serie B | Carrarese | 32 → 30 | 0 → 0 | 0 → 0 |
| UEFA Conference League | CSKA Sofia | 25 → 24 | 0 → 0 | 0 → 0 |
| UEFA Conference League | Atalanta | 33 → 26 | 3 → 3 | 0 → 0 |
| Championship | Wolverhampton Wanderers | 30 → 29 | 2 → 2 | 0 → 0 |
| Saudi Pro League | Al-Khaleej | 36 → 37 | 0 → 0 | 0 → 0 |
| Saudi Pro League | Al-Kholood | 27 → 27 | 0 → 0 | 0 → 0 |
| Süper Lig | Kasımpaşa A.Ş. | 38 → 37 | 2 → 2 | 1 → 1 |
| Serie A | Napoli | 32 → 30 | 5 → 5 | 0 → 0 |
| Ligue 1 | Stade Brestois 29 | 25 → 26 | 1 → 1 | 0 → 0 |
| La Liga | Atlético de Madrid | 29 → 27 | 2 → 2 | 4 → 0 |
| La Liga | Elche CF | 30 → 29 | 3 → 3 | 0 → 0 |
| Premier League | Liverpool | 35 → 31 | 3 → 3 | 0 → 0 |
| Segunda División | CD Leganés | 29 → 26 | 0 → 0 | 0 → 0 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
