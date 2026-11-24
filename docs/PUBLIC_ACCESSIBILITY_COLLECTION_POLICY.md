# Public accessibility and data-reuse policy

Publicly reachable pages, CSV files, APIs and repositories are not automatically licensed for reuse. A successful HTTP response, public GitHub repository, anonymous endpoint or green parser test does not establish permission to store, transform, train on, predict from, redistribute or commercially exploit the data.

## Governing rule

OpenFooty uses a non-commercial research standard. For each source and each intended operation, verify the source-native licence/terms and upstream lineage. Non-commercial research is allowed only where the applicable terms permit it and any attribution, storage, rate-limit and other conditions are met. A source's own compilation licence does not override upstream provider terms.

## Required evidence before expanding use

1. Source-native licence/terms and version/date reviewed.
2. Upstream provider or rights-holder lineage established at the level needed for the intended use.
3. Storage, caching, transformation, model-training, prediction and redistribution permissions assessed separately.
4. Freshness, timezone, lifecycle/status semantics and stable identifiers validated.
5. Independent official reconciliation, duplicate detection and snapshot-change evidence completed.
6. Explicit source status and `allowed_operations` updated only after the above evidence; model operations additionally require `model_readiness`.

## Lifecycle and operation gates

- `HELD` and `REJECTED`: no operations.
- `TECHNICAL_TEST_ONLY`: qualification only; no retention or recurring collection unless separately authorized.
- `QUARANTINE_ONLY`: qualification and quarantine collection only; no canonical promotion, training, prediction or redistribution.
- `COLLECTION_APPROVED`: only the explicitly allowlisted collection operations; not a blanket downstream-use approval.
- `DOWNSTREAM_USE_APPROVED`: only explicitly allowlisted non-commercial operations within the source licence and readiness gates.

The global switch, individual source switch, lifecycle status and `allowed_operations` must all permit an operation. Training/evaluation/prediction additionally require the relevant model-readiness flags. No quarantine data is promoted on the basis of a green test alone.

## Current Layer 4 holds

Open-matchday is HELD/OFF. SportsEvents24 and OpenFootAPI are technical-test-only with no retention, recurring collection, canonical ingestion, redistribution, training or prediction. OpenFootAPI qualification remains manual and per-run 18+ gated. TheSportsDB and 11footy remain qualification-only while upstream rights/lineage are unresolved. API Ninjas Free is not used for persisted fixture data; football-data.org is discovery-only pending reuse/storage rights; Sportmonks is not called and its token is not accessed until non-paid entitlement and per-competition upstream rights are verified.

This policy does not grant rights in any third-party data and does not replace legal review where required.
