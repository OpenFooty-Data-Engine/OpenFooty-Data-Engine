# BT-08 horizon sensitivity — 2026-12-19

## Result

The T-1 corpus is separate from the T-7 corpus. Neither corpus was merged.

| Measure | T-7 | T-1 |
|---|---:|---:|
| Corpus SHA-256 | `d1fe488f49608d09...` | `11a7bf6c297d5506...` |
| Included fixtures | 241 | 241 |
| Excluded fixtures | 98 | 98 |
| Both SOS complete (2025/26) | 118 | 125 |
| Both SOS complete (2026/27) | 20 | 15 |
| Statistics rows | 0 | 0 |

- T-1 report: `diagnostics/backtest_corpus_11a7bf6c297d5506.json`
- T-1 corpus SHA-256: `11a7bf6c297d5506835307faef6fa350779b590f314d40c7a9bddd4c31e5174d`
- Horizon report: `diagnostics/horizon_sensitivity_6f871b9ec39f67f0.json`
- Horizon report SHA-256: `6f871b9ec39f67f0b56b18a79b9ce3a3f2252b110bc28ab05841e375b18c8a3b`

## Comparison

- Shared fixtures: 241
- Rows whose content hash changed between horizons: 241
- T-7-only fixtures: 0
- T-1-only fixtures: 0

The row hash changes because every row records its own `as_of_utc` and
`horizon_days`. The corpora remain separate files with separate hashes.

The T-1 exclusion mix differs from T-7:

| Reason | T-7 | T-1 |
|---|---:|---:|
| `history_empty` | 10 | 7 |
| `insufficient_history:home` | 84 | 87 |
| `insufficient_history:away` | 84 | 87 |

## Boundary

No model prediction exists. The report does not publish accuracy, Brier score,
log loss or calibration as model results. The class-frequency baseline remains
the only reference point, and it is not a model-skill claim.

The T-1 corpus was generated with `generated_at_utc = 2026-12-19T12:00:00Z`,
after the retained result retrieval times. Generating it before those retrieval
times correctly fails closed with
`history_availability_rejected:reconstructed_at_utc must not precede original_retrieved_at_utc`.
