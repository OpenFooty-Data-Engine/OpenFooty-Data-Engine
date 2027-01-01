# OpenFooty least-privilege runtime role — deployment & credential rotation

**Phase 2 / WS1.** Replaces the Layerbase `postgres` superuser as the
application's connection identity. This document is the deployment package;
**nothing here is executed against production without operator approval.**

## 1. Object model

| Object | Kind | Purpose |
| --- | --- | --- |
| `openfooty_app_readonly` | `NOLOGIN` group | Holds every grant. |
| `openfooty_app_runtime` | `LOGIN` group member | The credential the app connects with. |

The app connects with `openfooty_app_runtime` using
`OPENFOOTY_APP_READONLY_DATABASE_URL`. The role holds:

- `USAGE` on schema `openfooty` (no `CREATE`);
- `SELECT` on the **13 `v_prediction_*` views**;
- `SELECT` on the **19 underlying base tables** (the views are
  `security_invoker` on PostgreSQL 18+, so view-only grants are **not**
  sufficient — verified live on Layerbase 19.0);
- nothing else: no write grants, no sequences, no function `EXECUTE`
  (`REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA openfooty FROM PUBLIC`),
  no `CREATEROLE`/`CREATEDB`/superuser.

## 2. Apply (operator, against the target database)

```bash
# 1) Build the schema on a fresh target (operator walks migrations 001-054;
#    055+ are scheduled separately and 055 must stay unapplied).
#    On Layerbase this is already done — bundled here for reproducible tests.

# 2) Provide the runtime password WITHOUT printing it
export OPENFOOTY_RUNTIME_ROLE_PASSWORD='<new strong password>'
python scripts/security/apply_runtime_role.py \
  --admin-url "$OPENFOOTY_CANONICAL_DATABASE_URL"        # superuser/owner URL

# 3) Prove the grants end-to-end (positive + negative), logged for the record
python scripts/security/verify_least_privilege.py \
  --runtime-url "$OPENFOOTY_APP_READONLY_DATABASE_URL"   # the runtime login URL
# expect: <n> passed, 0 failed
```

`roles.sql` can also be run directly with `psql` after replacing the
`__RUNTIME_PASSWORD__` placeholder; the wrapper avoids ever editing a secret
into a file.

## 3. Credential rotation

Rotation never touches the grants (they belong to the group):

```bash
export OPENFOOTY_RUNTIME_ROLE_PASSWORD='<new password>'
python scripts/security/apply_runtime_role.py --admin-url "$ADMIN_URL"   # idempotent,
#   ALTER ROLE openfooty_app_runtime PASSWORD ... is inside the same DO block
```

Because `apply_runtime_role.py` is idempotent, it is safe to re-run on every
rotation. After rotation, update the secret in the app host (Render
`OPENFOOTY_APP_READONLY_DATABASE_URL`) and run the app's deployment
health-check; the old password is immediately invalid (single shared
credential, read-only).

## 4. Connection configuration (app side)

The app (football-prediction-app) reads only
`OPENFOOTY_APP_READONLY_DATABASE_URL` (environment, then Streamlit secrets) and
**never defaults to `DATABASE_URL`** — a host-injected `DATABASE_URL` is the
writable owner/legacy credential and is deliberately ignored. Set:

```
OPENFOOTY_APP_READONLY_DATABASE_URL=postgresql://openfooty_app_runtime:<pass>@<pooler>/openfooty?sslmode=require
```

The Prediction Lab uses its own URL
(`OPENFOOTY_PREDICTION_DATABASE_URL`, separate database + role) — never this one.

## 5. Verifying the acceptance criteria

See `tests/test_permissions_spec.py` (drift guard, CI) and the workflow
`.github/workflows/db-security-permissions.yml`, which builds a real schema on a
PostgreSQL service and runs `verify_least_privilege.py` (positive reads succeed;
INSERT/UPDATE/DELETE/DDL/CREATE ROLE/unrelated-SELECT/function-EXECUTE are all
rejected).

Ingestion/promotion (Worker, ESPN batch builders, `promote_ingestion_batch` …)
continue to run as their own elevated roles (`openfooty_owner`,
`openfooty_ingest`, …), which is exactly why the runtime login must not inherit
them. Migration 007's original header comment ("SELECT on views only") is
superseded by this package: the 19 base-table grants are present and the comment
is corrected in the WS4 Neon-cleanup/reconciliation change.
## 8. Connection endpoints — Layerbase pooler vs direct (2027-01-01 finding)

Layerbase Free exposes two connection families for each database:

| Endpoint | Host shape | Auth behaviour |
| --- | --- | --- |
| **Pooler** (`*-pooler.…layerbase.dev:5432`) | `openfooty-hex-pass-pooler…`, `openfooty-prediction-soft-cross-pooler…` | Accepts **only the database owner** (`postgres`). Any other role, even with a correct SCRAM password, is rejected (`FATAL: password authentication failed`). Verified on both projects. |
| **Direct** (`…layerbase.dev:<port>`, `directConnectionString` from the Layerbase API) | e.g. `openfooty-hex-pass.cedar.cloud.layerbase.dev:23471`, `openfooty-prediction-soft-cross.cedar.cloud.layerbase.dev:23532` | Standard PostgreSQL auth — **accepts custom roles** over TLS (`sslmode=require`). |

**Consequence:** to use `openfooty_app_runtime` / `openfooty_app_backup` (least privilege),
connect through the **direct** endpoint, not the pooler. The pooler allowlist is a
console-only property and cannot be changed via SQL.

## 9. Backup role + direct-endpoint rotation (2027-01-01, applied)

Backups run on GitHub Actions using full-database read-only login **`openfooty_app_backup`**
instead of `postgres`:

```sql
-- per database, for the backup role
GRANT USAGE ON SCHEMA openfooty TO openfooty_app_backup;   -- and public where present
GRANT SELECT ON ALL TABLES  IN SCHEMA openfooty TO openfooty_app_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA openfooty TO openfooty_app_backup;
GRANT SELECT ON ALL TABLES  IN SCHEMA public TO openfooty_app_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO openfooty_app_backup;
```

The Actions secrets `OPENFOOTY_{OPERATIONAL,HISTORICAL,PREDICTION}_DATABASE_URL` now hold
**direct-endpoint** URLs using the backup role (TLS required). Verified: 3/3 artifacts
dumped through `openfooty_app_backup` on GitHub runners, checksums 0 failures, and the
prediction artifact restore-verifies PASS.

`verify_least_privilege.py --runtime-url <direct runtime URL>` passes externally: **72 passed, 0 failed**.
