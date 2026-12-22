> **Current architecture correction (2026-12-22):** The active flow is **ChatGPT → Neon Official Storage → Prediction App**. Migration 033 removes `openfooty.source_model_eligibility` and the retired `public.collection_runs`, `public.diagnostic_reports`, and `public.backup_archives` tables. References to source eligibility or operational metadata below are historical migration context only; do not recreate those objects or use them as active architecture.

# Neon migration ledger recovery

Database: openfooty
Project: red-pond-93820022
Target dev branch: rebuild-schema-dev (br-polished-block-biwg82yd)
Recovery snapshot: recovery-pre-delete-2026-12-21T1100Z (br-billowing-block-bia6vm9m)
Baseline rebuilt from repository migrations 001–010: phase1-migration-010-baseline-recovery (br-green-flower-bi14vs1l)

The repository's main branch initially contained migration files 001–010. The Neon ledger on `rebuild-schema-dev` contains versions 002–030. An orphaned Git commit (`8abeacff3917d0a9ee94422a9fce32da896e9d2b`, 2026-12-21 13:31:40 UTC) was recovered and contains the exact original SQL for migration 013; that file is preserved below the recovery directory. The baseline branch rebuilt from migrations 001–010 records 002–010; the recovery snapshot records 002–012; the target dev branch records 002–030.

The following patch files preserve Neon-generated schema diffs:
- neon-schema-diff-010-to-012.patch
- neon-schema-diff-012-to-030.patch

These diffs establish final catalog-level schema deltas but do not reconstruct intermediate states or data migrations. Migration 013 is recovered as an exact original SQL artifact; 011–012 and 014–030 have reconstructed candidates only. None of the recovery candidates has been restored to the executable `migrations/` chain. Do not treat the diff artifacts or consolidated candidate as original migration history. Production was not changed.

| Version | Description | Applied at (UTC) |
|---|---|---|
| 002 | Initial canonical football data model | 2026-12-20T15:25:46.302Z |
| 003 | Evidence-bound AI ingestion observations | 2026-12-20T15:29:06.167Z |
| 004 | Least-privilege ingestion group role | 2026-12-20T15:30:50.689Z |
| 005 | Automatic source attribution for AI research submissions | 2026-12-20T15:45:07.197Z |
| 006 | Automatic core identity, fixture, schedule and result promotion | 2026-12-20T15:57:38.062Z |
| 007 | Read-only prediction-facing views and application role | 2026-12-20T16:03:34.689Z |
| 008 | Pre-match readiness based on each team last ten completed matches | 2026-12-20T19:01:51.863Z |
| 009 | Core player appearance, starts and nominal minutes metrics | 2026-12-20T19:17:09.388Z |
| 010 | Player assists metric | 2026-12-20T19:20:56.884Z |
| 011 | Count cross-season history and require three stat-bearing matches | 2026-12-21T08:12:15.928Z |
| 012 | Add reversible team identity aliases for cross-season readiness | 2026-12-21T08:18:14.130Z |
| 013 | Compare fixture identity independently of mutable schedule and lifecycle fields | 2026-12-21T13:31:52.875Z |
| 014 | Add evidence-backed controlled supersession for incorrect accepted fixture results | 2026-12-21T13:33:51.677Z |
| 015 | Add controlled evidence-backed fixture result conflict resolution | 2026-12-21T13:34:55.743Z |
| 016 | Add evidence-backed quarantine for unscored Serie B placeholder results | 2026-12-21T13:36:18.499Z |
| 017 | Add controlled evidence-backed fixture lifecycle updates | 2026-12-21T13:37:15.392Z |
| 018 | Ignore provider-specific round labels when matching existing league fixture identity | 2026-12-21T13:39:40.059Z |
| 019 | Auditable approved duplicate fixture reconciliation | 2026-12-21T13:48:48.612Z |
| 020 | Add auditable registration for pre-existing fixtures without canonical keys | 2026-12-21T14:20:00.045Z |
| 021 | Phase 1 identity evidence, canonical prediction IDs and review manifests | 2026-12-21T14:56:38.510Z |
| 022 | Phase 1 identity review prioritization with provider alias crosswalk metadata | 2026-12-21T15:06:24.076Z |
| 023 | Fail closed on pending team identity mappings and distinguish date-only schedule placeholders | 2026-12-21T15:21:45.764Z |
| 024 | Require approved identity merges across prediction and reconciliation views | 2026-12-21T15:27:17.310Z |
| 025 | Include fixtures with no current schedule observation in Phase 1 schedule gap review | 2026-12-21T15:28:05.821Z |
| 026 | Align statistics readiness with four available core match metrics; keep xG optional | 2026-12-21T15:29:25.794Z |
| 027 | Allow current-season tactical profiles across competitions for cross-competition fixtures | 2026-12-21T15:30:23.849Z |
| 028 | Expose season scope for team-season tactical assessments in prediction view | 2026-12-21T16:22:56.770Z |
| 029 | Expose season labels for cross-competition team tactical assessments and exclude test assessment | 2026-12-21T16:23:46.479Z |
| 030 | Fail-closed source-scoped prediction eligibility for team statistics | 2026-12-21T19:48:00.751Z |

