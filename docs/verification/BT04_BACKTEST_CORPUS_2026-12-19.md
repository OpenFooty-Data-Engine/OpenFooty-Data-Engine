# BT-04 T-7 backtest corpus — Bundesliga

## Result

The corpus is built from completed 2025/26 and 2026/27 Bundesliga fixtures with
approved identity links and a final result. Every completed fixture is either
included or excluded with a reason.

| Season | Completed | Included | Excluded | Reconciles |
|---|---:|---:|---:|---|
| `de-bundesliga:2025-26` | 306 | 216 | 90 | Yes |
| `de-bundesliga:2026-27` | 33 | 25 | 8 | Yes |
| **Total** | **339** | **241** | **98** | **Yes** |

The included count matches the BT-01 evaluable universe: 216 plus 25.

## Corpus

- Report: `diagnostics/backtest_corpus_18b68133cd48d674.json`
- Rows: `diagnostics/backtest_corpus_18b68133cd48d674.jsonl`
- Exclusions: `diagnostics/backtest_corpus_18b68133cd48d674_exclusions.json`
- Corpus SHA-256: `18b68133cd48d67421ab60698304524075cb12f562c23a506557d59e50f4aa66`
- Horizon: seven days before kickoff
- Availability policy: `availability-reconstruction-v1`
- Temporal feature version: `pre-match-team-features-v1`
- Strength-of-schedule version: `opponent-strength-asof-v2`

Each row carries:

- `as_of_utc` and `horizon_days`;
- the reconstructed history basis and policy version;
- the target's evaluation-as-of basis and original raw retrieval timestamp;
- final score, result label and result provenance;
- temporal and strength-of-schedule features;
- coverage counts and flags;
- a content hash.

## Exclusions

| Reason | Count |
|---|---:|
| `history_empty` | 10 |
| `insufficient_history:home` | 84 |
| `insufficient_history:away` | 84 |

The first ten 2025/26 fixtures have no prior in-scope history. The remaining
exclusions have fewer than ten prior completed matches for at least one team.
The 2026/27 exclusions are promoted or low-history teams.

## Availability treatment

History rows use `reconstructed_kickoff_plus_lag` at three hours after kickoff.
The target fixture is treated as known at `as_of_utc`; the raw collection
timestamp is retained as `target_original_retrieved_at_utc`. The target basis is
recorded as `evaluation_as_of`. This is a declared backtest convention, not a
claim that the raw archive was collected before kickoff.

## Coverage limits

- Match statistics rows: 0. Every row carries `NO_MATCH_STATISTICS`.
- Strength of schedule is complete for both teams in 138 of 241 rows. The
  remaining rows retain the temporal features but carry an explicit incomplete
  SOS flag; no partial SOS value is invented.
- This corpus does not include tactical, player-availability or lineup
  features.
- This is not a model fit, probability, or model-skill claim.

## Reproduction

```bash
openfooty build-backtest-corpus \
  --data-dir data/processed \
  --output diagnostics \
  --generated-at-utc 2026-12-19T12:00:00Z
```

Tests:

```bash
PYTHONPATH=src python -m pytest -q tests/test_backtest_corpus.py
```

The full suite remains `2387 passed, 1 skipped, 93 subtests passed`.
