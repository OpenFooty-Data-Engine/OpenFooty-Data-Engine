# Record-level model data eligibility

## Purpose

This gate combines **source-level permission** with **record/feature-level data quality**. Public accessibility alone is not model permission and does not make a quarantine source prediction-ready.

## Source-level eligibility

The runtime enforces these requirements before training or prediction:

- Source status must be `COLLECTION_APPROVED` or `DOWNSTREAM_USE_APPROVED`.
- The matching `model_readiness.training` or `model_readiness.prediction` flag must be true after this gate passes.
- `QUARANTINE_ONLY`, `TECHNICAL_TEST_ONLY`, `HELD`, `REJECTED`, `DISCOVERED` and `ASSESSMENT_REQUIRED` sources are blocked from training and prediction by default.
- Canonical ingestion separately requires `DOWNSTREAM_USE_APPROVED`.
- A source retrieval switch being OFF does not by itself block offline use of already retained data, but it never overrides the model-readiness or canonical-ingestion gates.
- Explicit user restrictions override the general public-accessibility default. OpenFootAPI and SportsEvents24 are not eligible for training or prediction.

## Per-record eligibility for training

A played-match row can contribute to a feature only when:

1. The fixture identity can be resolved (competition, season, home team, away team and source-native match ID).
2. The match is explicitly completed/played, not merely `not finished=false` or an unknown state.
3. The result fields required by the feature are present and internally consistent.
4. Kickoff/date fields are parseable; timezone uncertainty is retained and not silently converted.
5. The feature's source layer is identified. Keep report/feed, summary/play-by-play/correction and tracked/commentary layers separate.
6. The row does not violate chronological training boundaries or introduce target leakage.

Rows that fail one feature may still be retained and used for other features only where the source-level permission gate allows it. Do not reject an entire approved source because some rows are incomplete.

## Per-record eligibility for prediction

A selected future fixture can be predicted only when its ordered home/away pairing, competition, season, kickoff instant and current lifecycle are sufficiently established. Use current fixture sources and reconcile conflicts. A source may still supply historical form, goals, strength-of-schedule or tactical features only if its source-level training/prediction gate is open.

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

**Decision rule:** both source-level permission and record/feature-level readiness must pass. A source lifecycle label or a green technical test is never a substitute for row-level validation.