## Reconstruction notes

- 011–012 original source files remain unrecovered, but reconstructed candidates are preserved at `reconstructed-011_cross_season_readiness.sql` and `reconstructed-012_team_identity_aliases.sql`. They were replayed from the 010 baseline on `phase1-migration-011-012-replay` (`br-plain-queen-bin88i78`) and the resulting schema diff against the exact 012 recovery snapshot was empty. The 012 candidate reproduces all 21 identity alias rows and the exact 012 readiness view. The 011 candidate reconstructs the documented cross-season history and three-stat-bearing-match threshold; the 010 baseline has no fixture rows, so its data behavior was not exercised. The replay provisioned `openfooty_ingestion_worker` as a login/inherit role without a password; actual credentials remain external.
- 013 original SQL is preserved at `original-013_fixture_identity_immutable_fields.sql`, sourced from orphaned commit `8abeacff3917d0a9ee94422a9fce32da896e9d2b`. The original file omits the statement-terminating semicolon after the function body; `replayable-013_fixture_identity_immutable_fields.sql` adds that single terminator and was successfully replayed on a clean child branch from migration 012 (`phase1-migration-013-replay`, branch `br-solitary-sound-bite8lun`) at 2026-12-22 06:42:31 UTC.
- 014–020 original SQL files remain unrecovered. Reconstructed candidates are preserved as `reconstructed-014_controlled_result_supersession.sql` through `reconstructed-020_legacy_fixture_key_registration.sql`. The candidates were replayed from the 013 test branch on Neon branch `phase1-migrations-014-020-replay-v2` (`br-sweet-block-bikwj7xl`). Function-body hashes for all six added/replaced functions match the 020 recovery snapshot branch `br-calm-salad-bi9qw75i`; the duplicate-reconciliation table columns, constraints and indexes match exactly; `pgcrypto` is present. Migration 018's `promote_ingestion_batch` body hash matches the 020 snapshot. The test branch inherits the ingestion-worker role/default privileges from the 012 base, so it has one additional `openfooty_ingestion_worker` execute grant on `promote_ingestion_batch` compared with the 010-based 020 snapshot; this is an inherited 012 grant, not an 018 change. The schema comparison still shows pre-existing 011/012 view/function differences between the two recovery bases, so this is a targeted 014–020 object validation, not a claim that the whole schema is identical.
- 021–030 original SQL files remain unrecovered. The consolidated candidate `reconstructed-021_030_consolidated_final_state.sql` reconstructs the final 030 schema from the 020 recovery branch. It was replayed on `br-sweet-block-bikwj7xl` and compared with `rebuild-schema-dev` (`br-polished-block-biwg82yd`). The schema diff was empty except for the two intentionally excluded dev-only objects (`stg_phase1_domestic_history_20261221` and `v_prediction_data_readiness_diagnostics`) and the separate manual `openfooty_app_runtime` grant on `promote_ingestion_batch`. The `normalize_team_name` definition was aligned to the exact final source before the comparison. This validates the consolidated final schema, not the original individual 021–030 migration sequence. The candidate does not copy identity mapping rows or source eligibility approval rows; those are data, not schema.
- Exact original SQL body for 013 has been recovered, and the replayable copy has passed a clean 012→013 replay. The 012→013 schema diff confirms the function changes cover normalized team identity matching, immutable fixture identity comparison, and statistic-definition validation. Exact original SQL for 011–012 and 014–030 remains unrecovered; the candidate files are reconstructed, not original sources.
- The `schema_migrations` ledger stores version, description, and applied timestamp, but no migration checksum or SQL body. The recovered 013 source file itself inserts version 013 into that ledger.

## 2026-12-22 fail-closed correction and source eligibility

The first reconstructed 021–030 candidate preserved a final `v_prediction_qualified_team_statistics` definition that did not actually join the exact-scope eligibility table. That was a fail-open defect: accepted PitchAPI, FBref and Cornerflick rows appeared in the view despite having no `source_model_eligibility` rows.

The development branch was corrected. The view now requires an exact match on source, competition, season and statistic, `prediction_allowed=true`, accepted statistic status, verified evidence, a non-null source URL and a non-null content hash. Training permission remains separate.

Football-Data.co.uk passed the documented prediction-only technical audit. Ninety-two eligibility rows (23 exact competition-season scopes × four metrics) were added to `rebuild-schema-dev`; the nine existing Pulselive rows remain. The qualified view now exposes only Football-Data.co.uk and Pulselive. Current readiness is 1,211/2,894 upcoming fixtures, with 1,682 statistics-blocked and one tactical-profile-blocked. This replaces the earlier unfiltered intermediate readiness count; the fail-closed count is the valid one.

The corrected 021–030 candidate was replayed on the 020-based test branch and schema-compared to `rebuild-schema-dev`. Only the two deliberately excluded dev-only objects and the separate manual app-runtime grant remain as differences. The candidate and qualification evidence are in merged PR #1421.
