# Model-feature readiness review — 30 November 2026

**Decision: NOT PREDICTION READY.** Weighted scoring, training and prediction remain disabled.

This is an offline review of retained reports and current feature contracts. It is not a new prediction run, a model-performance evaluation or a request for fresh provider data.

## Model contract — unchanged

| Component | Weight |
|---|---:|
| Recent form | 20% |
| Goals scored | 10% |
| Goals conceded | 10% |
| Home/away | 10% |
| Strength of schedule | 15% |
| Player availability | 5% |
| Tactical analysis | 30% |
| Playing style / defensive structure / attacking approach / tactical compatibility | 6% / 7% / 7% / 10% |

The history window remains exactly ten completed matches: latest five weighted 60%, preceding five weighted 40%. Missing components are not imputed and remaining weights are not renormalized.

## Component readiness

| Component | Implementation/evidence state | Production readiness |
|---|---|---|
| Recent form, goals for/against, home/away | Temporal feature builder exists; exact pre-kickoff ten-match rules are specified and tested | Not ready until fixture identity, lifecycle, freshness and provenance gates pass |
| Strength of schedule | Calculation and strict v1 contract implemented | Not ready; as-of standings and canonical identity evidence remain incomplete |
| Player availability | FPL and DataSportsAPI observations retained | Not ready; no validated player-to-team impact score |
| Playing style, defensive structure, attacking approach | Historical tactical feature builder exists | Partial; archive ends 8 November and is one competition with unresolved upstream lineage |
| Tactical compatibility | Candidate interaction formula tested offline | Not approved; evidence does not establish stable incremental value |

## Retained evidence status

### Layer 6 — standings and team performance

- 42 same-date official rows: 42 exact, zero conflicts.
- 52-row official expansion: 49 direct exact and three later adjudicated.
- Additional evidence sets remain separately scoped: 18 SPFL/Saudi rows, 20 Europa League rows / 180 fields, and 20 Premier League rows / 80 fields.
- Layer 6 remains partial because per-record lineage, tie-break metadata, deductions, postponed-match semantics and source as-of timestamps are incomplete.

Source: `data/verification/layer6_standings_validation_update_2026-11-29.json`.

### Layer 7 — match statistics

- 11 completed fixtures across nine competitions.
- 17 observed metric families.
- 75 comparison records: 63 exact, four rounded, eight conflicts.
- 145 scalar values: 124 exact, eight rounded, 13 conflicts.
- xG remains excluded where methodology equivalence is not established. Ratio, period and metric-definition gaps remain.

Source: `data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json`.

### Layer 8 — player availability

FPL:
- Four archived snapshots; 674 players across 20 Premier League teams.
- 277/674 missing news timestamps and next-round chance values; 280/674 missing current-round chance values.
- Nine of 20 teams had latest available news older than seven days at the 29 November retrieval.
- 97 records changed between the two adjacent snapshots reviewed; changes are provider feed observations, not proof of fitness, selection or impact.

DataSportsAPI:
- Four fixtures across four competitions; 118 squad records.
- 17 records had an injury object; 101 did not. Null injury objects remain unknown.
- Zero suspension entries does not establish suspension completeness.

Layer 8 remains partial; no player-impact score is validated.

Sources: `docs/verification/FPL_AVAILABILITY_2026-11-29_TECHNICAL_AUDIT.md` and `data/verification/layer8_prematch_availability_aggregate_2026-11-29.json`.

## Tactical compatibility — not approved

The candidate formula used 280 training matches and 72 holdout matches. The form-plus-interaction MAE was 1.324 versus 1.353 for the form-only baseline, but the paired 95% bootstrap interval for the MAE change was −0.086 to +0.030 and includes zero. The experiment used one competition and one source, whose upstream per-record lineage remains unresolved.

No compatibility score was generated; the 10% component remains null/not-ready.

Source: `data/verification/tactical_compatibility_validation_2026-11-27.json`.

## Unified feature and model state

- Weighted scoring is not implemented/enabled.
- No prediction score or probabilities are emitted.
- Training and prediction remain disabled.
- The original weights and ten-match 60/40 history policy are unchanged.
- No missing-value imputation or missing-component weight renormalization is allowed.

## Next gates

1. Complete competition, season and team identity review before cross-provider feature joins.
2. Obtain fresh current-season completed-match history with exact kickoff, explicit final lifecycle, provenance and hashes.
3. Complete standings as-of, tie-break, deductions and postponed-match validation.
4. Expand official match-statistics field validation and retain unresolved metric conflicts.
5. Continue natural FPL snapshots and validate freshness and player-role impact; preserve unknowns.
6. Repeat tactical compatibility validation only with broader multi-competition, multi-source chronological evidence.
7. Connect feature completeness and provenance to the app-facing contract without enabling weighted scoring until all components are ready.

Machine-readable report: `diagnostics/model_feature_readiness_review_2026-11-30.json`.
