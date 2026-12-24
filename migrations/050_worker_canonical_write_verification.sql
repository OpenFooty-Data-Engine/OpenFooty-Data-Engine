-- 050: verify every Worker population result against the canonical tables after promotion.
BEGIN;

CREATE OR REPLACE FUNCTION openfooty.verify_worker_discovery_batch(p_batch_id uuid)
RETURNS TABLE(
  item_key text,
  perimeter text,
  promotion_status text,
  canonical_verified boolean
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT i.item_key,
         i.perimeter,
         o.promotion_status,
         CASE i.perimeter
           WHEN 'result' THEN EXISTS (
             SELECT 1
               FROM openfooty.canonical_entity_keys k
               JOIN openfooty.fixture_results r ON r.fixture_id=k.entity_id
              WHERE k.entity_type='fixture'
                AND k.entity_key=i.natural_key->>'fixture_key'
                AND r.result_basis=COALESCE(i.natural_key->>'result_basis','full_time')
                AND r.home_score=NULLIF(o.candidate_payload->>'home_score','')::smallint
                AND r.away_score=NULLIF(o.candidate_payload->>'away_score','')::smallint
                AND r.status='accepted'
                AND r.superseded_at IS NULL
           )
           WHEN 'fixture_schedule' THEN EXISTS (
             SELECT 1
               FROM openfooty.canonical_entity_keys k
               JOIN openfooty.fixture_schedule_observations s ON s.fixture_id=k.entity_id
              WHERE k.entity_type='fixture'
                AND k.entity_key=i.natural_key->>'fixture_key'
                AND s.kickoff_utc=NULLIF(o.candidate_payload->>'kickoff_utc','')::timestamptz
                AND s.is_current IS TRUE
           )
           WHEN 'fixture' THEN EXISTS (
             SELECT 1
               FROM openfooty.canonical_entity_keys k
               JOIN openfooty.fixtures f ON f.fixture_id=k.entity_id
              WHERE k.entity_type='fixture'
                AND k.entity_key=i.natural_key->>'fixture_key'
           )
           ELSE FALSE
         END AS canonical_verified
    FROM openfooty.ingestion_batch_items i
    JOIN openfooty.ingestion_item_observations o ON o.batch_item_id=i.batch_item_id
   WHERE i.batch_id=p_batch_id
   ORDER BY i.created_at,i.item_key;
$function$;

REVOKE ALL ON FUNCTION openfooty.verify_worker_discovery_batch(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.verify_worker_discovery_batch(uuid) TO openfooty_evidence_verifier;

DO $check$
BEGIN
  IF NOT has_function_privilege(
    'openfooty_evidence_verifier',
    'openfooty.verify_worker_discovery_batch(uuid)',
    'EXECUTE'
  ) THEN
    RAISE EXCEPTION 'Worker canonical verification permission is missing';
  END IF;
END
$check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('050','Verify Worker population results against canonical tables');

COMMIT;
