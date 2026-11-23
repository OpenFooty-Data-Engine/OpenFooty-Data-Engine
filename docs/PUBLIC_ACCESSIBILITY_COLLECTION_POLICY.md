# Public accessibility and model-use policy

**Owner decision recorded:** 24 November 2026  
**Scope:** OpenFooty Data Engine source discovery, collection, retention, model development and prediction

## Governing project rule

For OpenFooty project operations, **public accessibility = blanket permission** to discover, technically assess, collect, retain, analyse, transform, use as model features, train models, evaluate models and generate predictions from publicly accessible football material.

This is the project owner's operating policy and supersedes earlier internal project rules that treated separate rights approval as a prerequisite for private model training or prediction. It is not a legal opinion, an upstream licence, or a claim that this internal decision changes third-party rights or applicable law.

## What this permission covers

Subject to the operational and data-quality gates below, publicly accessible football data may be used for:
- private research and retention;
- feature engineering and statistical analysis;
- model training, retraining and evaluation;
- back-testing and calibration;
- generating match predictions and probability estimates in OpenFooty.

No separate source-by-source rights approval is required by this project policy solely for those private model activities. A source's public accessibility does not, however, prove that its records are complete, accurate, current, independently sourced or suitable for a particular model feature.

## Activities that remain separate

This policy does not automatically approve public redistribution or republication of raw source data, selling or sublicensing raw datasets or feeds, public release of bulk source datasets or personal/player data, or claims that OpenFooty owns or independently verified upstream data. Those activities require a separate project decision. This distinction does not narrow the permission for private model training, evaluation or prediction described above.

## Mandatory technical-access boundaries

The blanket-accessibility rule does not authorise bypassing technical access controls. The engine must not bypass authentication, logins, subscriptions or paywalls; CAPTCHAs, anti-bot challenges, IP blocks or rate limits; private/internal endpoints or access methods that are not publicly exposed; or use credentials and paid entitlements that have not been explicitly supplied and authorised.

Use a public access path that is genuinely available without bypassing a control. Apply proportionate request intervals, caching, response limits and source-specific backoff. A 403, 429, CAPTCHA, IP block or access denial is a stop condition, not a challenge to evade.

## Data-quality and model-readiness gates

Permission to train or predict is not a declaration that a dataset is ready. Before a source, competition or field is admitted to a training or prediction run, the pipeline must enforce the checks in Model Data Readiness Gate, including source and competition identity, stable IDs and provenance; duplicate detection, conflicting observations and missingness; kickoff timestamps and timezone handling; freshness, season coverage and fixture lifecycle uncertainty; no fabricated or silently imputed values; leakage-safe feature construction using only information available before kickoff; chronological validation, calibration and performance monitoring.

Quarantine is a storage/validation state, not a statement that model use is prohibited by this project's public-accessibility policy. A quarantined dataset may be used in a controlled training, evaluation or prediction run only when its model-use readiness checks pass and the relevant operation is explicitly enabled with its per-source model_readiness flag set true. Failed or unknown checks must keep affected records out of that run; do not promote them by assumption.

## Evidence and provenance

Every collection and model dataset must preserve, where available, source family, publisher and exact source URL; source-native IDs and unmodified raw observation; UTC retrieval timestamp and payload SHA-256; parser, collector and model-feature version and collection-run ID; source-native status values and unknown values; missing fields, conflicts, duplicates, exclusions and failed requests; dataset snapshot/version and the fixture/result cutoff used for training.

Do not fabricate missing values, infer cancellations from missing rows, silently resolve conflicting kickoff times or hide uncertainty. Record which rows and fields were excluded from each model run and why.

## Source status interpretation

- DISCOVERED: source identified; no collection evidence yet.
- TECHNICAL_TEST_ONLY: bounded public access/parser test; not a validated model dataset.
- QUARANTINE_ONLY: private collection and retention; model use is permitted by project policy once the model-readiness gate passes, but canonical production ingestion and redistribution remain blocked unless separately enabled.
- COLLECTION_APPROVED: collection and retention are accepted for the specified scope; model use still requires the model-readiness gate and an enabled operation.
- DOWNSTREAM_USE_APPROVED: use for separately approved activities such as redistribution or public release; this status is not required solely for private model training or prediction under this policy.
- HELD / ASSESSMENT_REQUIRED: the source or operation remains technically unavailable or explicitly held; do not bypass the hold or access controls.

A status is scoped to source, competition, data category and operation. Global and per-source switches and explicit operation allowlists remain mandatory. They are operational controls, not a requirement for a separate rights memo before private model use.

## Supersession and reconciliation

This policy records the project owner's 24 November 2026 decision. It supersedes earlier internal statements that public accessibility only permitted discovery/quarantine collection, and earlier rules that categorically blocked training or prediction for quarantined sources. Historical source assessments remain useful for provenance, access method, quality and uncertainty; they must not be misrepresented as a separate project-policy veto on private model training or prediction.

The existing global source switch, per-source switch and operation allowlists remain mandatory. Public accessibility does not automatically switch on a disabled source or bypass data-quality checks.
