# Clean-Slate Rebuild — Repository and Database Audit

**Status:** Phase 1 baseline recorded; development implementation is now present on the isolated branch. No production data or schema changes.  
**Audit date:** 2026-12-20  
**Target:** Neon project `openfooty-data-engine`, repository `OpenFooty-Data-Engine/OpenFooty-Data-Engine`

## 1. Owner's reset instruction

The rebuild starts from the existing Neon project and this repository only. Previously collected football records, provider observations, queues, readiness totals, backtest corpora and historical coverage claims are not accepted as the new dataset or as proof of current coverage.

This is a logical clean-slate instruction, not authorization to destroy repository history or database objects. Existing material is retained until an explicit, reviewed retirement or cleanup plan exists. No old football records are to be imported into the new canonical store.

## 2. Confirmed baseline

### Neon

- Project: `openfooty-data-engine` (`red-pond-93820022`)
- Current branch: `main`
- Database: `openfooty`
- PostgreSQL: 17; AWS Singapore
- Plan: Free
- Existing user tables: `collection_runs`, `diagnostic_reports`, `backup_archives`
- No canonical football-data tables currently exist.
- Current database footprint at audit time: approximately 8.24 MiB.
- Free storage allowance is 1 GiB per project, shared by its branches. Neon branches are copy-on-write environments, not separate storage quotas.

### Repository

- Default branch audited: `main`
- Recursive Git tree: 1,751 entries; not truncated.
- Python package files under `src/openfooty`: 243.
- Python test files under `tests`: 323.
- GitHub Actions workflow files: 71.
- One SQL migration exists: `migrations/001_operational_metadata.sql`.
- The package has an optional `psycopg[binary]` database dependency; its declared primary runtime dependencies are Python 3.11+ and jsonschema.

## 3. Architectural diagnosis

The current repository is not Neon-canonical:

1. `PROJECT_GUIDELINES.md` declares versioned CSV datasets to be the canonical store.
2. `src/openfooty/schemas.py` defines versioned CSV column contracts.
3. `CsvStore` handles canonical reads, writes and atomic file replacement.
4. The removed `chatgpt_data_interface.py` was the old AI-facing CSV workflow. The Neon ingestion service replaces it.
5. `prediction_data_adapter.py` reads canonical CSV files.
6. `metadata_db.py` and migration 001 use PostgreSQL only for operational metadata.
7. `docs/CHATGPT_DATABASE_INTEGRATION.md` explicitly states that PostgreSQL is not the canonical football database.

This creates a storage split and means that simply pointing the existing application at Neon would not complete the migration.

## 4. Reusable candidates (not yet approved for reuse)

Reuse must be earned by contract and test review. The following are candidate logic, not approved dependencies:

- Natural-key and fixture-identity rules.
- Timezone-aware kickoff normalization and temporal/as-of controls.
- Evidence classification, source lineage, record hashing and idempotency.
- Statistic metric catalogues and typed validation.
- Tactical feature definitions and explicit separation of subjective assessments from objective observations.
- Availability timelines and player/team identity contracts.
- Prediction request/response contracts, feature definitions and readiness policy.
- Tests that express domain invariants independently of CSV implementation.

Before reuse, each candidate must be checked for hidden CSV coupling, stale provider assumptions, old data dependencies, and compatibility with the new relational schema.

## 5. Legacy components to isolate

The following are not to be used as the new canonical storage or data source:

- `data/processed/*.csv` and other collected football records.
- Existing observation, completion, promotion and provider queues.
- Old diagnostic snapshots, coverage reports and backtest corpora as evidence of new-system coverage.
- Existing CSV-based ChatGPT write interface.
- CSV-specific prediction adapter and storage implementation.
- Old provider workflows and source-control settings until individually requalified.

Do not mass-delete these assets during Phase 1. Place them behind a legacy boundary and prevent new canonical writes to them once the database-backed replacement is approved.

## 6. Scope and decisions requiring explicit confirmation

The old repository contains several binding decisions (including competition lists, season windows and model feature contracts). The clean-slate instruction resets data, not necessarily every product requirement. Before the first production load, the owner must ratify:

- Target competitions and whether coverage is global or staged.
- Active season policy and historical depth.
- Which prediction model weights and feature definitions remain unchanged.
- Whether collection is manual-only initially (recommended) and when automation may be introduced.
- The minimum evidence standard for objective facts and analytical/tactical assessments.
- Whether player-level data is in the first release or a later stage.

Until ratified, these are configuration/decision inputs, not inferred facts.

## 7. Proposed new system boundary

- Neon PostgreSQL: sole canonical store for football entities, fixtures, results, statistics, standings, player information, tactical assessments, availability, evidence, provenance and audit history.
- Repository: schema migrations, validation/domain logic, ingestion API or narrowly scoped database functions, read models, exports, tests and operational tooling.
- AI research: prepares evidence-backed, typed batches; cannot submit arbitrary SQL or overwrite canonical facts without validation.
- Prediction consumer: read-only access through stable views or a versioned API; no direct writes.
- CSV: optional import/export/backup format only, never the canonical source of truth.

## 8. Phase 1 acceptance criteria and current implementation

- [x] Confirm Neon project, branch, database and existing user tables.
- [x] Inspect repository tree, core storage code, AI data interface and prediction adapter.
- [x] Identify the current CSV/PostgreSQL split.
- [x] Establish a clean-slate boundary that does not destroy existing assets.
- [x] Record the canonical relational schema and migration plan in PR #1402; implementation remains on a draft branch pending owner review.
- [x] Apply migrations 002–007 to the isolated `rebuild-schema-dev` child branch only.
- [x] Prove synthetic transactional ingestion, evidence linkage, idempotency, dependency handling, timezone validation and read-only prediction access.
- [x] Exercise all 16 packet perimeters with synthetic records and verify prediction-facing views.
- [ ] Provision separate least-privilege runtime logins and configure their secrets in the selected runtime hosts.
- [ ] Connect the prediction application to the read-only views.
- [ ] Run a first real, owner-selected football-data batch after the runtime path is ready.
- [ ] Review and explicitly approve any production migration or PR merge.

## 9. Safety record

At the time of the original baseline audit, no Neon tables were created, altered or deleted and no football records were inserted. Subsequent development work applied migrations 002–007 and inserted clearly labelled synthetic test records only on the isolated `rebuild-schema-dev` child branch. No real football data or historical CSV corpus was imported. The production/main branch and production database remain unchanged. Repository implementation and documentation changes are isolated on `rebuild/neon-canonical-foundation` in draft PR #1402.
