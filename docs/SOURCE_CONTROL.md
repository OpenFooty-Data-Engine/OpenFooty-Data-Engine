# Source controls

## Current rule

**Public accessibility = blanket project-owner authorization** for intended OpenFooty project uses, including collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, public-facing app use, redistribution and commercial use. The project owner makes legal/rights decisions; the assistant performs technical work only and must not add source-specific legal permission vetoes. Record publisher terms/notices as provenance/context. Never bypass technical access controls.

## What the switches do

- The global master switch and each source's ON/OFF switch gate **new network retrieval**.
- Turning a source OFF does not erase retained data or automatically revoke separately approved offline analysis.
- Turning a source ON does not bypass technical restrictions or make unverified records prediction-ready.
- A source operation must pass the retrieval switch (when it makes network requests), the source's technical/lifecycle state and the relevant data-quality checks.

## Activity map and lifecycle

The source registry records discovery, technical evaluation, quarantine retention, collection/retention, canonical ingestion, analytics, training, evaluation, prediction, redistribution and commercial-use scope. For publicly accessible data, all intended project activities fall under the blanket project rule, including public app deployment, redistribution and commercial use.

Lifecycle states are descriptive labels, not permission blockers. Public accessibility supplies blanket project authorization regardless of HELD, REJECTED, QUARANTINE_ONLY or TECHNICAL_TEST_ONLY labels. The labels may describe operational status and quality, but do not deny offline use. Source switches alone gate new network retrieval. The lifecycle labels describe:
- DISCOVERED: source identified; test its public route.
- TECHNICAL_TEST_ONLY: historical technical-review label; does not block private use.
- QUARANTINE_ONLY: historical quarantine label; does not block private use or canonical/model workflows.
- COLLECTION_APPROVED: technically suitable for scoped collection.
- DOWNSTREAM_USE_APPROVED: operationally suitable for downstream processing, subject to record-level checks.
- HELD: descriptive hold label; does not block private use; record-level checks determine eligibility.
- REJECTED: descriptive source-fit label; does not block offline private use of already-retained data.

A lifecycle state is not a legal permission gate. Keep technical controls: do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. The source switch blocks new network retrieval only; it does not block offline analysis of retained public data.

## Runtime enforcement

`src/openfooty/source_control.py` provides source status, network-switch checks and activity preflight. `src/openfooty/activity_gate.py` verifies that each record has explicit source provenance before a batch is consumed. These gates must apply the project owner's blanket public-access authorization to publicly accessible sources. Source switches gate network retrieval only. Lifecycle labels, activity-permission flags and model_readiness are informational; record-level quality checks decide which rows/features can be consumed.

Training, prediction, public app use, redistribution and commercial use are covered by the project owner's blanket public-access authorization. model_readiness flags are informational compatibility metadata; record/feature quality checks determine which rows can actually be used.

## Data quality

Preserve raw provider observations and source-native provenance. Keep corrections in separate overlays. Exclude a record or feature when identity, result, kickoff, lifecycle, freshness or completeness cannot be established. Preserve NULL/unknown; do not impute missing values as zero. Do not globally remap a provider entity to fix an isolated conflict.

## Operational safeguards

Use proportionate request budgets, caching, jitter, backoff and response limits. Do not bypass access controls or disguise automated traffic. The project owner's authorization includes redistribution and commercial use. Preserve source attribution and provenance metadata; technical access restrictions and record-level quality gates remain mandatory.
