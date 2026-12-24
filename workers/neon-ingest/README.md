# OpenFooty Neon Ingestion Worker

Isolated Cloudflare Worker entry point for evidence-backed AI submissions to the existing Neon staging function.

## Contract

- GET `/healthz` returns a non-sensitive liveness response.
- POST `/v1/ingest/batches` accepts `batch_id` (UUID) and 1–10 items.
- Each item contains `item_key`, `perimeter`, `natural_key`, `candidate_payload` and `evidence`.
- Evidence requires an active Neon `source_id`, a safe HTTPS URL (no credentials, IP literal, localhost/.local host or non-standard port), at least 20 characters of captured content and `method_version`.
- Team-statistic quotes may be 12–4,000 characters. The candidate number must match a complete numeric token, and paired home/away claims are checked against the matching team key and side-specific value.
- Request bodies are streamed and capped at 1 MB before the complete payload is buffered.
- The Worker calls only `openfooty.stage_ai_ingestion_batch(uuid,jsonb)`. The database function stores evidence as provisional.
- The Worker never calls promotion, never marks evidence verified and has no direct table or sequence privileges; its database login can execute only the bounded staging function.
Migration 043 is required to revoke the DEV login's existing legacy SELECT grants and future default grants. Until it is applied, the function-only boundary is not yet effective at the database role level.

## Cloudflare setup

1. Hyperdrive binding `HYPERDRIVE` must point to the development Neon branch and restricted `openfooty_cloudflare_worker` role.
2. Set a high-entropy bearer secret with `wrangler secret put OPENFOOTY_INGEST_TOKEN`.
3. Keep the secret out of Git, clients, logs and request bodies.
4. Deploy manually to development first. Do not add a Cron Trigger until authentication and integration checks pass.

## Checks

Run `npm install`, `npm test` and `npm run check` from this directory.

The manual smoke workflow checks liveness and verifies that an invalid bearer token is rejected before database access. It intentionally does not submit fabricated football data. A successful HTTP 202 from the ingestion endpoint means provisionally staged, not canonically promoted.
