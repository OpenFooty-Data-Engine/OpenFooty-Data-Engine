# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-12-04T05:02:28.740768Z
- Newer snapshot: 2026-12-05T13:05:41.303307Z
- Teams matched: 28/28 older teams
- Player records: 811 → 812
- Matched player records: 810
- Player records added/removed within matched teams: 2/1
- Listed injury records: 64 → 64
- Suspension entries: 5 → 6
- Matched players with injury-record changes: 45
- Matched players with suspension-record changes: 1

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 37 |
| listed -> none | 4 |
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
| UEFA Europa League | AC Sparta Praha | 30 → 30 | 2 → 2 | 0 → 1 |
| Premiership | Aberdeen | 29 → 29 | 8 → 7 | 0 → 0 |
| UEFA Europa League | AZ Alkmaar | 30 → 29 | 4 → 3 | 0 → 0 |
| Premiership | Dundee FC | 27 → 27 | 4 → 5 | 0 → 0 |
| Championship | Bristol City | 27 → 27 | 2 → 1 | 1 → 1 |
| Championship | Wolverhampton Wanderers | 29 → 29 | 2 → 3 | 0 → 0 |
| Saudi Pro League | Al-Kholood | 27 → 29 | 0 → 0 | 0 → 0 |
| Ligue 1 | Stade Brestois 29 | 26 → 26 | 1 → 2 | 0 → 0 |
| Serie A | Monza | 32 → 32 | 2 → 1 | 0 → 0 |
| Premier League | Liverpool | 31 → 31 | 3 → 4 | 0 → 0 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
