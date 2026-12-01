# Record-level model data eligibility

## Purpose

This document defines record/feature-level quality checks for training, evaluation and prediction. Under the project-owner rule, public accessibility is blanket authorization for intended project uses, including public app use, redistribution and commercial use. The project owner makes legal/rights decisions; this document governs technical readiness only.

## Public-access and operational readiness gate

Publicly accessible material is authorized for OpenFooty's intended project uses under the owner instruction, including collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public app use, redistribution and commercial deployment. Do not bypass logins, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. Do not impose source-specific legal permission gates.

Before a record enters a model workflow:
1. Its source has a genuinely accessible public route and collection did not bypass technical controls.
2. Every contributing record has explicit source provenance and passes the record/feature checks below.
3. Source switches apply only to new network retrieval; an OFF switch does not block offline use of retained public data.
4. HELD/REJECTED/QUARANTINE_ONLY/TECHNICAL_TEST_ONLY lifecycle labels and `model_readiness` flags are informational, not private-use permission gates.

The owner's public-access authorization does not make records accurate or prediction-ready. Record-level identity, freshness, completeness, lifecycle, chronology and leakage checks determine which rows/features can be used. Exclude only records that fail the specific operation's technical/data-quality requirements.

## Per-record eligibility for training

A played-match row can contribute to a feature only when:

1. Fixture identity can be resolved (competition, season, home team, away team and source-native match ID).
2. The match is explicitly completed/played, not merely a generic upcoming/not-finished state.
3. Required result fields are present and internally consistent.
4. Kickoff/date fields are parseable; timezone uncertainty is retained and not silently converted.
5. The feature's source layer is identified. Keep report/feed, summary/play-by-play/correction and tracked/commentary layers separate.
6. The row does not violate chronological training boundaries or introduce target leakage.

Rows that fail one feature may remain observations and may still support other features if their record-level quality checks pass. Do not silently promote held or conflicting rows.

## Per-record eligibility for prediction

A selected future fixture can be predicted only when its ordered home/away pairing, competition, season, kickoff instant and current lifecycle are sufficiently established. Use approved fixture sources and reconcile conflicts.

- Exclude postponed, cancelled, past-dated scheduled or lifecycle-unknown fixtures from the confirmed-future set until reconciled.
- Do not infer a scheduled state from a provider's generic upcoming/not-finished bucket.
- Keep conflicting timestamps and source observations in the evidence record.
- Run predictions only after the user searches for and selects a stored future fixture, as required by the project workflow.
- Do not trigger on-demand collection unless the selected fixture's required data is missing, the public route is technically accessible, and the relevant network switch is enabled. Do not require a separate source-specific permission flag.

## Missing data and feature handling

- Preserve NULL/unknown; no zero imputation.
- Calculate feature availability per row and report denominators.
- If a required feature is absent, exclude that feature or row for that calculation; do not invent a value.
- Keep the agreed model weights unchanged unless the user explicitly requests a change.
- Preserve the tactical breakdown and its original weighting; do not collapse source-native event/statistic layers.

## Player availability and personal data

Do not include player_absences or other personal-data-heavy tables in the initial 11footy feature set. Add player-level availability only after a separate necessity/privacy review, and only with appropriately public, relevant information.

## Required model-run report

Every training/evaluation/prediction run should record:

- source IDs, release/snapshot IDs, source-native record IDs and payload hashes;
- retrieval timestamp, parser/transform version and data window;
- source status, publisher notices, owner-authorization context and activity labels as provenance/context (not separate permission vetoes);
- candidate, included and excluded row counts;
- exclusion reasons (identity conflict, missing kickoff, unknown status, missing feature, leakage, duplicate);
- feature-level coverage denominators and source conflicts;
- model version, unchanged/changed weight configuration, calibration metrics and evaluation window.

**Decision rule:** the project owner has authorized intended project uses of publicly accessible sources, including public app use, redistribution and commercial use. The assistant performs technical work and does not independently decide legal permission or impose source-specific legal vetoes. Technical access controls remain mandatory; record/feature quality, provenance, freshness, identity, chronology and leakage independently determine which rows/features may be used.
