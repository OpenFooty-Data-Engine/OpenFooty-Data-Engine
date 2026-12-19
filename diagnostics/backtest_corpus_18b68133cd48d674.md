# T-7 backtest corpus (BT-04)

- Status: `BUILT`
- Competition: `de-bundesliga`
- Seasons: `de-bundesliga:2025-26`, `de-bundesliga:2026-27`
- Horizon: 7 days
- Corpus SHA-256: `18b68133cd48d67421ab60698304524075cb12f562c23a506557d59e50f4aa66`

| Season | Completed | Included | Excluded | Reconciles |
|---|---:|---:|---:|---|
| de-bundesliga:2025-26 | 306 | 216 | 90 | True |
| de-bundesliga:2026-27 | 33 | 25 | 8 | True |

| Exclusion reason | Count |
|---|---:|
| `history_empty` | 10 |
| `insufficient_history:away` | 84 |
| `insufficient_history:home` | 84 |

History availability is reconstructed at kickoff plus three hours under `availability-reconstruction-v1`. The target fixture is treated as known at the forecast time; the raw collection timestamp is retained separately.

This is a corpus, not a model fit, probability, or model-skill claim.
