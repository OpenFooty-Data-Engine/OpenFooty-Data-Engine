# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-11-28T04:55:23.128336Z
- Newer snapshot: 2026-11-29T13:04:35.131040Z
- Teams matched: 14/14 older teams
- Player records: 404 → 803
- Matched player records: 401
- Player records added/removed within matched teams: 1/3
- Listed injury records: 33 → 65
- Suspension entries: 0 → 5
- Matched players with injury-record changes: 14
- Matched players with suspension-record changes: 2

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 11 |
| listed -> none | 1 |
| none -> listed | 2 |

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
| Premiership | Aberdeen | 28 → 29 | 7 → 7 | 0 → 0 |
| Bundesliga | Borussia Mönchengladbach | 30 → 30 | 5 → 5 | 0 → 1 |
| Championship | Wolverhampton Wanderers | 28 → 28 | 1 → 2 | 0 → 0 |
| Serie A | Napoli | 31 → 31 | 5 → 6 | 0 → 0 |
| La Liga | Atlético de Madrid | 27 → 25 | 2 → 2 | 0 → 1 |
| Premier League | Liverpool | 31 → 30 | 4 → 3 | 0 → 0 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
