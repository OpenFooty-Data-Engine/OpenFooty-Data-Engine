# T-7 backtest corpus (BT-04)

- Status: `BUILT`
- Competition: `de-bundesliga`
- Seasons: `de-bundesliga:2025-26`, `de-bundesliga:2026-27`
- Horizon: 1 days
- Corpus SHA-256: `11a7bf6c297d5506835307faef6fa350779b590f314d40c7a9bddd4c31e5174d`

| Season | Completed | Included | Excluded | Reconciles |
|---|---:|---:|---:|---|
| de-bundesliga:2025-26 | 306 | 216 | 90 | True |
| de-bundesliga:2026-27 | 33 | 25 | 8 | True |

| Exclusion reason | Count |
|---|---:|
| `history_empty` | 7 |
| `insufficient_history:away` | 87 |
| `insufficient_history:home` | 87 |

History availability is reconstructed at kickoff plus three hours under `availability-reconstruction-v1`. The target fixture is treated as known at the forecast time; the raw collection timestamp is retained separately.

This is a corpus, not a model fit, probability, or model-skill claim.
