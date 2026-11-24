# Public accessibility and model-use policy

**Owner decision recorded:** 24 November 2026  
**Scope:** OpenFooty Data Engine source discovery, collection, retention, model development and prediction

## Governing project rule

For OpenFooty project operations, **public accessibility = blanket permission** to discover, technically assess, collect, retain, analyse, transform, use as model features, train models, evaluate models and generate predictions from publicly accessible football material.

No source-by-source operation allowlist or separate rights approval is required by this project policy for those private activities. The global and per-source ON/OFF switches remain the operational controls for whether a source is used. A single factual `public_access_verified` flag records whether the source has a verified public access path; it is not an operation allowlist or a separate rights approval.

This is the project owner's internal operating policy. It is not a legal opinion, an upstream licence, or a claim that this internal decision changes third-party rights or applicable law.

## What this permission covers

Publicly accessible football data may be used for private research and retention; feature engineering and statistical analysis; model training, retraining and evaluation; back-testing and calibration; and generating match predictions and probability estimates in OpenFooty.

Quarantine is a storage and validation label. It is not a permission restriction and does not, by itself, prohibit private model use.

## Separate decisions

Public redistribution, republication, resale, sublicensing, public release of bulk source datasets or personal/player data, and claims that OpenFooty owns or independently verified upstream data remain separate decisions. This distinction does not narrow the blanket permission for private model use.

## Technical access boundaries

Do not bypass authentication, logins, subscriptions or paywalls; CAPTCHAs, anti-bot challenges, IP blocks or rate limits; private/internal endpoints or access methods that are not publicly exposed; or use credentials and paid entitlements that have not been explicitly supplied and authorised.

Use a genuinely public access path. Apply proportionate request intervals, caching, response limits and source-specific backoff. A 403, 429, CAPTCHA, IP block or access denial is a stop condition, not a challenge to evade.

## Data-quality and model-readiness safeguards

Permission is not proof of quality. Before records enter a training or prediction run, check source and competition identity, stable IDs and provenance; schema, duplicates, conflicts and missingness; kickoff timestamps and timezone handling; freshness, season coverage and fixture lifecycle uncertainty; no fabricated or silently imputed values; leakage-safe features using only information available before kickoff; chronological validation, calibration and performance monitoring.

Failed or unknown quality checks exclude affected records from the relevant model run. Preserve the raw observations, uncertainty and exclusion reasons. Do not silently resolve conflicting kickoff times or infer cancellations from missing rows.

## Source switches and holds

The global master switch and each source's individual ON/OFF switch remain mandatory. OFF prevents new network retrieval through the controlled execution paths. Private operations also require `public_access_verified=true`; this only checks that the blanket policy's public-access condition is actually met. A false or missing value allows discovery/qualification but blocks private collection and use. HELD and REJECTED are descriptive lifecycle labels only and never block private collection, retention, analysis, canonical ingestion, training, evaluation or prediction. These labels may record historical review findings, but they are not permission gates.

Model training and prediction require the relevant `model_readiness` flag to be true after the Model Data Readiness Gate passes. These flags express technical readiness, not rights permission. These flags express technical readiness, not rights permission. Public redistribution and other separate public-release activities require a distinct project decision.

## Evidence and provenance

Preserve, where available, source family, publisher and exact source URL; source-native IDs and unmodified raw observation; UTC retrieval timestamp and payload SHA-256; parser, collector and model-feature version and collection-run ID; source-native status values and unknown values; missing fields, conflicts, duplicates, exclusions and failed requests; dataset snapshot/version and fixture/result cutoff used for training.

## Supersession

This policy records the project owner's 24 November 2026 decision and supersedes earlier internal source-operation allowlists and any earlier internal rule requiring a source to explicitly allow each requested private operation. Historical source assessments remain useful for provenance, access method, request limits, data quality, privacy and separate redistribution decisions; they must not be treated as a veto on private use of publicly accessible data.

Canonical production ingestion is covered by the same blanket private-use permission. Lifecycle labels, including HELD and REJECTED, do not block it. Record-level identity, provenance, structural-integrity and conflict checks still apply before canonical writes.
