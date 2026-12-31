# Phase B weight-variant sensitivity

Chronological evaluation cut (median predicted kickoff): `2026-03-21 15:00:00+00`.

Method: same component margins, reduced-basis normalisation and evaluation split as `phase_b_backtest`; evaluated by the production evaluator. Baseline = early-season class frequencies, Laplace-smoothed.

| config | matches | accuracy | brier | log_loss | ECE | baseline brier | skill |
|---|---|---|---|---|---|---|---|
| openfooty-original-model-weights-v1 | 1128 | 0.3706 | 0.7383 | 1.2385 | 0.1522 | 0.6453 | -0.1442 |
| openfooty-reweighted-v1b | 1128 | 0.4672 | 0.6331 | 1.0541 | 0.0726 | 0.6453 | 0.0188 |
| openfooty-tactical-slash | 1128 | 0.4495 | 0.6458 | 1.0752 | 0.0815 | 0.6453 | -0.0008 |
| openfooty-signal-weighted | 1128 | 0.4450 | 0.6551 | 1.0933 | 0.0881 | 0.6453 | -0.0153 |
| openfooty-venue-boost | 1128 | 0.4610 | 0.6387 | 1.0636 | 0.0742 | 0.6453 | 0.0101 |

Interpretation: the frozen V1 scorer (30% tactical weight) shows negative skill against the class-frequency baseline. Removing the tactical weight and redistributing it turns the same rule-based features positive (small but consistent) and sharply reduces calibration error. These variants are benchmark evidence for a PROPOSED new model version; none is activated.
