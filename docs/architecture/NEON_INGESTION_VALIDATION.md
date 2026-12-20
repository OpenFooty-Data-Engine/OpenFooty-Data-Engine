# Neon AI ingestion — development validation record

**Date:** 2026-12-20  
**Target:** Neon project `openfooty-data-engine`, child branch `rebuild-schema-dev`, database `openfooty`  
**Production impact:** None.

## Applied migrations

- `002` — canonical football data model (34 tables, 56 foreign keys).
- `003` — evidence-bound provisional AI ingestion observations.
- `004` — least-privilege `openfooty_ingest` NOLOGIN group role.
- `005` — permits automatic source attribution from each evidence URL; no provider approval is required.

All four migration versions (002–005) are present in `openfooty.schema_migrations`.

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
- provisional-only staging, with no automatic promotion.

## Test coverage

Added `tests/test_neon_ingestion.py` for valid normalization, URL validation, timestamp validation, future-evidence rejection, perimeter allowlisting, duplicate item keys, deterministic digest, replay idempotency and conflicting batch reuse.

Earlier baseline GitHub Actions run `50644518096` completed successfully: **2,358 passed, 2 skipped, 93 subtests passed**; Ruff completed successfully with no lint findings. The automatic-attribution and evidence-digest changes are awaiting the current CI run.

## Data and safety status

- No source attribution rows have been created yet; they will be generated automatically when AI research packets are submitted.
- No evidence, batches, observations, fixtures or other football data have been inserted.
- No public API endpoint has been exposed.
- No runtime login or password has been created.
- No production/main Neon branch has been changed.
- No historical CSV data has been imported.
