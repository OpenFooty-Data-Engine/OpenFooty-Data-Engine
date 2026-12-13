# Bundesliga xG model-definition comparison — 27 November 2026

## Result

**Not comparable without model-definition evidence.** For Schalke 0–0 Stuttgart:

| Source | Metric label | Schalke | Stuttgart |
|---|---|---:|---:|
| Official Bundesliga match report | xGoals | 1.45 | 1.42 |
| DataSportsAPI raw response | expectedGoals | 1.83 | 2.46 |
| Provider minus official | — | +0.38 | +1.04 |

Official source: [Bundesliga match report](https://www.bundesliga.com/en/bundesliga/news/schalke-vfb-stuttgart-match-report-highlights-matchday-10-40089).

Provider raw source: event `236438`, file `raw/fixture_statistics_236438.raw`, SHA-256 `ae352710e1886908424daf65cbaf22c4eb67d906c93c5cd436381e31dbfdf191`, retrieved 27 November 2026 at 07:13:05 UTC.

## Interpretation

The values differ, but this alone does not establish a provider data error. Expected goals is model-derived; the provider's methodology and its equivalence to Bundesliga's xGoals model have not been established. Do not treat the two values as standardized or combine them across sources. Preserve both observations and mark cross-provider xG comparability unresolved.

No raw source value is corrected or overwritten. This is not an official accuracy pass, provider-independence proof, or prediction-readiness decision.
