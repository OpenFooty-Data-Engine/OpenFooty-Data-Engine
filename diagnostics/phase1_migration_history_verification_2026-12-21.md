# Migration history verification — 2026-12-21

**Target:** Neon project `red-pond-93820022`, database `openfooty`, branch `rebuild-schema-dev`  
**Repository ref:** `fix/migration-013-fixture-identity`

## Registry check

The live `openfooty.schema_migrations` registry contains every canonical migration from `002` through `020`, with no gaps:

`002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013, 014, 015, 016, 017, 018, 019, 020`.

This includes:
- 013 — immutable fixture identity fields and identity-only matching;
- 014 — evidence-backed result supersession;
- 015 — controlled evidence-backed result conflict resolution;
- 016 — quarantine of unscored Serie B result placeholders;
- 017 — evidence-backed fixture lifecycle updates;
- 018 — league fixture identity matching independent of provider round labels;
- 019 — approved duplicate fixture reconciliation.
- 020 — auditable registration of existing fixture rows that lack canonical fixture keys; computes a SHA-256 fixture snapshot fingerprint and records the action in the canonical change log.

The live registry descriptions and applied timestamps were inspected directly. Migrations 019 and 020 are present in the registry. The `pgcrypto` extension is enabled for true SHA-256 snapshot fingerprints, and `openfooty.register_existing_fixture_key` is installed with execution granted to `openfooty_ingest`.

## Migration 001

Repository migration `001_operational_metadata.sql` creates three tables in the default `public` schema and does not insert a row into `openfooty.schema_migrations`. All three expected tables exist in the live database:
- `public.collection_runs`
- `public.diagnostic_reports`
- `public.backup_archives`

Therefore, the absence of `001` from the `openfooty.schema_migrations` registry is expected for this migration's current design, not evidence that its tables are missing.

## Conclusion

The live canonical migration registry is synchronized through migration 020. The 001 operational metadata tables are present. No migration history rows were fabricated or inserted, and no schema changes were made in this verification.
