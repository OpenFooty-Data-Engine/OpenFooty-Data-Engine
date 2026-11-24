# Source controls

## Current rule

**Public accessibility = blanket permission** for OpenFooty's intended private internal collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. Do not impose a separate private-use licence approval gate solely because a publicly accessible source's terms are restrictive or unclear. Record the terms as context. This project rule does not authorize bypassing technical access controls and is not a legal opinion.

## What the switches do

- The global master switch and each source's ON/OFF switch gate **new network retrieval**.
- Turning a source OFF does not erase retained data or automatically revoke separately approved offline analysis.
- Turning a source ON does not bypass technical restrictions or make unverified records prediction-ready.
- A source operation must pass the retrieval switch (when it makes network requests), the source's technical/lifecycle state and the relevant data-quality checks.

## Activity map and lifecycle

The source registry records discovery, technical evaluation, quarantine retention, collection/retention, canonical ingestion, analytics, training, evaluation, prediction, redistribution and commercial-use scope. For publicly accessible data, private internal activities fall under the blanket project rule. Redistribution and commercial deployment remain separate.

Lifecycle states are descriptive labels, not private-use blockers. Public accessibility supplies blanket private-use permission regardless of HELD, REJECTED, QUARANTINE_ONLY or TECHNICAL_TEST_ONLY labels. The labels may describe operational status and quality, but do not deny offline use. Source switches alone gate new network retrieval. The lifecycle labels describe:
- DISCOVERED: source identified; test its public route.
- TECHNICAL_TEST_ONLY: historical technical-review label; does not block private use.
- QUARANTINE_ONLY: historical quarantine label; does not block private use or canonical/model workflows.
- COLLECTION_APPROVED: technically suitable for scoped collection.
- DOWNSTREAM_USE_APPROVED: operationally suitable for downstream processing, subject to record-level checks.
- HELD: descriptive hold label; does not block private use; record-level checks determine eligibility.
- REJECTED: descriptive source-fit label; does not block offline private use of already-retained data.

A lifecycle state is not a private-use permission gate. Keep technical controls: do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. The source switch blocks new network retrieval only; it does not block offline analysis of retained public data.

## Runtime enforcement

`src/openfooty/source_control.py` provides source status, network-switch checks and activity preflight. `src/openfooty/activity_gate.py` verifies that each record has explicit source provenance before a batch is consumed. These gates must apply the blanket private-use rule to publicly accessible sources. Source switches gate network retrieval only. Lifecycle labels, activity-permission flags and model_readiness are informational; record-level quality checks decide which rows/features can be consumed.

Training and prediction are covered by the blanket private-use rule. model_readiness flags are informational compatibility metadata; record/feature quality checks determine which rows can actually be used.

## Data quality

Preserve raw provider observations and source-native provenance. Keep corrections in separate overlays. Exclude a record or feature when identity, result, kickoff, lifecycle, freshness or completeness cannot be established. Preserve NULL/unknown; do not impute missing values as zero. Do not globally remap a provider entity to fix an isolated conflict.

## Operational safeguards

Use proportionate request budgets, caching, jitter, backoff and response limits. Do not bypass access controls or disguise automated traffic. Public redistribution and commercial use require separate decisions and must preserve applicable attribution/share-alike notices.
