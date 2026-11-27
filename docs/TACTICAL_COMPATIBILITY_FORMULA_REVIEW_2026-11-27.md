# Tactical compatibility formula validation — 27 November 2026

**Decision:** `NOT_VALIDATED_FOR_PRODUCTION_NO_SCORE_GENERATED`

## Source and scope

- Retained source: 11footy `11footy-2026-11-10` EPL release; no new network download was performed.
- Archive SHA-256: `1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f`.
- GitHub integrity artifact: [run #44360660655](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/44360660655), artifact `14453619765` (created 18 November). The retained archive retrieval timestamp is 24 November 2026 00:47:47 UTC, recorded by the later offline parser report; that parser run performed no new network retrieval.
- Two-season scope: 480 played matches (380 in 2025/26 and 100 in 2026/27), 960 feed-layer team-match-stat rows and 11,885 tracked shot rows.
- The current-season archive stops at 8 November 2026; upstream per-record lineage remains unresolved.

## Candidate formula v1

For each team, construct a profile from exactly its ten most recent completed matches strictly before the target kickoff. Weight the latest five-match mean 60% and the preceding five-match mean 40%.

Four directional attack-versus-defence interactions:

1. Shot accuracy × (1 − opponent blocked-shot rate)
2. Crosses per pass × (1 − opponent effective-clearance rate)
3. Possession × (1 − opponent effective-tackle rate)
4. Pass accuracy × (1 − opponent interceptions per opposing pass)

For each pair, calculate the home interaction minus the away interaction. Standardize each difference using 2025/26 training means and standard deviations, then take the equal-weight mean as the candidate compatibility index. No production score was emitted.

## Chronological validation

| Evaluation | MAE (goals) | RMSE (goals) | Sign accuracy |
|---|---:|---:|---:|
| Tactical interactions only | 1.356 | 1.675 | 38.9% |
| Recent-form-only baseline | 1.353 | 1.670 | 40.3% |
| Form plus tactical interactions | 1.324 | 1.655 | 41.7% |

- Training: 280 matches from 2025/26.
- Holdout: 72 matches from 2026/27; 28 were excluded because at least one side lacked a complete ten-match feature history. No imputation or window extension was used.
- Adding interactions reduced holdout MAE by about 0.029 goals, but the paired 95% bootstrap interval for the change was **−0.086 to +0.030**, which includes zero.
- The standardized equal-weight index had Pearson r = 0.220 (p = 0.063) and Spearman r = 0.195 (p = 0.101) against home goal difference.
- The cross-rate/clearance interaction was shrunk to zero by the training-only ridge model.

## Rejected shot-profile variant

A second exploratory version using xG per tracked shot, penalty-area shot share, open-play share and set-piece share produced only 37 holdout matches under the strict complete-case rule. Its interaction model underperformed the form-only baseline (MAE 1.320 vs 1.272; RMSE 1.662 vs 1.566; sign accuracy 18.9% vs 27.0%). It is rejected.

## Decision and next evidence

The candidate does **not** demonstrate stable incremental value. It remains a research hypothesis, not a validated compatibility formula. Keep the agreed tactical-compatibility component (10%) inactive/null; do not produce a score, alter weights, renormalize missing components, train or predict from it. Repeat only after broader multi-competition, multi-source chronological samples and a fresh current-season feature archive are available.

Machine-readable detail, including coefficients and provenance: `data/verification/tactical_compatibility_validation_2026-11-27.json.gz`.
