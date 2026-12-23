# Cloudflare-to-Neon ingestion Worker

The isolated implementation lives in workers/neon-ingest/. It exposes an authenticated JSON endpoint and forwards evidence-bound packets to `openfooty.stage_ai_ingestion_batch`, defined by `migrations/033_ai_ingestion_staging_function.sql`.

## Trust boundaries

- Cloudflare authenticates callers with a bearer secret.
- Hyperdrive connects to the development Neon branch using the restricted openfooty_cloudflare_worker role.
- The database role can execute the bounded staging function but has no direct canonical-table write grants.
- The SQL staging function limits batches to ten, forces evidence classification to provisional, keeps every observation provisional and never calls promotion.
- Migration 033 revokes PUBLIC execution and grants EXECUTE only to the NOLOGIN role `openfooty_cloudflare_worker` (and to `openfooty_ingest` when it exists). The role holds no table write privilege.
- The Worker does not call promotion functions. HTTP 202 means only that provisional evidence was staged.

## Failure classification

A rejected submission returns 502 with a coarse `reason` (for example `staging_function_missing`, `permission_denied`, `batch_conflict`, `database_unavailable`). The reason carries no SQL text, parameter values, constraint names or database messages. That makes a failed staging smoke test actionable without exposing internals: the deployment was described here as using an "existing" staging function that no migration defined, so for a time every submission failed with an unexplained 502.

## Deployment gates

Configure OPENFOOTY_INGEST_TOKEN as a Worker secret and verify Hyperdrive targets the development branch and restricted role. Run tests and Wrangler dry-run first. Deploy manually; do not configure scheduled collection until authentication, database role and failure handling have passed integration tests. No production/main-branch credentials belong here.
