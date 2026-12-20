# Neon ingestion database permissions

Migration 004 provisions the `openfooty_ingest` PostgreSQL **NOLOGIN group role**.

It grants only the operations required by `NeonIngestionService`:

| Object | Permission |
|---|---|
| `openfooty.sources` | SELECT, INSERT (automatic URL-host attribution only) |
| `openfooty.evidence_records` | SELECT, INSERT, UPDATE(content_sha256) |
| `openfooty.ingestion_batches` | SELECT, INSERT, UPDATE(status) |
| `openfooty.ingestion_batch_items` | SELECT, INSERT |
| `openfooty.ingestion_item_observations` | SELECT, INSERT |

It receives no permissions on the canonical football domain tables (fixtures, results, statistics, standings, tactical assessments, availability, etc.). It cannot promote observations, delete records, alter schemas, or access the legacy `public` operational tables.

## Runtime login

The group role has no password and cannot log in. When a deployment is ready, provision a separate login role through the secret manager, grant it membership in `openfooty_ingest`, and store its connection string only in the server's secret environment as `OPENFOOTY_CANONICAL_DATABASE_URL`. Never put that URL in prompts, GitHub source files, CSV batches or client-side configuration.

The source insert only creates/reuses a host-attribution row from the supplied evidence URL; it does not certify or approve the source. The service's SQL remains parameterized and its permitted object names are fixed in code. An externally reachable API is still blocked pending authentication, request limits, observability/redaction, deployment review and an actual runtime identity.

## Verification

Use `has_table_privilege` and `has_schema_privilege` on the development branch to assert the grants. The runtime login and its secret are deliberately not created by this migration.
