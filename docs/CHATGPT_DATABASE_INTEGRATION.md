# ChatGPT data integration — legacy and clean-slate paths

**Status:** Transitional architecture. The existing direct interface remains CSV-backed; the new Neon ingestion service is implemented for development but is not exposed as a public API or connected to production.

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

The development database has the schema but no registered sources and no football records. The production/main branch has not been migrated.

## 3. New ingestion path

`NeonIngestionService.submit()` accepts a JSON batch containing:
- UUID batch identity and deterministic payload digest;
- allowlisted data perimeter;
- natural key and candidate payload;
- registered source key and HTTPS evidence URL;
- source observation/retrieval timestamps;
- structured evidence claim, method version and required evidence-content SHA-256.

It uses parameterized SQL and a single database transaction. A repeated batch ID with the same digest is idempotent; the same ID with a different digest raises a conflict. Concurrent submissions for the same batch ID are serialized with a transaction advisory lock.

The service stages each item in `openfooty.ingestion_item_observations`. All observations remain `provisional`. An `accepted` batch status means accepted into the ingestion ledger only; it does not mean accepted as canonical or prediction-ready.

## 4. Security boundary

- Database credentials are read server-side from `OPENFOOTY_CANONICAL_DATABASE_URL`.
- The AI caller does not receive a database URL, password, arbitrary SQL access or database role.
- The `openfooty_ingest` role is NOLOGIN and has only source/evidence/ingestion permissions.
- Live development permission checks confirm it cannot read or insert canonical fixtures, promote observations, delete observations, or log in.
- A separate runtime login and secret must be provisioned through a secret manager before deployment.
- No public endpoint is enabled. Authentication, rate limits, request logging/redaction, deployment controls and a runtime identity remain required.

The older `OPENFOOTY_DATABASE_URL` and migration 001 continue to support legacy operational metadata only. They are not the new canonical data connection.

## 5. Promotion and prediction

There is deliberately no automatic promotion path in this stage. Before candidate data can enter typed canonical tables, a separate review/promotion workflow must enforce:
- identity and natural-key resolution;
- source lineage and independent-source reconciliation;
- evidence classification and confidence policy;
- domain-specific schema and cross-table invariants;
- valid-time, recorded-time and prediction-cutoff checks;
- conflict resolution and append-only change logging.

Prediction read views and a read-only prediction role are not yet deployed. The prediction application is not connected to the development branch.

## 6. Clean-slate and rollback rules

- No previous CSV data, provider observations, readiness reports or backtest corpora are imported.
- Legacy files and tables are preserved; no destructive cleanup has been authorized.
- Development migrations are additive and isolated from production.
- Do not merge ADR-002 or migrate production until the owner has reviewed the implementation and approved the production rollout.
