# Chronological 1X2 prediction evaluation

This module evaluates stored predictions only. It does not generate predictions, fit or refit a model, adjust calibration, emit training rows, or change model weights.

## Required prediction evidence

Each prediction must identify one exact fixture and contain:
- prediction and feature-record timestamps, both strictly before kickoff
- feature-record generation timestamp must be no later than prediction creation timestamp
- a content-addressed feature-record SHA-256
- feature_record_prediction_ready=true and prediction_ready=true
- one model version and one weight-config ID for the evaluation
- home/draw/away probabilities in [0, 1] that sum to 1
- a completed result with home/away goals, observation timestamp, source ID, source URL and SHA-256

The final result must be observed at or after kickoff and no later than the evaluation as-of timestamp. Invalid or missing records fail the evaluation; they are not silently dropped.

## Chronological holdout

The evaluation period is the half-open kickoff interval [start, end). Baseline results must have both kickoff and result-observed timestamps strictly before evaluation start. No random split is used.

The baseline is the historical class-frequency distribution from those earlier results, with Laplace add-one smoothing (alpha=1) across home, draw and away.

## Metrics

- **Accuracy:** fraction of stored predictions whose maximum-probability class matches the final outcome. Ties use the fixed order home, draw, away.
- **Multiclass Brier score:** mean over fixtures of the sum of squared errors across home/draw/away. The documented range is 0 to 2; lower is better.
- **Log loss:** negative log probability assigned to the actual class. A probability floor of 1e-15 is applied only to keep JSON output finite; the count of zero-probability actual outcomes is reported.
- **Calibration:** one-vs-rest reliability bins for each outcome, using equal-width probability bins. Expected calibration error is weighted over all fixture-class probability pairs.
- **Brier skill score:** 1 - (model Brier / baseline Brier). Positive values indicate improvement over the historical class-frequency baseline.

Results are also grouped by competition and season. Reliability bins include their sample counts; no quality threshold is inferred from a small sample.

## Current project boundary

The unified feature-record assembler currently keeps prediction_ready=false, and no production prediction ledger has been qualified. This evaluator is therefore a ready-to-use acceptance component, not evidence that the model has achieved any accuracy or calibration level.
