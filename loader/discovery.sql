-- Read-only discovery for the OpenFooty bulk loader.
-- Run only against Neon branch rebuild-schema-dev (br-polished-block-biwg82yd).

SELECT table_name, column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'openfooty'
  AND table_name IN (
    'ingestion_batches','ingestion_batch_items','ingestion_item_observations',
    'evidence_records','sources','canonical_entity_keys','canonical_change_log',
    'fixtures','fixture_results','fixture_schedule_observations',
    'fixture_team_statistics','teams','team_aliases'
  )
ORDER BY table_name, ordinal_position;

SELECT p.proname, p.prosecdef, pg_get_functiondef(p.oid) AS definition
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'openfooty'
  AND p.proname IN ('promote_ingestion_batch','canonical_team_id');

SELECT batch_id, status, submitted_by, submitted_at
FROM openfooty.ingestion_batches
WHERE status <> 'accepted'
ORDER BY submitted_at DESC
LIMIT 50;

SELECT fixture_id, count(*) AS accepted_result_count
FROM openfooty.fixture_results
WHERE status = 'accepted'
GROUP BY fixture_id
HAVING count(*) > 1;

SELECT pg_size_pretty(pg_database_size('openfooty')) AS database_size;
