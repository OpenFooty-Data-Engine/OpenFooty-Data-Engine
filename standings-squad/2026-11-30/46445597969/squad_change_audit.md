# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-11-29T13:04:35.131040Z
- Newer snapshot: 2026-11-30T15:02:16.143726Z
- Teams matched: 28/28 older teams
- Player records: 803 → 804
- Matched player records: 803
- Player records added/removed within matched teams: 1/0
- Listed injury records: 65 → 51
- Suspension entries: 5 → 6
- Matched players with injury-record changes: 40
- Matched players with suspension-record changes: 1

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 24 |
| listed -> none | 15 |
| none -> listed | 1 |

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
| UEFA Europa League | AC Sparta Praha | 31 → 31 | 3 → 0 | 0 → 0 |
| Premiership | Aberdeen | 29 → 29 | 7 → 6 | 0 → 0 |
| UEFA Europa League | AZ Alkmaar | 30 → 31 | 6 → 4 | 0 → 0 |
| Premier League | AFC Bournemouth | 29 → 29 | 5 → 2 | 1 → 2 |
| 2. Bundesliga | 1. FC Heidenheim | 27 → 27 | 3 → 2 | 0 → 0 |
| 2. Bundesliga | 1. FC Nürnberg | 27 → 27 | 2 → 1 | 0 → 0 |
| Ligue 1 | Paris FC | 25 → 25 | 1 → 0 | 0 → 0 |
| UEFA Conference League | Atalanta | 27 → 27 | 1 → 2 | 0 → 0 |
| Süper Lig | Kasımpaşa A.Ş. | 33 → 33 | 3 → 2 | 1 → 1 |
| Segunda División | CE Sabadell | 31 → 31 | 2 → 1 | 0 → 0 |
| Premier League | Liverpool | 30 → 30 | 3 → 2 | 0 → 0 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
