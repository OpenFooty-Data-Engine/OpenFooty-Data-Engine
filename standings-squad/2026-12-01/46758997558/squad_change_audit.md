# DataSportsAPI adjacent squad snapshot audit

- Older snapshot: 2026-11-30T15:02:16.143726Z
- Newer snapshot: 2026-12-01T22:22:36.554283Z
- Teams matched: 28/28 older teams
- Player records: 804 → 851
- Matched player records: 793
- Player records added/removed within matched teams: 58/11
- Listed injury records: 51 → 54
- Suspension entries: 6 → 11
- Matched players with injury-record changes: 32
- Matched players with suspension-record changes: 2

## Injury record changes

| Transition | Count |
|---|---:|
| listed -> listed | 28 |
| listed -> none | 1 |
| none -> listed | 3 |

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
| UEFA Europa League | AC Sparta Praha | 31 → 32 | 0 → 0 | 0 → 0 |
| Premiership | Aberdeen | 29 → 29 | 6 → 7 | 0 → 0 |
| Serie B | Ascoli | 29 → 29 | 1 → 1 | 0 → 2 |
| UEFA Europa League | AZ Alkmaar | 31 → 32 | 4 → 4 | 0 → 0 |
| Premier League | AFC Bournemouth | 29 → 30 | 2 → 2 | 2 → 2 |
| 2. Bundesliga | 1. FC Heidenheim | 27 → 29 | 2 → 2 | 0 → 0 |
| 2. Bundesliga | 1. FC Nürnberg | 27 → 30 | 1 → 1 | 0 → 0 |
| Premiership | Dundee FC | 27 → 32 | 4 → 4 | 0 → 0 |
| Championship | Bristol City | 27 → 27 | 2 → 2 | 1 → 1 |
| Bundesliga | Borussia Mönchengladbach | 30 → 31 | 5 → 5 | 1 → 1 |
| Ligue 1 | Paris FC | 25 → 25 | 0 → 1 | 0 → 0 |
| Süper Lig | Corendon Alanyaspor | 27 → 36 | 0 → 0 | 0 → 0 |
| Serie B | Carrarese | 30 → 32 | 0 → 0 | 0 → 0 |
| UEFA Conference League | CSKA Sofia | 25 → 25 | 0 → 0 | 0 → 0 |
| UEFA Conference League | Atalanta | 27 → 33 | 2 → 3 | 0 → 0 |
| Championship | Wolverhampton Wanderers | 28 → 30 | 2 → 2 | 0 → 0 |
| Saudi Pro League | Al-Khaleej | 36 → 36 | 0 → 0 | 0 → 0 |
| Saudi Pro League | Al-Kholood | 29 → 27 | 0 → 0 | 0 → 0 |
| Süper Lig | Kasımpaşa A.Ş. | 33 → 38 | 2 → 2 | 1 → 1 |
| Segunda División | CE Sabadell | 31 → 29 | 1 → 1 | 0 → 0 |
| Serie A | Napoli | 31 → 32 | 6 → 5 | 0 → 0 |
| La Liga | Atlético de Madrid | 25 → 29 | 2 → 2 | 1 → 4 |
| La Liga | Elche CF | 29 → 30 | 3 → 3 | 0 → 0 |
| Premier League | Liverpool | 30 → 35 | 2 → 3 | 0 → 0 |
| Segunda División | CD Leganés | 27 → 29 | 0 → 0 | 0 → 0 |

Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth or guarantees of availability. Missing injury data is not fitness clearance; no player-level identifiers, names or free-text descriptions are emitted. No canonical ingestion, training or prediction use is enabled.
