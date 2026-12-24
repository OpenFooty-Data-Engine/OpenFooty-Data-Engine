# Cloudflare-to-Neon ingestion Worker

The isolated implementation lives in `workers/neon-ingest/`. It exposes an authenticated JSON endpoint and forwards evidence-bound packets to the existing Neon staging function.

## Trust boundaries

- Cloudflare authenticates callers with a bearer secret.
- The live DEV Hyperdrive configuration `openfooty-neon-ingest-dev` connects as `openfooty_cloudflare_worker`.
- That login invokes only `openfooty.stage_ai_ingestion_batch(uuid,jsonb)`, a SECURITY DEFINER function owned by `openfooty_owner`.
- The staging function validates the batch envelope, checks that the source is active, stores captured evidence and forces provisional classification.
- The Worker does not call promotion functions. HTTP 202 means only that provisional evidence was staged.
- Migration 043 removes the Cloudflare login's unnecessary direct table/sequence privileges and default grants. After that migration, the login retains schema USAGE and staging-function EXECUTE only.
- The Worker rejects unsafe HTTPS URLs, mismatched team-side numeric claims, numeric substrings and oversized request bodies before staging.

## Deployment gates

Configure `OPENFOOTY_INGEST_TOKEN` as a Worker secret and verify Hyperdrive targets the development branch and restricted role. Run both Worker test suites and Wrangler dry-run first. Deploy manually; do not configure scheduled collection until authentication, database role and failure handling have passed integration tests.

The current DEV role still has legacy direct SELECT grants until migration 043 is applied. Apply and verify migration 043 before treating the function-only database boundary as complete. No production/main-branch credentials belong here.
