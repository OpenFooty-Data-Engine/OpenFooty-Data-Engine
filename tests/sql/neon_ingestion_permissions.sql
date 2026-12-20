-- Read-only assertions for migration 003/004 on an isolated Neon branch.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_ingest') THEN
        RAISE EXCEPTION 'Missing openfooty_ingest group role';
    END IF;
    IF (SELECT rolcanlogin FROM pg_roles WHERE rolname = 'openfooty_ingest') THEN
        RAISE EXCEPTION 'openfooty_ingest must remain NOLOGIN';
    END IF;
    IF NOT has_schema_privilege('openfooty_app_readonly', 'openfooty', 'USAGE') THEN\n        RAISE EXCEPTION 'Read-only app role lacks schema USAGE';\n    END IF;\n    IF NOT has_table_privilege('openfooty_app_readonly', 'openfooty.v_prediction_fixtures', 'SELECT') THEN\n        RAISE EXCEPTION 'Read-only app role cannot select prediction views';\n    END IF;\n    IF has_table_privilege('openfooty_app_readonly', 'openfooty.fixtures', 'SELECT')\n       OR has_table_privilege('openfooty_app_readonly', 'openfooty.fixtures', 'INSERT') THEN\n        RAISE EXCEPTION 'Read-only app role has direct canonical table access';\n    END IF;\n    IF NOT has_schema_privilege('openfooty_ingest', 'openfooty', 'USAGE') THEN
        RAISE EXCEPTION 'Ingestion role lacks schema USAGE';
    END IF;
    IF NOT has_table_privilege('openfooty_ingest', 'openfooty.sources', 'SELECT') THEN
        RAISE EXCEPTION 'Ingestion role cannot read the source registry';
    END IF;
    IF NOT has_table_privilege('openfooty_ingest', 'openfooty.sources', 'INSERT') THEN
        RAISE EXCEPTION 'Ingestion role cannot create automatic source attribution';
    END IF;
    IF NOT has_function_privilege('openfooty_ingest', 'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Ingestion role cannot execute the controlled promotion function';
    END IF;
    IF has_table_privilege('openfooty_ingest', 'openfooty.canonical_entity_keys', 'INSERT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'INSERT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role has direct canonical write privileges';
    END IF;
    IF NOT has_table_privilege('openfooty_ingest', 'openfooty.evidence_records', 'INSERT') THEN
        RAISE EXCEPTION 'Ingestion role cannot insert evidence';
    END IF;
    IF NOT has_table_privilege('openfooty_ingest', 'openfooty.ingestion_item_observations', 'INSERT') THEN
        RAISE EXCEPTION 'Ingestion role cannot stage observations';
    END IF;
    IF NOT has_column_privilege('openfooty_ingest', 'openfooty.ingestion_batches', 'status', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role cannot set batch status';
    END IF;
    IF NOT has_column_privilege('openfooty_ingest', 'openfooty.evidence_records', 'content_sha256', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role lacks evidence upsert privilege';
    END IF;
    IF has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'SELECT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'INSERT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.ingestion_item_observations', 'DELETE')
       OR has_column_privilege('openfooty_ingest', 'openfooty.evidence_records', 'classification', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role has an excessive privilege';
    END IF;
END
$$;
