# Neon AI ingestion — development validation record

**Date:** 2026-12-20  
**Target:** Neon project `openfooty-data-engine`, child branch `rebuild-schema-dev`, database `openfooty`  
**Production impact:** None.

## Applied migrations

- `002` — canonical football data model (34 tables, 56 foreign keys).
- `003` — evidence-bound provisional AI ingestion observations.
- `004` — least-privilege `openfooty_ingest` NOLOGIN group role.
- `005` — permits automatic source attribution from each evidence URL; no provider approval is required.
- `006` — canonical entity-key registry and automatic promotion for all 16 supported perimeters.
- `007` — prediction-facing read views and a separate NOLOGIN read-only application role.

All six migration versions (002–007) are present in `openfooty.schema_migrations`.

## Permission verification

Live catalog checks on the development branch returned:

| Capability | Result |
|---|---:|
| `openfooty_ingest` schema USAGE | true |
| Read source attribution | true |
| Insert automatic source attribution | true |
| Insert evidence | true |
| Insert provisional observations | true |
| Insert canonical fixtures | false |
| Read canonical fixtures | false |
| Role can log in | false |

The ingestion role cannot access canonical fixture tables and cannot log in. No password, runtime login, or deployment secret was created.

## Ingestion service

Added `src/openfooty/neon_ingestion.py` with:
- strict UUID batch IDs and unique item keys;
- allowlisted domain perimeters;
- structured natural keys and candidate payloads;
- HTTPS-only evidence references;
- timezone-aware observed/retrieved timestamps;
- automatic source attribution from the HTTPS evidence URL (no source allowlist or onboarding gate);
- automatic digest of the submitted evidence packet when the caller omits one;
- deterministic SHA-256 payload hashing;
- advisory transaction locking for concurrent submissions with the same batch ID;
- same-ID/same-payload replay handling;
- same-ID/different-payload conflict rejection;
- atomic database transaction across the batch;
- automatic canonical promotion through the restricted migration 006 database function; unresolved dependencies remain provisional, conflicting duplicate identities are recorded as conflicts.

## Test coverage

Added `tests/test_neon_ingestion.py` for valid normalization, URL validation, timestamp validation, future-evidence rejection, perimeter allowlisting, duplicate item keys, deterministic digest, replay idempotency and conflicting batch reuse.

Earlier baseline GitHub Actions run `50644518096` completed successfully: **2,358 passed, 2 skipped, 93 subtests passed**; Ruff completed successfully with no lint findings. The latest automatic promotion and read-view changes are awaiting the current CI run.

## Live development promotion test

On the isolated development branch, a synthetic dependency chain was submitted: one competition, one season, two teams and one fixture. All five records were promoted and appeared in `canonical_entity_keys`. A second synthetic batch exercised the remaining 11 perimeters (aliases, player registration, schedule, result, team/player statistics, standings, tactical assessment/profile and availability); all 11 promoted successfully. These are explicitly synthetic test records, not real football data.

The development branch therefore confirms all 16 perimeter promotion branches execute. The ingestion group role has `EXECUTE` on the function but no direct canonical-table INSERT/UPDATE privileges. The app group role can SELECT the prediction views but cannot SELECT or write the underlying canonical tables.

## Prediction read model

Migration 007 created `v_prediction_fixtures`, `v_prediction_results`, team/player statistic views, standings, tactical profiles/assessments, availability and `v_prediction_data_readiness`. A live query returned the synthetic fixture with exact kickoff, accepted result, team/player statistics and tactical coverage flags. The readiness view correctly reported `missing_tactical_profile` because the away team had no profile; it does not label the fixture prediction-ready merely because a row exists.

The `openfooty_app_readonly` role is NOLOGIN and has SELECT on these views only. No app login or connection secret was created.

## Data and safety status

- Only synthetic `example.org` attribution and evidence records exist in the development branch; real research submissions have not begun.
- Only synthetic test evidence, batches, observations and canonical test records have been inserted into the development branch. No real football data or historical CSV data has been imported. Synthetic test entities are clearly labelled `test-*`.
- No public API endpoint has been exposed.
- No runtime login or password has been created.
- No production/main Neon branch has been changed.
- No historical CSV data has been imported.
