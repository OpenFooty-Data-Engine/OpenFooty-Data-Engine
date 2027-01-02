# Changes Requiring Operator Approval — Phase 1 Remediation

Every item below is **blocked on explicit operator approval** and was NOT
performed during this investigation. Items are ordered by dependency.

## A. Database access (roles & grants)

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 1 | Create `openfooty_app_readonly` (`NOLOGIN`) and `openfooty_app_runtime` (`LOGIN`) | Low (additive) | `DROP ROLE` after revoking memberships |
| 2 | Apply the SELECT grant set from `ROLE_AND_PERMISSIONS_SPEC.md` (schema USAGE + 19 base tables + `v_prediction_*`) | Low | `REVOKE SELECT` / drop role |
| 3 | Supply a strong password for `openfooty_app_runtime` into Render env + GH Actions secrets (no code commit) | Low | rotate/revoke |
| 4 | Point Render `OPENFOOTY_APP_READONLY_DATABASE_URL` at the new runtime login and soak the app | Medium (app behaviour) | revert env var |
| 5 | (Optional) `ALTER DEFAULT PRIVILEGES` for future views | Low | `REVOKE` |

## B. Migration history

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 6 | **Apply migration 055** (partial unique index) in a maintenance window (or `CONCURRENTLY` out of transaction) — **DONE 2027-01-01 19:49:20Z** (`MIGRATION_055_DEPLOYMENT_PLAN.md` §9) | Medium | `DROP INDEX fixture_results_one_accepted_idx` |
| 7 | Post-deploy verification of 055 (index valid; duplicate insert fails; supersession still works) — **DONE 2027-01-02**, all five checks pass | — | `DROP INDEX` |
| 8 | Normalise `openfooty.schema_migrations` for 035–049/053/054 (record actually-applied versions) | Low (ledger only) | delete inserted rows |
| 9 | Restore missing migration SQL 021–030, 056–059 from git history into `migrations/` (repo only) | None (doc) | revert commit |

## C. Prediction Lab separation

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 10 | Provision a dedicated Prediction Lab store (Layerbase DB) and set `OPENFOOTY_PREDICTION_DATABASE_URL` | Low | point URL elsewhere |
| 11 | Run `scripts/apply_schema_migrations.py --apply` against the dedicated store only | Low | reset store |
| 12 | **After** lab is live and verified, remove the co-located empty `public.prediction_*` tables + their `public.schema_migrations` entries from the canonical DB | Medium | recreate empty tables (no data) |
| 13 | Confirm writer/scheduled jobs (run_prediction_stage, ledger jobs) target the lab store, not canonical | Medium | env fix |

## D. Render & lifecycle

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 14 | Flip pooled reads (`database_session`) on for canonical + lab read paths and soak | Low→Medium | set default back to per-read connect |
| 15 | Verify independent lazy connections survive Render/ Layerbase cold starts (startup must not block on DB) | None (test) | — |
| 16 | No keep-alive service / no paid infra introduced | — | never add |

## E. Backup/export (new capability, no scheduled backups on Layerbase Free)

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 17 | Add scheduled backup/export of **both** `openfooty` and `openfooty_historical` to external storage with run checksums | Low; must not write into canonical | remove job |

## F. Documentation cleanup (no live change)

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 18 | Remove/invalidate Neon-as-canonical instructions in the app README/docs; label historical Neon docs | None | revert PR |
| 19 | Align env-var and module names only after compatibility check (no renames in this phase) | None | — |



## G. Final security review additions (read-only findings, 2026-12-31)

| # | Change | Risk | Rollback |
| --- | --- | --- | --- |
| 20 | `REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA openfooty FROM PUBLIC` as part of role creation (prevents the read-only role from calling SECURITY DEFINER writers) | Low | `GRANT EXECUTE` back |
| 21 | Confirm views are SECURITY INVOKER → the 19 base-table SELECT grants are required (do NOT downgrade to views-only) | Low | — |
| 22 | Rename `052_worker_result_basis_verification.sql` → `052b_…` and record ledger `052b` in the normalisation window (no re-run) | None | revert commit / delete row |
| 23 | Update engine migration 007 header comment ("SELECT on views only") to match invoker semantics | None | revert commit |

## H. Read-path legacy fallback note

The Prediction Lab **page-read** path (`ui_shared.lab_database` /
`prediction_lab_data`) still allows a Secrets-only `DATABASE_URL` legacy
fallback for display. It never reads the environment `DATABASE_URL` and it never
writes. The write/migration path no longer falls back at all (app PR #1078).
Removing the read-path legacy fallback is a low-risk follow-up, separate from
this phase. (Information only — no action required.)

## Explicit non-actions observed in this phase

Status at the time of the Phase 1 review (2026-12-31): migration **055 not
applied**; **no roles/grants changed on live DB**; **no tables moved/deleted**;
**no model weights changed / V1-B not activated**; collection process
**untouched and running**; **no credentials exposed**.

Since then, item 6/7 above were approved and executed: 055 was applied
2027-01-01 19:49:20Z and verified 2027-01-02. The other non-actions still hold.