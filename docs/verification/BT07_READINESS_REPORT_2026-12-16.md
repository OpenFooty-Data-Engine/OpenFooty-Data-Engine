# BT-07 readiness report — 2026-12-16

## Result

The readiness report is published at
`diagnostics/prediction_readiness_4ec5d61ee5926f31.json`.

- Report SHA-256: `4ec5d61ee5926f31467305993a2767324ab014318d14ca5e83dc2c9eb37ca309`
- Backtest competition: `de-bundesliga`
- Forward competitions: Bundesliga, Championship, Premier League, La Liga,
  Serie A, Serie B, Eredivisie, Primeira Liga and Conference League

## Backtest

| Season | Evaluable | Completed | Excluded | Both SOS complete | Temporal complete | Statistics rows |
|---|---:|---:|---:|---:|---:|---:|
| 2025/26 | 216 | 306 | 90 | 118 | 216 | 0 |
| 2026/27 | 25 | 33 | 8 | 20 | 25 | 0 |

## Forward

| Measure | Result |
|---|---:|
| Fixtures in horizon | 97 |
| Ready packages | 0 |
| Blocked packages | 97 |

Every forward fixture is blocked. The main reasons are:

- canonical fixture identities are unresolved for all 97;
- schedule evidence is unconfirmed for all 97;
- 89 fail the ten-match history minimum;
- 18 are already completed and 2 have an unknown lifecycle;
- 16 have a team-name ambiguity.

## Gaps

- Identity blocked competitions: all nine listed forward competitions.
- History limited competitions: all nine listed forward competitions.
- Statistics missing: yes. The backtest corpus has zero statistics rows.

## Boundary

No model predictions exist. The report does not publish accuracy, Brier score,
log loss or calibration as model results.
