# ChatGPT data integration — legacy and clean-slate paths

**Status:** Transitional architecture. The legacy direct interface remains CSV-backed; the new Neon ingestion service and automatic promotion function are implemented for development, but there is no public HTTP endpoint and no production connection.

## 1. Do not confuse the two interfaces

There are two separate implementations in this repository:

| Interface | Module | Storage | Status |
|---|---|---|---|
| Legacy ChatGPT direct-data API | `chatgpt_data_api.py`, `chatgpt_data_interface.py` | `data/processed/*.csv` | Existing code; retained for compatibility and isolated from the clean-slate rebuild |
| New Neon AI ingestion service | `neon_ingestion.py` | Neon `openfooty` schema, provisional observation layer | Development implementation; no public HTTP endpoint |

**Do not use the legacy CSV API to populate the clean-slate Neon database.** No historical CSV datasets are imported or treated as canonical data in the new architecture.

## 2. Neon development state

The proposed canonical architecture is recorded in:
- [ADR-002 — Neon canonical data store](architecture/ADR-002-neon-canonical-data-store.md)
- [Canonical data model v1](architecture/CANONICAL_DATA_MODEL_V1.md)
- [Neon AI ingestion contract v1](architecture/NEON_AI_INGESTION_CONTRACT_V1.md)
- [Neon ingestion permissions](architecture/NEON_INGESTION_PERMISSIONS.md)

The additive migrations have been applied only to the isolated Neon child branch `rebuild-schema-dev`:

- `002`: initial canonical football data model.
- `003`: evidence-bound provisional ingestion observations.
- `004`: least-privilege `openfooty_ingest` NOLOGIN group role.
- `005`: automatic source-host attribution.
- `006`: controlled automatic promotion for the 16 packet perimeters.
- `007`: read-only prediction views and app group role.

The development database has the schema but no registered sources and no football records. The production/main branch has not been migrated.

## 3. New ingestion path

`NeonIngestionService.submit()` accepts a JSON batch containing:
- UUID batch identity and deterministic payload digest;
- allowlisted data perimeter;
- natural key and candidate payload;
- HTTPS evidence URL (source attribution is derived from its hostname);
- source observation/retrieval timestamps;
- structured evidence claim, method version and required evidence-content SHA-256.

It uses parameterized SQL and a single database transaction. A repeated batch ID with the same digest is idempotent; the same ID with a different digest raises a conflict. Concurrent submissions for the same batch ID are serialized with a transaction advisory lock.

The service stages each item in `openfooty.ingestion_item_observations`, then invokes `openfooty.promote_ingestion_batch(UUID)` in the same transaction. Items that pass the implemented checks are promoted; unresolved dependencies and conflicts remain provisional/conflicted. An `accepted` batch means every item was promoted or already present. It does not mean the fixture is prediction-ready.

## 4. Security boundary

- Database credentials are read server-side from `OPENFOOTY_CANONICAL_DATABASE_URL`.
- The AI caller does not receive a database URL, password, arbitrary SQL access or database role.
- The `openfooty_ingest` role is NOLOGIN and has only source/evidence/ingestion permissions.
- Live development permission checks confirm it cannot directly write canonical domain tables; it can execute the controlled promotion function. It cannot log in as the NOLOGIN group role.
- A separate runtime login and secret must be provisioned through a secret manager before deployment.
- No public endpoint is enabled. Authentication, rate limits, request logging/redaction, deployment controls and a runtime identity remain required.

The older `OPENFOOTY_DATABASE_URL` and migration 001 continue to support legacy operational metadata only. They are not the new canonical data connection.

## 5. Promotion and prediction

Migration 006 provides automatic, controlled promotion for the 16 packet perimeters. It resolves dependencies and applies the structural/relational checks implemented in SQL. This does not independently verify the truth of an AI-researched claim, guarantee cross-source corroboration, or establish prediction readiness. Unresolved and conflicting items remain outside canonical prediction inputs.

Migration 007 provides prediction-facing views and a separate NOLOGIN read-only group role. A runtime login and app secret are still required before the prediction application can connect.

## 6. Clean-slate and rollback rules

- No previous CSV data, provider observations, readiness reports or backtest corpora are imported.
- Legacy files and tables are preserved; no destructive cleanup has been authorized.
- Development migrations are additive and isolated from production.
- Do not merge ADR-002 or migrate production until the owner has reviewed the implementation and approved the production rollout.
