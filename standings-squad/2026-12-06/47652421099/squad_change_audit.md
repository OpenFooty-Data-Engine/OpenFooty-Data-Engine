# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-12-05T13:05:41.303307Z
- Newer snapshot: 2026-12-06T13:00:35.257244Z
- Teams matched: 28/28 older teams
- Player records: 812 → 819
- Matched player records: 812
- Player records added/removed within matched teams: 7/0
- Listed injury records: 64 → 63
- Suspension entries: 6 → 7
- Matched players with injury-record changes: 43
- Matched players with suspension-record changes: 9

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 34 |
| listed -> none | 5 |
| none -> listed | 4 |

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
| UEFA Europa League | AC Sparta Praha | 30 → 30 | 2 → 1 | 1 → 0 |
| Premiership | Aberdeen | 29 → 29 | 7 → 6 | 0 → 0 |
| Serie B | Ascoli | 29 → 29 | 1 → 1 | 2 → 0 |
| UEFA Europa League | AZ Alkmaar | 29 → 31 | 3 → 3 | 0 → 0 |
| 2. Bundesliga | 1. FC Heidenheim | 28 → 29 | 3 → 2 | 0 → 0 |
| Premiership | Dundee FC | 27 → 28 | 5 → 5 | 0 → 0 |
| Championship | Bristol City | 27 → 27 | 1 → 2 | 1 → 0 |
| Süper Lig | Corendon Alanyaspor | 29 → 29 | 0 → 0 | 0 → 2 |
| UEFA Conference League | CSKA Sofia | 24 → 25 | 0 → 0 | 0 → 0 |
| Championship | Wolverhampton Wanderers | 29 → 29 | 3 → 4 | 0 → 0 |
| Segunda División | CE Sabadell | 29 → 30 | 3 → 1 | 0 → 1 |
| La Liga | Elche CF | 29 → 30 | 3 → 3 | 0 → 0 |
| Premier League | Liverpool | 31 → 31 | 4 → 5 | 0 → 1 |
| Segunda División | CD Leganés | 26 → 26 | 1 → 2 | 0 → 1 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
