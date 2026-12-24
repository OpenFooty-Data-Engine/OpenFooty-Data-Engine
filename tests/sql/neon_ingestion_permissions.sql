-- Read-only assertions for the current staging-only ingestion security model.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='043') THEN
        RAISE EXCEPTION 'Apply migration 043 before running current Cloudflare permission assertions';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_ingest') THEN
        RAISE EXCEPTION 'Missing openfooty_ingest group role';
    END IF;
    IF (SELECT rolcanlogin FROM pg_roles WHERE rolname = 'openfooty_ingest') THEN
        RAISE EXCEPTION 'openfooty_ingest must remain NOLOGIN';
    END IF;
    IF NOT has_schema_privilege('openfooty_app_readonly', 'openfooty', 'USAGE') THEN
        RAISE EXCEPTION 'Read-only app role lacks schema USAGE';
    END IF;
    IF NOT has_table_privilege('openfooty_app_readonly', 'openfooty.v_prediction_fixtures', 'SELECT') THEN
        RAISE EXCEPTION 'Read-only app role cannot select prediction views';
    END IF;
    IF has_table_privilege('openfooty_app_readonly', 'openfooty.fixtures', 'SELECT')
       OR has_table_privilege('openfooty_app_readonly', 'openfooty.fixtures', 'INSERT') THEN
        RAISE EXCEPTION 'Read-only app role has direct canonical table access';
    END IF;
    IF NOT has_schema_privilege('openfooty_ingest', 'openfooty', 'USAGE') THEN
        RAISE EXCEPTION 'Ingestion role lacks schema USAGE';
    END IF;
    IF NOT has_table_privilege('openfooty_ingest', 'openfooty.sources', 'SELECT')
       OR NOT has_table_privilege('openfooty_ingest', 'openfooty.sources', 'INSERT') THEN
        RAISE EXCEPTION 'Ingestion role cannot stage source attribution';
    END IF;
    IF has_function_privilege('openfooty_ingest', 'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
       OR has_function_privilege('openfooty_ingest', 'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Ingestion group must not execute a canonical promotion function';
    END IF;
    IF has_table_privilege('openfooty_ingest', 'openfooty.canonical_entity_keys', 'INSERT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'INSERT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role has direct canonical write privileges';
    END IF;
    IF NOT has_table_privilege('openfooty_ingest', 'openfooty.evidence_records', 'INSERT')
       OR NOT has_table_privilege('openfooty_ingest', 'openfooty.ingestion_item_observations', 'INSERT') THEN
        RAISE EXCEPTION 'Ingestion role cannot stage evidence and observations';
    END IF;
    IF NOT has_column_privilege('openfooty_ingest', 'openfooty.ingestion_batches', 'status', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role cannot mark a batch staged';
    END IF;
    IF has_table_privilege('openfooty_ingest', 'openfooty.fixtures', 'SELECT')
       OR has_table_privilege('openfooty_ingest', 'openfooty.ingestion_item_observations', 'DELETE')
       OR has_column_privilege('openfooty_ingest', 'openfooty.evidence_records', 'classification', 'UPDATE') THEN
        RAISE EXCEPTION 'Ingestion role has an excessive privilege';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_ingest_runtime')
       AND (has_function_privilege('openfooty_ingest_runtime', 'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
         OR has_function_privilege('openfooty_ingest_runtime', 'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE')) THEN
        RAISE EXCEPTION 'Python runtime still has a promotion capability';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_ingestion_worker')
       AND has_function_privilege('openfooty_ingestion_worker', 'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Legacy ingestion login still has verified-promotion capability';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_cloudflare_worker')
       AND (has_function_privilege('openfooty_cloudflare_worker', 'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE')
         OR has_function_privilege('openfooty_cloudflare_worker', 'openfooty.promote_verified_ingestion_batch(uuid)', 'EXECUTE')
         OR has_function_privilege('openfooty_cloudflare_worker', 'openfooty.promote_verified_team_statistic_candidate_group(uuid)', 'EXECUTE')) THEN
        RAISE EXCEPTION 'Cloudflare Worker still has a promotion capability';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_cloudflare_worker')
       AND NOT has_function_privilege('openfooty_cloudflare_worker', 'openfooty.stage_ai_ingestion_batch(uuid,jsonb)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Cloudflare Worker lost its staging-only function';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_cloudflare_worker')
       AND (NOT has_schema_privilege('openfooty_cloudflare_worker','openfooty','USAGE')
         OR has_schema_privilege('openfooty_cloudflare_worker','openfooty','CREATE')) THEN
        RAISE EXCEPTION 'Cloudflare Worker has an invalid schema privilege';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_proc p
        JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname='openfooty' AND p.prosecdef
          AND p.oid <> 'openfooty.stage_ai_ingestion_batch(uuid,jsonb)'::regprocedure
          AND has_function_privilege('openfooty_cloudflare_worker',p.oid,'EXECUTE')
    ) THEN
        RAISE EXCEPTION 'Cloudflare Worker can execute an unexpected SECURITY DEFINER function';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_default_acl d
        CROSS JOIN LATERAL aclexplode(d.defaclacl) acl
        WHERE acl.grantee='openfooty_cloudflare_worker'::regrole
    ) THEN
        RAISE EXCEPTION 'Cloudflare Worker has default privileges on future objects';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_cloudflare_worker')
       AND (has_table_privilege('openfooty_cloudflare_worker', 'openfooty.fixtures', 'INSERT')
         OR has_table_privilege('openfooty_cloudflare_worker', 'openfooty.fixtures', 'UPDATE')
         OR has_table_privilege('openfooty_cloudflare_worker', 'openfooty.fixture_team_statistics', 'INSERT')
         OR has_table_privilege('openfooty_cloudflare_worker', 'openfooty.fixture_team_statistics', 'UPDATE')) THEN
        RAISE EXCEPTION 'Cloudflare Worker has direct canonical write privileges';
    END IF;
    IF EXISTS (
        SELECT 1
          FROM pg_class c
          JOIN pg_namespace n ON n.oid=c.relnamespace
         WHERE n.nspname='openfooty'
           AND c.relkind IN ('r','p','v','m','f')
           AND (
                has_table_privilege('openfooty_cloudflare_worker',c.oid,'SELECT')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'INSERT')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'UPDATE')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'DELETE')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'TRUNCATE')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'REFERENCES')
             OR has_table_privilege('openfooty_cloudflare_worker',c.oid,'TRIGGER')
           )
    ) THEN
        RAISE EXCEPTION 'Cloudflare Worker has effective direct table read access';
    END IF;
    IF EXISTS (
        SELECT 1
          FROM pg_class c
          JOIN pg_namespace n ON n.oid=c.relnamespace
         WHERE n.nspname='openfooty' AND c.relkind='S'
           AND (has_sequence_privilege('openfooty_cloudflare_worker',c.oid,'USAGE')
             OR has_sequence_privilege('openfooty_cloudflare_worker',c.oid,'SELECT')
             OR has_sequence_privilege('openfooty_cloudflare_worker',c.oid,'UPDATE'))
    ) THEN
        RAISE EXCEPTION 'Cloudflare Worker has effective sequence privileges';
    END IF;
    IF NOT has_function_privilege('openfooty_owner', 'openfooty.promote_ingestion_batch(uuid)', 'EXECUTE') THEN
        RAISE EXCEPTION 'Owner promotion capability unexpectedly removed';
    END IF;
END
$$;
