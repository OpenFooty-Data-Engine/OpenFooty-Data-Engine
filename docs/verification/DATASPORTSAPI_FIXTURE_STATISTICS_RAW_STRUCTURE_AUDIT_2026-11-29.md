# DataSportsAPI fixture-statistics raw-structure audit — 29 November 2026

## Decision

**One fixture provides a structural observation only. Layer 7 remains in progress.** This is not official metric validation and does not authorize canonical ingestion, feature activation, training or prediction.

## Collection outcome

| Measure | Result |
|---|---:|
| Fixtures selected from qualification snapshot | 12 |
| Requests attempted | 2 of 12 |
| HTTP 200 statistics responses | 1 |
| HTTP 429 responses | 1 |
| Fixtures with statistics | 1 |
| Raw statistic entries | 130 |
| Unique metric keys | 46 |
| Periods | 3 |
| Statistic groups | 7 |

Fixture: **VfL Osnabrück 0–1 Hannover 96**, 2. Bundesliga, provider fixture ID `1221779`, kickoff `2026-11-28T19:30:00Z`.

Workflow run [#46268854071](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46268854071), artifact `15313540665`. Artifact ZIP SHA-256: `199c350fd5cc6000fbf3bb27e3c1869bf0d4879aa026a272fbb6d48c2a57428f`.

## Raw-response integrity and quota

- Fixture `1221779`: HTTP 200, 24,127 bytes, SHA-256 `13ab1d7faa515717369cd41a4a2287969926345d872103c41d8efff294586ff9`.
- Fixture `236314`: HTTP 429, 179 bytes, SHA-256 `a0bb20781c9e01c2a499c0e420ec9f5e9c9abf85468415147346c9bc3ce30f20`. The provider returned `daily quota exceeded (100 requests per UTC day)`, with reset at `2026-11-30T00:00:00Z`.
- The collector's reviewed documentation/configuration recorded a 1,000-request daily quota, which conflicts with the observed 100/day error. The run stopped immediately; no retry was sent.

The next scheduled collector is configured for 04:30 UTC. Let that natural run execute after the quota reset; do not manually dispatch a retry.

## Structure observed

| Dimension | Count |
|---|---:|
| Statistic entries | 130 |
| Unique fields | 46 |
| `kind=value` | 111 |
| `kind=ratio` | 19 |
| `higher_is=better` | 108 |
| `higher_is=worse` | 21 |
| `higher_is` missing | 1 |
| Home/away values missing | 0 |
| Ratio entries with both denominators | 19/19 |
| Duplicate `(period, group, metric)` keys | 0 |

Periods: `all` 50 entries, `period1` 40, `period2` 40.

Groups: `matchOverview` 37, `shots` 24, `passes` 16, `duels` 15, `defending` 15, `attack` 13, `goalkeeping` 10.

The 46 observed metric keys are:

`accurateCrosses`, `accurateLongBalls`, `accuratePasses`, `accurateThroughBalls`, `aerialDuelsWon`, `averageRating`, `ballPossession`, `bigChances`, `bigChancesMissed`, `clearances`, `cornerKicks`, `dispossessed`, `diveSaves`, `duelsWonPercentage`, `expectedGoals`, `expectedGoalsOnTarget`, `finalThirdEntries`, `finalThirdPhaseStatistic`, `fouledFinalThird`, `fouls`, `freeKicks`, `goalKicks`, `goalsPrevented`, `groundDuelsWon`, `highClaims`, `injuries`, `interceptions`, `kilometersCoveredOutfieldPlayers`, `numberOfSprints`, `offsides`, `passes`, `punches`, `recoveries`, `saves`, `shotsBlocked`, `shotsInsideBox`, `shotsOffGoal`, `shotsOnGoal`, `shotsOutsideBox`, `successfulDribbles`, `tackles`, `tacklesWon`, `throwIns`, `totalShots`, `touchesInPenaltyArea`, `yellowCards`

## Interpretation controls

- Repeated keys across groups/periods are separate observations. The storage identity must include period, group and metric key. Do not sum a matchOverview value with the same metric in a detailed group.
- Preserve the provider's `all`, `period1` and `period2` labels; exact period boundaries and extra-time semantics are not yet verified.
- All 19 ratio observations include both home and away denominators in this sample. Do not aggregate them without metric-specific denominator definitions.
- The `injuries` field has no `higher_is` direction and is not evidence of pre-match player availability or fitness. Keep Layer 8 separate.
- `higher_is` is provider metadata, not a validated direction for model utility.
- No official match-statistics page was compared for this fixture; no field-definition equivalence or upstream lineage is established.

## Next work

1. Reconcile the documented 1,000/day quota with the observed 100/day error before increasing the request budget.
2. Compare the one returned fixture with an official match-statistics page before counting any metric as validated.
3. Continue retaining raw response hashes, period/group/kind, numerator/denominator and display values.
4. Do not activate features, train or predict from this sample.

Machine-readable report: `data/verification/datasportsapi_fixture_statistics_raw_structure_audit_2026-11-29.json`.
