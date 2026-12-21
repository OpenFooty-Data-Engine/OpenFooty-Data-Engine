# Tactical coverage (PR-04)

- Forward fixtures: 73
- Ready packages: 42
- Blocked packages: 31
- Distinct teams: 108
- Teams with at least 3 statistics-bearing matches: 107

Provisional eligibility and metric completeness are separate measurements. A statistics-bearing match is not necessarily complete for any tactical group.

## By competition

| Competition | Fixtures | Ready | Blocked | Teams | Provisional | Defensive | Playing | Attacking | Compatibility |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `de-bundesliga` | 8 | 4 | 4 | 16 | 15 | 0 | 0 | 0 | 0 |
| `eng-championship` | 11 | 6 | 5 | 12 | 12 | 1 | 2 | 2 | 0 |
| `eng-pl` | 10 | 5 | 5 | 14 | 14 | 0 | 0 | 0 | 0 |
| `es-laliga` | 10 | 6 | 4 | 14 | 14 | 0 | 0 | 0 | 0 |
| `it-serie-a` | 8 | 8 | 0 | 16 | 16 | 10 | 14 | 14 | 0 |
| `it-serie-b` | 9 | 5 | 4 | 10 | 10 | 0 | 0 | 0 | 0 |
| `nl-eredivisie` | 8 | 5 | 3 | 12 | 12 | 2 | 3 | 3 | 0 |
| `pt-primeira-liga` | 9 | 3 | 6 | 14 | 14 | 0 | 0 | 0 | 0 |

## Metric groups

| Group | Required metrics |
|---|---|
| `defensive_structure` | `tackles`, `interceptions`, `clearances` |
| `playing_style` | `passes`, `possession` |
| `attacking_approach` | `shots`, `shots_on_target`, `expected_goals` |
| `tactical_compatibility` | `formation`, `tactical_interaction` |

No model prediction exists. No accuracy, Brier score, log loss or calibration is reported.
