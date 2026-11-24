# Record-level model data eligibility

## Purpose

This document defines **record/feature-level data quality checks** for training and prediction. It is not a source permission gate. Under OpenFooty's current project rule, public accessibility grants blanket permission for private collection, analysis, training, evaluation and prediction. No source lifecycle label, source-level `model_readiness` flag or per-source operation allowlist blocks private use.

## Source-level permission

- Publicly accessible sources may be used privately regardless of `HELD`, `REJECTED`, `QUARANTINE_ONLY` or `TECHNICAL_TEST_ONLY` labels.
- Global/per-source ON/OFF switches control new network retrieval only; they do not block offline analysis of retained data.
- `model_readiness.training` and `model_readiness.prediction` remain in configuration for compatibility/reporting, but the runtime does not use them as permission gates.
- Public redistribution, resale, sublicensing and commercial release remain separate decisions and must respect applicable publisher terms.

## Per-record eligibility for training

A played-match row can contribute to a feature only when:
1. The fixture identity can be resolved (competition, season, home team, away team and source-native match ID).
2. The match is explicitly completed/played, not merely `not finished=false` or an unknown state.
3. The result fields required by the feature are present and internally consistent.
4. Kickoff/date fields are parseable; timezone uncertainty is retained and not silently converted.
5. The feature's source layer is identified. Keep report/feed, summary/play-by-play/correction and tracked/commentary layers separate.
6. The row does not violate chronological training boundaries or introduce target leakage.

Rows that fail one feature may still be retained and used for other features. Do not reject an entire source because some rows are incomplete.

## Per-record eligibility for prediction

A selected future fixture can be predicted only when its ordered home/away pairing, competition, season, kickoff instant and current lifecycle are sufficiently established. Use current fixture sources and reconcile conflicts. A source may still supply historical form, goals, strength-of-schedule or tactical features even when some of its future fixture rows are stale or ambiguous.

- Exclude postponed, cancelled, past-dated scheduled or lifecycle-unknown fixtures from the confirmed-future-fixture set until reconciled.
- Do not infer a scheduled state from a provider's generic upcoming/not-finished bucket.
- Keep all conflicting timestamps and source observations in the evidence record.
- Run predictions only after the user searches for and selects a stored future fixture, as required by the project workflow.

## Missing data and feature handling

- Preserve NULL/unknown; no zero imputation.
- Calculate feature availability per row and report denominators.
- If a required feature is absent, exclude that feature or row for that calculation; do not invent a value.
- Keep the agreed model weights unchanged unless the user explicitly requests a change.
- Preserve the tactical breakdown and its original weighting; do not collapse source-native event/statistic layers.

## Player availability and personal data

Do not include `player_absences` or other personal-data-heavy tables in the initial 11footy feature set. Add player-level availability only after a separate necessity/privacy review and only with appropriately public, relevant information.

## Required model-run report

Every training/evaluation/prediction run should record:
- source IDs, release/snapshot IDs, source-native record IDs and payload hashes;
- retrieval timestamp, parser/transform version and data window;
- candidate, included and excluded row counts;
- exclusion reasons (identity conflict, missing kickoff, unknown status, missing feature, leakage, duplicate);
- feature-level coverage denominators and any source conflicts;
- model version, unchanged/changed weight configuration, calibration metrics and evaluation window.

**Decision rule:** private use is permitted; data quality is decided per record and feature. A source lifecycle label is never a substitute for row-level validation.
