# Public accessibility, rights and source-use policy

## Governing rule

Public accessibility is a retrieval fact, not a licence, rights grant, permission to retain, or evidence of fixture accuracy. The source-selection standard is non-commercial research with source-native terms, upstream lineage, attribution, retention limits, privacy and competition-specific coverage assessed before use.

A project-owner decision to conduct private research does not override a provider's or upstream publisher's terms. No source is approved merely because an endpoint is public, a repository is open, a test is green, or a catalogue advertises a competition.

## Enforced lifecycle gates

| Status | Permitted operations |
|---|---|
| DISCOVERED / ASSESSMENT_REQUIRED | Discovery and bounded qualification only |
| TECHNICAL_TEST_ONLY | Discovery and bounded/manual qualification only; no retention, recurring collection, canonical ingestion, training, prediction or redistribution |
| QUARANTINE_ONLY | Quarantine collection and offline quality/reconciliation only; no canonical ingestion, training, prediction or redistribution |
| COLLECTION_APPROVED | Collection into quarantine for the configured scope; no canonical ingestion, training or prediction |
| DOWNSTREAM_USE_APPROVED | Private downstream use only within the exact documented scope and only when the relevant readiness flag is true |
| HELD / REJECTED | All operations blocked |

A source switch being ON never overrides a lifecycle gate. A switch being OFF blocks new network retrieval. The manual switch workflow refuses to enable DISCOVERED, ASSESSMENT_REQUIRED, HELD or REJECTED sources.

## Separate downstream authorizations

- Training and evaluation require DOWNSTREAM_USE_APPROVED and model_readiness.training=true.
- Prediction requires DOWNSTREAM_USE_APPROVED and model_readiness.prediction=true.
- Canonical ingestion requires DOWNSTREAM_USE_APPROVED and canonical_ingestion_authorized=true.
- Redistribution, public release, resale and sublicensing require DOWNSTREAM_USE_APPROVED and redistribution_authorized=true.
- Quarantine-only observations may be inspected for quality and provenance, but they are not model-ready and cannot be promoted by a successful test.

## Current Layer 4 source boundaries (24 November 2026)

- Open-matchday: HELD, switch OFF; no fixture CSV endpoint calls.
- SportsEvents24: TECHNICAL_TEST_ONLY, switch OFF; no recurring collection or retention.
- OpenFootAPI: manual-only, per-run 18+ gated qualification; no raw artifact retention or downstream use.
- TheSportsDB: qualification-only; its API-Football-linked upstream rights remain unresolved.
- OpenFootball: CC0 collection scope only; competition-specific quality and snapshot acceptance remain incomplete.
- OpenLigaDB, ESPN and 11footy: quarantine-only; no canonical ingestion, training or prediction.
- The TopMarx Saudi mirror: HELD/OFF because its code licence does not grant rights to the fixture data.

The previous 24 November blanket-private-use statement is superseded for Layer 4 by this explicit source-status and no-quarantine-promotion boundary.

## Required evidence before promotion

Verify source-native licence/terms, upstream lineage, field-level provenance, update cadence, timezone semantics, lifecycle-status semantics, duplicate behavior, official schedule reconciliation, snapshot-diff behavior and competition-specific completeness. Keep missing records, unknown statuses and kickoff conflicts as explicit review states. Never infer cancellation from a missing snapshot row or rescheduling from a kickoff difference alone.
