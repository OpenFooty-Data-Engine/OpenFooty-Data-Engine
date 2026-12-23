# OpenFooty Neon Ingestion Worker

Isolated Cloudflare Worker entry point for evidence-backed AI submissions to the Neon staging function.

## Contract

- GET /healthz returns a non-sensitive liveness response.
- POST /v1/ingest/batches accepts batch_id (UUID) and 1–10 items.
- Each item contains item_key, perimeter, natural_key, candidate_payload and evidence.
- Evidence requires a source_id (UUID), HTTPS URL, at least 20 characters of captured content and method_version. A registered, active source is used as given; an unregistered one is attributed from the evidence host, the same way the canonical ingestion service attributes sources.
- The Worker calls only openfooty.stage_ai_ingestion_batch(uuid,jsonb), defined by `migrations/033_ai_ingestion_staging_function.sql`. The database function enforces the ten-item limit, stores evidence as provisional and keeps every observation provisional.
- The Worker never calls promotion, never marks evidence verified and has no direct table-write privileges.

## Database prerequisites

Migration 033 must be applied to the development branch before the Worker can stage anything. It creates the staging function, revokes PUBLIC execution, and grants EXECUTE to the NOLOGIN role `openfooty_cloudflare_worker`, which is the role Hyperdrive connects as. `tests/sql/neon_ingestion_staging_function.sql` asserts the definition, the grants and the staging contract.

## Failure classification

A rejected submission returns 502 with `error: "staging_failed"`, a generic message, and a coarse `reason`:

| reason | Meaning |
| --- | --- |
| staging_function_missing | Migration 033 has not been applied to the branch |
| permission_denied | The Hyperdrive role lacks EXECUTE or schema USAGE |
| schema_missing / staging_schema_incomplete | The `openfooty` schema or its staging tables are absent |
| reference_not_registered | A referenced row the function needs does not exist |
| batch_conflict | The batch_id was reused with a different payload |
| value_rejected / invalid_value | A field failed a database constraint or cast |
| retryable_conflict | Serialisation or deadlock failure; retry the batch |
| database_unavailable | Connection, pool or shutdown failure |
| rejected | The staging function rejected the batch for a stated precondition |
| unclassified | None of the above |

The reason never contains SQL text, parameter values, constraint names or database messages; those stay in the allowlisted diagnostic log line.

## Cloudflare setup

1. Hyperdrive binding HYPERDRIVE must point to the development Neon branch and restricted openfooty_cloudflare_worker role.
2. Set a high-entropy bearer secret with: wrangler secret put OPENFOOTY_INGEST_TOKEN
3. Keep the secret out of Git, clients, logs and request bodies.
4. Deploy manually to development first. Do not add a Cron Trigger until authentication and integration checks pass.

## Checks

Run npm install, npm test and npm run check from this directory.
A successful HTTP 202 means provisionally staged, not canonically promoted.
