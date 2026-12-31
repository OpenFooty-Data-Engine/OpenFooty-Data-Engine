# Proposal: model version V1-B (tactical-reweighted composite)

**Status:** PROPOSED — benchmark evidence only. **Not activated, not DECIDED.**
**Date:** 2026-12-31
**Author:** delegated agent under project owner; recorded here so the owner can
confirm, amend or reject at release review.
**Evidence:** DB-native Phase B backtest, strict 95% basis cohort, 2025-26
holdout (n=1128), production producers / scorer / evaluator. See
`diagnostics/phase_b_weight_variants_2026-12-31.md` and the reproducible runner
`src/openfooty/phase_b_weight_variants.py`.

## Why this exists

The committed Phase B report (`diagnostics/phase_b_report.md`) shows the frozen
V1 scorer (tactical_analysis at 30% weight) has **negative skill** against the
class-frequency baseline (Brier 0.7383 vs 0.6453, skill −0.1442) and is poorly
calibrated (ECE 0.152). The component diagnosis attributes the drag almost
entirely to `tactical_analysis` (directional agreement 0.477, the worst
component) and names "re-estimate the frozen tactical weighting" as a required
follow-on. This proposal is that follow-on.

## Proposed weight config `openfooty-reweighted-v1b`

`tactical_analysis` is set to 0 and its 30% is redistributed proportionally
over the remaining six components (same definitions, same feature producers):

| component | V1 (frozen) | V1-B (proposed) |
|---|---|---|
| recent_form | 20 | 29 |
| goals_scored | 10 | 14 |
| goals_conceded | 10 | 14 |
| home_away (venue) | 10 | 14 |
| strength_of_schedule | 15 | 21 |
| player_availability | 5 | 8 |
| tactical_analysis | 30 | 0 |

No imputation, no venue relaxation, no feature change. The availability
component stays on the D3 three-branch rule.

## Results on the strict Phase B holdout (n=1128)

| config | brier | log_loss | ECE | baseline brier | skill |
|---|---|---|---|---|---|
| openfooty-original-model-weights-v1 (frozen) | 0.7383 | 1.2385 | 0.1522 | 0.6453 | −0.1442 |
| **openfooty-reweighted-v1b** | **0.6331** | **1.0541** | **0.0726** | 0.6453 | **+0.0188** |
| openfooty-tactical-slash | 0.6458 | 1.0752 | 0.0815 | 0.6453 | −0.0008 |
| openfooty-signal-weighted | 0.6551 | 1.0933 | 0.0881 | 0.6453 | −0.0153 |
| openfooty-venue-boost | 0.6387 | 1.0636 | 0.0742 | 0.6453 | +0.0101 |

Frozen numbers reproduced exactly after the runner weight-forwarding fix
(n=1128, skill −0.1442), confirming the change is behavior-preserving for the
frozen config.

## Decision being proposed

1. **V1 stays frozen and unactivated** (unchanged; negative skill).
2. **V1-B is recorded as the benchmark candidate** that clears the baseline on
   the single available season. It is NOT a champion and does not change any
   production config or data.
3. **Before any future activation**: (a) fit and freeze per-stage
   ordered-logistic probability mappings (decision-register D8/D9) on pre-cut
   V1-B component-difference rows (D10 leakage rule); (b) re-validate across
   more seasons/competitions as data accumulates; (c) a named release owner
   performs the promotion review under `football-model-governance-v1`. Code
   promotion is never automatic (`promotion_authorized` is always false).

## Scope guard rails

No frozen file, policy flag, database table, or production inference was
changed to produce this proposal. The new `src/openfooty/phase_b_weight_variants.py`
module and this proposal are evidence plus a reproducible diagnostic; the only
source change is the runner fix that makes `score_prediction` honour the weight
config `_build_predictions` already loaded.