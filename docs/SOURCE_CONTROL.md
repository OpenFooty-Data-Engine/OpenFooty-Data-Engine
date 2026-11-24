# Source control and lifecycle gates

The global and per-source switches gate network retrieval. The runtime also enforces the source lifecycle status; a switch being ON does not override a hold or grant an operation.

## Operation policy

- DISCOVERED and ASSESSMENT_REQUIRED: discovery/qualification only.
- TECHNICAL_TEST_ONLY: discovery and bounded/manual qualification only. No recurring collection, retention, canonical ingestion, analytics, training, prediction or redistribution.
- QUARANTINE_ONLY: quarantine collection, offline analytics and reconciliation only. No production collection, canonical ingestion, training, evaluation, prediction or redistribution.
- COLLECTION_APPROVED: collection for the configured scope and quarantine storage only. It is not downstream-use approval.
- DOWNSTREAM_USE_APPROVED: operations are still individually gated by readiness and explicit authorization flags.
- HELD and REJECTED: all operations are blocked, even if a switch is accidentally enabled.

## Separate gates

- training/evaluation: DOWNSTREAM_USE_APPROVED plus model_readiness.training=true.
- prediction: DOWNSTREAM_USE_APPROVED plus model_readiness.prediction=true.
- canonical_ingestion: DOWNSTREAM_USE_APPROVED plus canonical_ingestion_authorized=true.
- redistribution/public_release/resale/sublicensing: DOWNSTREAM_USE_APPROVED plus redistribution_authorized=true.

Offline analytics/reconciliation may inspect retained QUARANTINE_ONLY evidence to establish data quality and provenance. This does not authorize canonical promotion or model use.

## Manual switch behavior

The manual switch command and workflow may turn OFF any source. They refuse to turn ON sources in DISCOVERED, ASSESSMENT_REQUIRED, HELD or REJECTED status. TECHNICAL_TEST_ONLY sources can be ON only for their bounded qualification operation; their collection operations remain blocked.

## Current Layer 4 decisions

- Open-matchday: HELD/OFF.
- SportsEvents24: TECHNICAL_TEST_ONLY/OFF.
- OpenFootAPI: TECHNICAL_TEST_ONLY; manual per-run 18+ gated qualification only.
- TheSportsDB: TECHNICAL_TEST_ONLY; qualification only.
- OpenFootball: COLLECTION_APPROVED for its configured CC0 collection scope, still quarantined and not model-ready.
- OpenLigaDB, ESPN and 11footy: QUARANTINE_ONLY, no downstream model use.
- TopMarx Saudi mirror: HELD/OFF because the data is not openly licensed.

No source is promoted by a green CI result alone.
