# Neon ingestion database permissions

## Current verified development state

The `openfooty_ingest` role is a NOLOGIN group role. The Python runtime
`openfooty_ingest_runtime` is a LOGIN member of that group. The separate
`openfooty_cloudflare_worker` and historical `openfooty_ingestion_worker`
roles are also LOGIN roles.

The live development database currently shows:

| Capability | Ingest group/runtime | Cloudflare Worker | Historical worker | Owner |
|---|---:|---:|---:|---:|
| Stage evidence/observations | Yes | Yes, via staging function | Legacy DML grants | Yes |
| Execute `promote_ingestion_batch` | No | No | No | Yes |
| Execute `promote_verified_ingestion_batch` | **Yes** | **Yes** | **Yes** | Yes |
| Direct canonical-table DML | No | No | No broad canonical DML observed | Owner |

The verified-promotion wrapper is unsafe as a trust boundary: it checks only
that every item is labelled `verified`. The Python packet contract previously
allowed callers to supply that label. The Python service has now been changed
on the safety branch to reject non-provisional classifications and to stage
without invoking either promotion function.

## Proposed permission repair

`migrations/035_revoke_unverified_promotion_execution.sql` revokes EXECUTE on
both promotion functions from `PUBLIC`, `openfooty_ingest`,
`openfooty_ingestion_worker` and `openfooty_cloudflare_worker`. Ownership and
owner execution remain with `openfooty_owner`. Because the runtime inherits
`openfooty_ingest`, revoking the group grant also removes its effective
wrapper capability.

**Migration 035 is proposed only. It has not been applied to Neon.** Before
application, inspect external/operator-managed uses of
`OPENFOOTY_CANONICAL_DATABASE_URL` and the historical login, run the updated
permission assertions on an isolated development branch, and obtain independent
review. Do not grant direct promoter access to make the old CLI work.

## Intended future model

- Ingestion logins can insert provisional evidence and observations only.
- A future narrowly scoped database-owned orchestrator performs independent
  evidence checks and atomically promotes exactly one canonical representative
  per business natural key while retaining corroborating evidence.
- No caller-supplied `verified` flag, source URL count, or confidence score is
  sufficient to promote a claim.
- The prediction app continues to read only `v_prediction_*` views.
- Owner credentials must never be used by externally reachable services.

See the live reconciliation findings and canonical promotion safety plan for
the role trace, source lineage gaps, migration recovery limitations and test
matrix.
