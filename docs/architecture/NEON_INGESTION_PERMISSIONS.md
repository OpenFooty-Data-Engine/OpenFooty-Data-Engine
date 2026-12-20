# Neon ingestion database permissions

Migrations 004–006 provision the `openfooty_ingest` PostgreSQL **NOLOGIN group role** and a narrowly scoped `SECURITY DEFINER` promotion function.

It grants only the operations required by `NeonIngestionService`:

| Object | Permission |
|---|---|
| `openfooty.sources` | SELECT, INSERT (automatic URL-host attribution only) |
| `openfooty.evidence_records` | SELECT, INSERT, UPDATE(content_sha256) |
| `openfooty.ingestion_batches` | SELECT, INSERT, UPDATE(status) |
| `openfooty.ingestion_batch_items` | SELECT, INSERT |
| `openfooty.ingestion_item_observations` | SELECT, INSERT |\n| `openfooty.promote_ingestion_batch(UUID)` | EXECUTE (migration 006; controlled canonical promotion) |

It receives no direct permissions on canonical football domain tables or `canonical_entity_keys`. It cannot insert/update canonical rows directly, delete records, alter schemas, or access the legacy `public` operational tables. Canonical writes occur only inside the reviewed `SECURITY DEFINER` function, with a pinned search path, batch advisory lock, fixed perimeter-specific SQL, identity registry and canonical change log.

## Runtime login

The group role has no password and cannot log in. The separate `openfooty_app_readonly` NOLOGIN group role receives SELECT only on the `v_prediction_*` views; it has no direct access to canonical base tables and no write privileges. When a deployment is ready, provision a separate login role through the secret manager, grant it membership in `openfooty_ingest`, and store its connection string only in the server's secret environment as `OPENFOOTY_CANONICAL_DATABASE_URL`. Never put that URL in prompts, GitHub source files, CSV batches or client-side configuration.

The source insert only creates/reuses a host-attribution row from the supplied evidence URL; it does not certify or approve the source. The promotion function currently handles all 16 supported packet perimeters, and leaves unresolved dependencies provisional while recording conflicting duplicate identities in `ingestion_conflicts`. The service's SQL remains parameterized and its permitted object names are fixed in code. An externally reachable API is still blocked pending authentication, request limits, observability/redaction, deployment review and an actual runtime identity.

## Verification

Use `has_table_privilege` and `has_schema_privilege` on the development branch to assert the grants. The runtime login and its secret are deliberately not created by this migration.
