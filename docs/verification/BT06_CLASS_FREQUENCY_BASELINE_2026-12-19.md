# BT-06 class-frequency baseline — Bundesliga

## Result

The baseline report is published at
`diagnostics/class_frequency_baseline_20ea0fe05f6faaad.json`.

| Season | Baseline source | Training matches | Holdout fixtures | Status |
|---|---|---:|---:|---|
| `de-bundesliga:2025-26` | 2025/26 before holdout | 90 | 216 | `REFERENCE_ONLY` |
| `de-bundesliga:2026-27` | 2025/26 | 306 | 25 | `REFERENCE_ONLY` |

## Probabilities

Laplace add-one smoothing, exactly as `evaluation.py` defines it:

| Season | Home | Draw | Away |
|---|---:|---:|---:|
| `de-bundesliga:2025-26` | 0.451613 | 0.204301 | 0.344086 |
| `de-bundesliga:2026-27` | 0.436893 | 0.245954 | 0.317152 |

The 2025/26 baseline uses 90 earlier 2025/26 results. It does not evaluate from
matchday 1 against an empty baseline. The 2026/27 baseline uses all 306
completed 2025/26 results.

## Holdout class counts

| Season | Home win | Draw | Away win |
|---|---:|---:|---:|
| `de-bundesliga:2025-26` | 93 | 57 | 66 |
| `de-bundesliga:2026-27` | 15 | 4 | 6 |

## Coverage denominators

| Season | Completed | Included | Excluded | Statistics rows | Both SOS complete |
|---|---:|---:|---:|---:|---:|
| `de-bundesliga:2025-26` | 306 | 216 | 90 | 0 | 118 |
| `de-bundesliga:2026-27` | 33 | 25 | 8 | 0 | 20 |

## What is not reported

- No model predictions exist.
- No accuracy, Brier score, log loss or calibration is reported.
- No model was fit, refit or tuned.
- The class-frequency baseline is a reference point, not evidence of model
  skill.

`model_predictions` is `NO_MODEL_PREDICTIONS`; `model_metrics` is `null`;
`model_skill_claim` is `false`.

## Reproduction

```bash
openfooty class-frequency-baseline \
  --corpus diagnostics/backtest_corpus_18b68133cd48d674.json \
  --data-dir data/processed \
  --output diagnostics \
  --generated-at-utc 2026-12-19T13:00:00Z
```
