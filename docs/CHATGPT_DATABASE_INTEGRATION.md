# ChatGPT data integration — legacy and clean-slate paths

**Status:** The new Neon ingestion service, automatic promotion function and prediction read views are implemented and tested on the isolated development branch. There is no public HTTP endpoint, no runtime login/secret, no production connection and no production migration. The legacy direct interface remains CSV-backed.

## 1. Do not confuse the two interfaces

There are two separate implementations in this repository:

| Interface | Module | Storage | Status |
|---|---|---|---|
| Legacy ChatGPT direct-data API | `chatgpt_data_api.py`, `chatgpt_data_interface.py` | `data/processed/*.csv` | Existing code; retained for compatibility and isolated from the clean-slate rebuild |
| New Neon AI ingestion service | `src/openfooty/neon_ingestion.py` | Neon `openfooty` schema, staging observations plus typed canonical tables | Implemented for development; no public HTTP endpoint |

**Do not use the legacy CSV API to populate the clean-slate Neon database.** No historical CSV datasets are imported or treated as canonical data in the new architecture.

## 2. Neon development state

The additive migrations have been applied only to the isolated Neon child branch `rebuild-schema-dev`:

- `002`: initial canonical football data model.
- `003`: evidence-bound ingestion observations.
- `004`: least-privilege `openfooty_ingest` NOLOGIN group role.
- `005`: automatic source-host attribution.
- `006`: controlled automatic promotion for all 16 packet perimeters.
- `007`: read-only prediction views and app group role.

The development branch contains synthetic test records used to verify the dependency chain, all 16 perimeters, promotion behaviour, prediction views and permissions. These are test fixtures, not real football data. No historical CSV corpus or real football dataset has been imported. The production/main branch has not been migrated or changed.

## 3. New ingestion path

`NeonIngestionService.submit()` accepts a JSON batch containing:

- UUID batch identity and deterministic payload digest;
- one of the 16 supported perimeter names;
- natural key and candidate payload;
- HTTPS evidence URL (source attribution is derived from its hostname);
- source observation/retrieval timestamps;
- structured claim, excerpt and method version; the service generates an evidence-packet SHA-256 when one is not supplied.

It uses parameterized SQL and a single database transaction. A repeated batch ID with the same digest is an idempotent replay; the same ID with a different digest raises a conflict. Concurrent submissions for the same batch ID are serialized with a transaction advisory lock.

The service stages each item in `openfooty.ingestion_item_observations`, then invokes `openfooty.promote_ingestion_batch(UUID)` in the same transaction. Items that pass the implemented checks are promoted automatically; unresolved dependencies and conflicts remain provisional/conflicted. An `accepted` batch means every item was promoted or was already present. It does not mean the fixture is prediction-ready.

## 4. Security boundary

- Database credentials are read server-side from `OPENFOOTY_CANONICAL_DATABASE_URL`.
- The AI caller does not receive a database URL, password, arbitrary SQL access or database role.
- The `openfooty_ingest` NOLOGIN group role can stage permitted observations and execute the controlled promotion function; it cannot directly write canonical domain tables.
- Live development permission checks confirm that the separate `openfooty_app_readonly` NOLOGIN group role can read prediction views but cannot read or write underlying canonical tables.
- Runtime login credentials and secret storage have not yet been provisioned.
- No public endpoint is enabled. A runtime host, authentication, rate limits, request logging/redaction and deployment controls remain required before exposing the service.

The older `OPENFOOTY_DATABASE_URL` and migration 001 continue to support legacy operational metadata only. They are not the new canonical data connection.

## 5. Promotion and prediction

Migration 006 provides automatic, controlled promotion for the 16 packet perimeters. It resolves dependencies and applies the structural/relational checks implemented in SQL. This does not independently verify the truth of an AI-researched claim, guarantee cross-source corroboration, or establish prediction readiness. Unresolved and conflicting items remain outside canonical prediction inputs.

Migration 007 provides prediction-facing views for fixtures, results, team/player statistics, standings, tactical profiles/assessments, availability and data readiness. A separate runtime login and app secret are still required before the prediction application can connect.

## 6. Clean-slate and rollout rules

- No previous CSV data, provider observations, readiness reports or backtest corpora are imported.
- Legacy files and tables are preserved; no destructive cleanup has been authorized.
- Development migrations and synthetic test data are isolated from production.
- Do not merge PR #1402 or migrate production until the owner has reviewed the implementation and explicitly approved that step.
