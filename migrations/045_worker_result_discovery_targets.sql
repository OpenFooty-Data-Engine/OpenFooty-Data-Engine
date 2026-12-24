-- 045: expose result gaps and registered source origins to the independent Worker.
BEGIN;
DROP FUNCTION IF EXISTS openfooty.get_worker_discovery_targets(integer);
CREATE FUNCTION openfooty.get_worker_discovery_targets(p_limit integer DEFAULT 20)
RETURNS TABLE (
  fixture_id uuid,
  fixture_key text,
  competition_name text,
  competition_key text,
  season_key text,
  home_team text,
  away_team text,
  lifecycle_status text,
  need_kickoff boolean,
  need_result boolean
)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT d.fixture_id,
         k.entity_key,
         d.competition_name,
         d.competition_key,
         d.season_key,
         d.home_team,
         d.away_team,
         d.lifecycle_status,
         NOT COALESCE(d.has_exact_kickoff,false),
         d.lifecycle_status='completed' AND NOT COALESCE(d.has_accepted_result,false)
    FROM openfooty.v_prediction_data_readiness_diagnostics d
    JOIN openfooty.canonical_entity_keys k
      ON k.entity_type='fixture' AND k.entity_id=d.fixture_id
   WHERE (
      (NOT COALESCE(d.has_exact_kickoff,false) AND d.lifecycle_status='scheduled')
      OR (d.lifecycle_status='completed' AND NOT COALESCE(d.has_accepted_result,false))
   )
   AND NOT EXISTS (
     SELECT 1
       FROM openfooty.ingestion_item_observations o
      WHERE o.perimeter IN ('fixture_schedule','result')
        AND COALESCE(o.natural_key->>'fixture_key',o.natural_key->>'fixture_id') IN
            (k.entity_key,d.fixture_id::text)
        AND o.promotion_status IN ('provisional','eligible','promoted')
        AND o.created_at > now()-interval '14 days'
   )
   ORDER BY
     CASE WHEN d.lifecycle_status='completed' THEN 0 ELSE 1 END,
     d.competition_key,d.season_key,d.fixture_id
   LIMIT LEAST(GREATEST(COALESCE(p_limit,20),1),30);
$function$;

CREATE OR REPLACE FUNCTION openfooty.get_worker_discovery_sources()
RETURNS TABLE(source_id uuid, source_key text, base_url text)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT s.source_id,s.source_key,s.base_url
    FROM openfooty.sources s
   WHERE s.active AND s.base_url IS NOT NULL
     AND s.base_url LIKE 'https://%'
   ORDER BY s.source_key;
$function$;

REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_targets(integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_sources() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_targets(integer) TO openfooty_evidence_verifier;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_sources() TO openfooty_evidence_verifier;

DO $check$
BEGIN
  IF NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_discovery_targets(integer)','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_discovery_sources()','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.stage_ai_ingestion_batch(uuid,jsonb)','EXECUTE') THEN
    RAISE EXCEPTION 'Discovery role is missing a required function grant';
  END IF;
  IF has_function_privilege('openfooty_evidence_verifier','openfooty.promote_ingestion_batch(uuid)','EXECUTE') THEN
    RAISE EXCEPTION 'Discovery role must not receive promotion privileges';
  END IF;
END
$check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('045','Expose completed-result gaps and source registry to independent Worker');
COMMIT;
