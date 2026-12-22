# Neon migration ledger recovery

Database: `openfooty`  
Project: `red-pond-93820022`  
Target dev branch: `rebuild-schema-dev` (`br-polished-block-biwg82yd`)  
Recovery snapshot: `recovery-pre-delete-2026-12-21T1100Z` (`br-billowing-block-bia6vm9m`)  
Baseline rebuilt from repository migrations 001–010: `phase1-migration-010-baseline-recovery` (`br-green-flower-bi14vs1l`)

The Neon ledger records versions 002–030. Repository migration 001 exists but is absent from the Neon ledger. No applied timestamp or checksum has been fabricated for it.

## Recovered migration files

The exact SQL files for 011–020 have now been recovered from two surviving GitHub branches and restored under `migrations/` in this PR:

- 011–012 from `fix/cross-season-readiness-2026-12` (source commits `94e032a52acec4afadae0f55e868e36370999437` and `07c1c357448d0d84df9485c265988452e0d2ad35`).
- 013–020 from `fix/migration-013-fixture-identity`.
- The recovered 013 and 018 files lacked a statement-terminating semicolon after a dollar-quoted function body and before the migration-ledger insert. The restored copies add that missing semicolon; this was necessary for PostgreSQL replay.

The exact original migration descriptions and applied timestamps are preserved below. Replay timestamps on temporary branches are validation timestamps, not replacements for the original applied times.

## Neon ledger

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

## Replay verification

Two isolated Neon replay paths were tested:

1. Baseline from repository migrations 001–010, then recovered 011–020: branch `br-calm-salad-bi9qw75i`. All ten migrations executed and the ledger reached version 020.
2. The 012 recovery snapshot, then recovered 013–020: branch `br-falling-shape-bisrf9ty`. All eight migrations executed and the ledger reached version 020.

The two resulting version-020 schemas are **not identical**. The schema comparison exposes differences in the canonical team-ID function, prediction-readiness view, and role grants. This indicates that the 012 recovery snapshot contains DDL not represented by the recovered 011–012 file contents, or that those files differ from the exact versions applied to that snapshot. This is an unresolved migration-history discrepancy; do not treat either replay as production-ready.

## Remaining gap: 021–030

The original SQL bodies for 021–030 have not been recovered. The Neon ledger descriptions and timestamps are known, and the final catalog delta from the 012 recovery snapshot to the current version-030 dev branch is preserved in:

- `neon-schema-diff-012-to-030.patch`

The 010-to-012 catalog delta is preserved in:

- `neon-schema-diff-010-to-012.patch`

The isolated recovered-011/012 replay versus the 012 recovery snapshot divergence is preserved in:

- `neon-schema-diff-011-012-replay-to-snapshot-012.patch`

Those diffs are reconstruction evidence, not deployable migrations. The 012-to-030 delta contains two dev-only objects created during Phase 1 work on 2026-12-22; exclude them from any production reconstruction:

- `openfooty.v_prediction_data_readiness_diagnostics`
- `openfooty.stg_phase1_domestic_history_20261221`

A reviewed reconstruction of 021–030, including any required data migrations and grants, must be replayed on a clean branch before release. Production has not been changed.
