# OpenFooty Neon Ingestion Worker

Isolated Cloudflare Worker entry point for evidence-backed AI submissions to the existing Neon staging function.

## Contract

- GET /healthz returns a non-sensitive liveness response.
- POST /v1/ingest/batches accepts batch_id (UUID) and 1–10 items.
- Each item contains item_key, perimeter, natural_key, candidate_payload and evidence.
- Evidence requires an active Neon source_id, HTTPS URL, at least 20 characters of captured content and method_version.
- The Worker calls only openfooty.stage_ai_ingestion_batch(uuid,jsonb). The database function enforces the ten-item limit and stores evidence as provisional.
- The Worker never calls promotion, never marks evidence verified and has no direct table-write privileges.

## Cloudflare setup

1. Hyperdrive binding HYPERDRIVE must point to the development Neon branch and restricted openfooty_cloudflare_worker role.
2. Set a high-entropy bearer secret with: wrangler secret put OPENFOOTY_INGEST_TOKEN
3. Keep the secret out of Git, clients, logs and request bodies.
4. Deploy manually to development first. Do not add a Cron Trigger until authentication and integration checks pass.

## Checks

Run npm install, npm test and npm run check from this directory.
A successful HTTP 202 means provisionally staged, not canonically promoted.
