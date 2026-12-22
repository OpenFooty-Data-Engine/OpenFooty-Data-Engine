# Migration replay verification: 011–020

Date: 2026-12-22  
Database: `openfooty` on Neon project `red-pond-93820022`

## Run A: clean baseline replay

- Parent: `phase1-migration-010-baseline-recovery` (`br-green-flower-bi14vs1l`), reconstructed from repository migrations 001–010.
- Replay branch: `phase1-migrations-011-020-replay` (`br-calm-salad-bi9qw75i`).
- Applied: recovered migrations 011–020 in sequence.
- Result: all ten files executed; `openfooty.schema_migrations` advanced through 020.

## Run B: recovery-snapshot replay

- Parent: `recovery-pre-delete-2026-12-21T1100Z` (`br-billowing-block-bia6vm9m`), whose ledger ended at 012.
- Replay branch: `phase1-migration-013-020-replay` (`br-falling-shape-bisrf9ty`).
- Applied: recovered migrations 013–020 in sequence.
- Result: all eight files executed; `openfooty.schema_migrations` advanced through 020.

## Source defects found

The preserved 013 and 018 files omitted the SQL statement terminator after a dollar-quoted function body immediately before the migration-ledger insert. The recovered copies in this PR include the missing semicolon. Both corrected files were replayed successfully.

## Important divergence

Schema comparison between the two version-020 replay branches shows differences in:
- `openfooty.canonical_team_id(uuid)`
- `openfooty.v_prediction_data_readiness`
- selected role grants/ACLs

The isolated 011–012 comparison confirms that the recovery snapshot contains additional DDL not represented by the recovered 011–012 files, or the recovered files differ from the exact historical versions applied to that snapshot. The material differences include the readiness view definition (snapshot uses a canonical-team CTE/window-history implementation and a five-stat-metric threshold, while the recovered 011/012 replay uses the lateral-history implementation and three-stat-bearing-match threshold) and additional `openfooty_ingestion_worker` grants. `canonical_team_id(uuid)` also differs textually. The full catalog diff is preserved in `neon-schema-diff-011-012-replay-to-snapshot-012.patch`. This must be reconciled before calling the chain reproducible or deployable.

The current version-030 schema diff from the recovery-snapshot replay branch is preserved in `neon-schema-diff-012-to-030.patch`. The narrower 020-to-030 catalog delta is also preserved in `neon-schema-diff-020-to-030.patch`; it isolates the 021–030 DDL delta and includes two dev-only objects that must not be promoted to production.
