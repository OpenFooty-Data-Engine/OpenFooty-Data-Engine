# Migration 002 — Development Validation Record

**Date:** 2026-12-20  
**Target:** Neon project `openfooty-data-engine`, branch `rebuild-schema-dev`, database `openfooty`  
**Production impact:** None. The default/main branch was not targeted.

## Applied migration

`migrations/002_canonical_football_schema.sql` was applied in one transaction to the isolated development branch.

The migration creates the `openfooty` schema and its initial canonical data model. It is additive and does not modify or remove the existing `public` operational tables.

## Live verification

| Check | Result |
|---|---:|
| Migration ledger contains version 002 | Pass |
| Canonical tables created | 34 |
| Foreign-key constraints | 56 |
| Existing `public` operational tables | 3 retained |
| Seeded rows in checked canonical domains | 0 |

The canonical domains cover source/evidence provenance, ingestion batches and conflicts, competitions/seasons/stages, teams and aliases, venues, players and team spells, fixtures and schedule observations, results, team/player statistics, standings, tactical assessments/profiles, availability events, quality issues and canonical change history.

## Smoke test

`tests/sql/canonical_schema_smoke.sql` performs read-only catalog and empty-dataset assertions. It checks the migration ledger, minimum table/FK counts, preservation of all three legacy operational tables, and that the clean-slate domain tables remain unseeded.

## Explicitly not done

- No production/main branch migration.
- No football data inserted.
- No CSV or historical data imported.
- No legacy table/file deletion.
- No prediction application connection or write credential created.
- No prediction weights, thresholds or model mathematics changed.
- No database roles or ingestion API deployed.

## Remaining engineering gates

1. Run the smoke test on the development branch and add repeatable CI coverage.
2. Harden cross-table invariants that cannot be expressed by the current simple foreign keys (for example, ensuring a team-stat row belongs to one of the fixture's participants and matching statistic scope to the metric definition).
3. Add deterministic batch replay/conflict behavior in the application service layer; the ledger tables alone do not implement those semantics.
4. Add per-domain evidence-link policy and enforce promotion rules.
5. Add migration checksum/runner behavior and migration-from-empty integration tests.
6. Add versioned prediction read views and a least-privilege read-only application role.
7. Obtain review/approval before any production/main branch migration or first data collection.
