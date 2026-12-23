# Cloudflare-to-Neon ingestion Worker

The isolated implementation lives in workers/neon-ingest/. It exposes an authenticated JSON endpoint and forwards evidence-bound packets to the existing Neon staging function.

## Trust boundaries

- Cloudflare authenticates callers with a bearer secret.
- Hyperdrive connects to the development Neon branch using the restricted openfooty_cloudflare_worker role.
- The database role can execute the bounded staging function but has no direct canonical-table write grants.
- The SQL staging function limits batches to ten and forces evidence classification to provisional.
- The Worker does not call promotion functions. HTTP 202 means only that provisional evidence was staged.

## Deployment gates

Configure OPENFOOTY_INGEST_TOKEN as a Worker secret and verify Hyperdrive targets the development branch and restricted role. Run tests and Wrangler dry-run first. Deploy manually; do not configure scheduled collection until authentication, database role and failure handling have passed integration tests. No production/main-branch credentials belong here.
