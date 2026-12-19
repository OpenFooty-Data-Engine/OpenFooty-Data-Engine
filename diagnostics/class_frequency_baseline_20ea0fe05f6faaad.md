# Class-frequency baseline (BT-06)

- Status: `REPORTED`
- Competition: `de-bundesliga`
- Method: `laplace_add_one_historical_class_frequency` (Laplace alpha 1.0)
- Model predictions: `NO_MODEL_PREDICTIONS`
- Model skill claim: `False`
- Corpus SHA-256: `18b68133cd48d67421ab60698304524075cb12f562c23a506557d59e50f4aa66`

This is a reference point, not evidence that any prediction model has predictive skill.

| Season | Baseline season | Training matches | Holdout fixtures | Status |
|---|---|---:|---:|---|
| de-bundesliga:2025-26 | de-bundesliga:2025-26 | 90 | 216 | REFERENCE_ONLY |
| de-bundesliga:2026-27 | de-bundesliga:2025-26 | 306 | 25 | REFERENCE_ONLY |

## Baseline probabilities

- de-bundesliga:2025-26: home 0.451613, draw 0.204301, away 0.344086
- de-bundesliga:2026-27: home 0.436893, draw 0.245955, away 0.317152

## Coverage denominators

| Season | Completed | Included | Excluded | Stats rows | Both SOS complete |
|---|---:|---:|---:|---:|---:|
| de-bundesliga:2025-26 | 306 | 216 | 90 | 0 | 118 |
| de-bundesliga:2026-27 | 33 | 25 | 8 | 0 | 20 |

No accuracy, Brier score, log loss or calibration is reported. Those
metrics require stored model predictions, and none exist.
