# Prediction readiness (BT-07)

- Backtest competition: `de-bundesliga`
- Forward competitions: `de-bundesliga`, `eng-championship`, `eng-pl`, `es-laliga`, `it-serie-a`, `it-serie-b`, `nl-eredivisie`, `pt-primeira-liga`, `uefa-conference-league`
- Backtest corpus: `d1fe488f49608d09680f1afd03f2014cabf1ac7484916eeaf7aaeb3fd6234cae`
- Forward status: `BLOCKED`
- Forward run date: `2026-12-16`

## Backtest

| Season | Evaluable | Completed | Excluded | Both SOS complete | Temporal complete | Statistics rows |
|---|---:|---:|---:|---:|---:|---:|
| de-bundesliga:2025-26 | 216 | 306 | 90 | 118 | 216 | 0 |
| de-bundesliga:2026-27 | 25 | 33 | 8 | 20 | 25 | 0 |

## Forward

- Fixtures in horizon: 97
- Ready packages: 0
- Blocked packages: 97

| Reason | Count |
|---|---:|
| `FIXTURE_IDENTITY_UNRESOLVED` | 97 |
| `INSUFFICIENT_HISTORY` | 89 |
| `LIFECYCLE_NOT_ELIGIBLE:completed` | 18 |
| `LIFECYCLE_NOT_ELIGIBLE:unknown` | 2 |
| `SCHEDULE_UNCONFIRMED` | 97 |
| `TEAM_NAME_NOT_UNIQUE` | 16 |

## Gaps

- Identity blocked competitions: de-bundesliga, eng-championship, eng-pl, es-laliga, it-serie-a, it-serie-b, nl-eredivisie, pt-primeira-liga, uefa-conference-league
- History limited competitions: de-bundesliga, eng-championship, eng-pl, es-laliga, it-serie-a, it-serie-b, nl-eredivisie, pt-primeira-liga, uefa-conference-league
- Statistics missing: True

No model predictions exist. No accuracy, Brier score, log loss or calibration is reported.
