# Neon AI ingestion — development validation record

**Date:** 2026-12-20  
**Target:** Neon project `openfooty-data-engine`, child branch `rebuild-schema-dev`, database `openfooty`  
**Production impact:** None.

## Applied migrations

- `002` — canonical football data model (34 tables, 56 foreign keys).
- `003` — evidence-bound provisional AI ingestion observations.
- `004` — least-privilege `openfooty_ingest` NOLOGIN group role.

All three migration versions are present in `openfooty.schema_migrations`.

## Permission verification

Live catalog checks on the development branch returned:

| Capability | Result |
|---|---:|
| `openfooty_ingest` schema USAGE | true |
| Read registered sources | true |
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
- source registry lookup (inactive or unregistered sources fail closed);
- deterministic SHA-256 payload hashing;
- advisory transaction locking for concurrent submissions with the same batch ID;
- same-ID/same-payload replay handling;
- same-ID/different-payload conflict rejection;
- atomic database transaction across the batch;
- provisional-only staging, with no automatic promotion.

## Test coverage

Added `tests/test_neon_ingestion.py` for valid normalization, URL validation, timestamp validation, future-evidence rejection, perimeter allowlisting, duplicate item keys, deterministic digest, replay idempotency and conflicting batch reuse.

GitHub Actions run `50644052042` verified 2,353 tests and 93 subtests passed; Ruff found one unused test import, which was removed. A subsequent CI run is in progress for the corrected tests and expanded permission/migration work. Do not treat the build as green until that run completes successfully.

## Data and safety status

- No source registry rows have been seeded.
- No evidence, batches, observations, fixtures or other football data have been inserted.
- No public API endpoint has been exposed.
- No runtime login or password has been created.
- No production/main Neon branch has been changed.
- No historical CSV data has been imported.
