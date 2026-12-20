-- OpenFooty migration 004: least-privilege ingestion capability role.
-- NOLOGIN group role only. A separate runtime login must be provisioned through
-- the deployment secret manager and granted membership after review.
BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_ingest') THEN
        CREATE ROLE openfooty_ingest NOLOGIN;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA openfooty TO openfooty_ingest;
GRANT SELECT ON openfooty.sources TO openfooty_ingest;
GRANT SELECT, INSERT ON openfooty.evidence_records TO openfooty_ingest;
GRANT UPDATE (content_sha256) ON openfooty.evidence_records TO openfooty_ingest;
GRANT SELECT, INSERT ON openfooty.ingestion_batches TO openfooty_ingest;
GRANT UPDATE (status) ON openfooty.ingestion_batches TO openfooty_ingest;
GRANT SELECT, INSERT ON openfooty.ingestion_batch_items TO openfooty_ingest;
GRANT SELECT, INSERT ON openfooty.ingestion_item_observations TO openfooty_ingest;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('004', 'Least-privilege ingestion group role')
ON CONFLICT (version) DO NOTHING;

COMMIT;
