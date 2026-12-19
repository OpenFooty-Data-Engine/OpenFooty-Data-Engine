# BT-07 readiness report — 2026-12-16

## Result

The readiness report is published at
`diagnostics/prediction_readiness_52cd210ee681b149.json`.

- Report SHA-256: `52cd210ee681b149bab9add1402a292a6a8eb34bb144fb8e73e02dd00628d770`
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
| Forward candidates | 79 |
| Ready packages | 0 |
| Blocked packages | 79 |

Every forward fixture is blocked. The main reasons are:

- canonical fixture identities are unresolved for all 79;
- schedule evidence is unconfirmed for all 79;
- 73 fail the ten-match history minimum;
- 2 have an unknown lifecycle;
- 1 has a team-name ambiguity.

Eighteen already-completed fixtures in the source-date window are counted as
excluded by status, not as forward candidates.

## Gaps

- Identity blocked competitions: all nine listed forward competitions.
- History limited competitions: all nine listed forward competitions.
- Statistics missing: yes. The backtest corpus has zero statistics rows.

## Boundary

No model predictions exist. The report does not publish accuracy, Brier score,
log loss or calibration as model results.
