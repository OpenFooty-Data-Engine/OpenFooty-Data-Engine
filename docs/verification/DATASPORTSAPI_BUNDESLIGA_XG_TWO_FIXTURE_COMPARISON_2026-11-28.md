# DataSportsAPI expectedGoals vs Bundesliga xGoals — two-fixture comparison (28 November 2026)

## Decision

**Not comparable without model-definition evidence.** The two fixtures below show different numeric values between DataSportsAPI expectedGoals and the official Bundesliga xGoals metric. This is a model-method comparison, not an adjudicated provider error.

## Fixture comparisons

| Fixture | DataSportsAPI expectedGoals | Official Bundesliga xGoals | Provider minus official |
|---|---:|---:|---:|
| FC Schalke 04 0–0 VfB Stuttgart (21 Nov) | 1.83–2.46 | 1.45–1.42 | +0.38 / +1.04 |
| Werder Bremen 3–3 Borussia Mönchengladbach (27 Nov) | 1.47–2.71 | 2.52–3.09 | −1.05 / −0.38 |

### Evidence — Schalke vs Stuttgart

- Official Bundesliga match report: https://www.bundesliga.com/en/bundesliga/news/schalke-vfb-stuttgart-match-report-highlights-matchday-10-40089, published 21 November 2026.
- DataSportsAPI fixture: 236438; raw file raw/fixture_statistics_236438.raw; SHA-256 ae352710e1886908424daf65cbaf22c4eb67d906c93c5cd436381e31dbfdf191.
- Source qualification artifact: run 45956895120, artifact 15178948035.

### Evidence — Werder Bremen vs Borussia Mönchengladbach

- Official Bundesliga match report: https://www.bundesliga.com/en/bundesliga/news/werder-bremen-borussia-monchengladbach-match-report-highlights-matchday-11-40169, published 27 November 2026. The report publishes official xGoals of Werder Bremen 2.52 and Borussia Mönchengladbach 3.09.
- DataSportsAPI fixture: 236287; raw file raw/fixture_statistics_236287.raw; SHA-256 709522b6717b3eec9d6ecfbac5a9c8039636689c36315c5671851797443f71b5.
- DataSportsAPI statistics snapshot: run 46112318603, artifact 15250780488, artifact SHA-256 0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf.

## Interpretation

Expected goals is model-derived. The provider's xG methodology, upstream model and equivalence to Bundesliga's xGoals model are not established. Differences in these two fixtures therefore cannot be treated as direct accuracy conflicts or used to rank the provider. Do not merge or average these values as if they were standardized.

## Controls

- Preserve both source-native metric labels and values.
- No correction or overwrite of either source.
- No cross-provider xG feature activation, training or prediction use.
- No change to model weights.
