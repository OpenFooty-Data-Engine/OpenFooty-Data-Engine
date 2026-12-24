-- PHASE 0 ONLY: read-only database discovery.
-- Run each query on Neon project red-pond-93820022, database openfooty,
-- branch rebuild-schema-dev (br-polished-block-biwg82yd).
-- Do not run these on the main/parent branch. These statements do not write data.

-- 5.1 Exact columns and defaults for the ingestion/canonical contract.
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

-- 5.2 Full promotion function definition; inspect each perimeter's behaviour.
SELECT pg_get_functiondef(p.oid)
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'openfooty'
  AND p.proname = 'promote_ingestion_batch';

-- 5.3 Security-definer status for the promotion and canonical team resolver.
SELECT proname, prosecdef
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'openfooty'
  AND proname IN ('promote_ingestion_batch','canonical_team_id');

-- 5.4 Existing statistics authority and metric keys.
SELECT * FROM openfooty.source_authority_scopes;
SELECT DISTINCT metric_key FROM openfooty.fixture_team_statistics
ORDER BY metric_key;

-- 5.5 Current database size (also check plan/storage headroom in Neon Console).
SELECT pg_size_pretty(pg_database_size('openfooty')) AS database_size;

-- 5.6 Existing teams and all registered lookup keys.
-- Export the complete result as CSV and provide it for Phase 1 mapping.
SELECT
  t.team_id,
  t.canonical_name,
  t.country_code,
  (
    SELECT array_agg(k.entity_key ORDER BY k.entity_key)
    FROM openfooty.canonical_entity_keys k
    WHERE k.entity_type = 'team'
      AND k.entity_id = t.team_id
  ) AS keys
FROM openfooty.teams t
ORDER BY t.canonical_name;

-- Additional concurrency/safety snapshot requested by this implementation.
SELECT batch_id, status, submitted_by, created_at
FROM openfooty.ingestion_batches
WHERE status <> 'accepted'
ORDER BY created_at DESC
LIMIT 20;

-- Existing duplicate accepted results: report only; do not modify them.
SELECT fixture_id, count(*) AS accepted_result_count
FROM openfooty.fixture_results
WHERE status = 'accepted'
GROUP BY fixture_id
HAVING count(*) > 1
ORDER BY accepted_result_count DESC, fixture_id;
