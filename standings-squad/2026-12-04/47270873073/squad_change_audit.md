# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-12-03T03:34:23.641096Z
- Newer snapshot: 2026-12-04T05:02:28.740768Z
- Teams matched: 28/28 older teams
- Player records: 810 → 811
- Matched player records: 810
- Player records added/removed within matched teams: 1/0
- Listed injury records: 59 → 64
- Suspension entries: 5 → 5
- Matched players with injury-record changes: 41
- Matched players with suspension-record changes: 0

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 34 |
| listed -> none | 1 |
| none -> listed | 6 |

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
| Premiership | Aberdeen | 29 → 29 | 7 → 8 | 0 → 0 |
| Bundesliga | SV Elversberg | 27 → 27 | 1 → 2 | 0 → 0 |
| Bundesliga | Borussia Mönchengladbach | 30 → 30 | 4 → 5 | 0 → 0 |
| UEFA Conference League | Atalanta | 26 → 26 | 3 → 2 | 0 → 0 |
| Süper Lig | Kasımpaşa A.Ş. | 37 → 38 | 2 → 2 | 1 → 1 |
| Segunda División | CE Sabadell | 29 → 29 | 1 → 3 | 0 → 0 |
| Segunda División | CD Leganés | 26 → 26 | 0 → 1 | 0 → 0 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
