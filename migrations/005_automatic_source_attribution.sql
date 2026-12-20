-- OpenFooty migration 005: allow automatic evidence-source attribution.
-- Sources are created from the HTTPS URL supplied with each AI research record.
-- This is attribution metadata only; it is not a provider approval or allowlist.
BEGIN;

GRANT INSERT ON openfooty.sources TO openfooty_ingest;

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('005', 'Automatic source attribution for AI research submissions')
ON CONFLICT (version) DO NOTHING;

COMMIT;
