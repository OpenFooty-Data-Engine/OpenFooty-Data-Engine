-- 045: expose result gaps and registered source origins to the independent Worker.
BEGIN;

-- Migration 044 created the kickoff-only shape of this helper. Its return
-- signature must be dropped before the expanded result-aware return shape.
DROP FUNCTION IF EXISTS openfooty.get_worker_discovery_targets(integer);
DROP FUNCTION IF EXISTS openfooty.get_worker_discovery_sources();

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
      (NOT COALESCE(d.has_exact_kickoff,false) AND d.lifecycle_status='scheduled'
       AND NOT EXISTS (
         SELECT 1 FROM openfooty.ingestion_item_observations o
          WHERE o.perimeter='fixture_schedule'
            AND COALESCE(o.natural_key->>'fixture_key',o.natural_key->>'fixture_id') IN (k.entity_key,d.fixture_id::text)
            AND o.promotion_status IN ('provisional','eligible','promoted')
            AND o.created_at > now()-interval '14 days'
       ))
      OR
      (d.lifecycle_status='completed' AND NOT COALESCE(d.has_accepted_result,false)
       AND NOT EXISTS (
         SELECT 1
           FROM openfooty.ingestion_item_observations o
           JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
           JOIN openfooty.sources s ON s.source_id=e.source_id
          WHERE o.perimeter='result'
            AND COALESCE(o.natural_key->>'fixture_key',o.natural_key->>'fixture_id') IN (k.entity_key,d.fixture_id::text)
            AND o.promotion_status IN ('provisional','eligible','promoted')
            AND o.created_at > now()-interval '14 days'
          GROUP BY o.candidate_payload->>'home_score',o.candidate_payload->>'away_score'
         HAVING count(DISTINCT COALESCE(s.source_family,s.publisher,s.source_key)) >= 2
       ))
   )
   ORDER BY CASE WHEN d.lifecycle_status='completed' THEN 0 ELSE 1 END,
            d.competition_key,d.season_key,d.fixture_id
   LIMIT LEAST(GREATEST(COALESCE(p_limit,20),1),30);
$function$;

CREATE FUNCTION openfooty.get_worker_discovery_sources(p_fixture_id uuid)
RETURNS TABLE(source_id uuid, source_key text, source_family text, publisher text, base_url text)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT s.source_id,s.source_key,COALESCE(s.source_family,s.publisher,s.source_key),s.publisher,s.base_url
    FROM openfooty.sources s
   WHERE s.active AND s.base_url IS NOT NULL AND s.base_url LIKE 'https://%'
     AND NOT EXISTS (
       SELECT 1
         FROM openfooty.ingestion_item_observations o
         JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
         JOIN openfooty.canonical_entity_keys k
           ON k.entity_type='fixture'
          AND k.entity_id=p_fixture_id
        WHERE o.perimeter IN ('fixture_schedule','result')
          AND COALESCE(o.natural_key->>'fixture_key',o.natural_key->>'fixture_id') IN (k.entity_key,p_fixture_id::text)
          AND e.source_id=s.source_id
          AND o.created_at > now()-interval '14 days'
     )
   ORDER BY s.source_key;
$function$;

REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_targets(integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_sources(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_targets(integer) TO openfooty_evidence_verifier;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_sources(uuid) TO openfooty_evidence_verifier;

DO $check$
BEGIN
  IF NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_discovery_targets(integer)','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_discovery_sources(uuid)','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.stage_ai_ingestion_batch(uuid,jsonb)','EXECUTE') THEN
    RAISE EXCEPTION 'Discovery role is missing a required function grant';
  END IF;
  IF has_function_privilege('openfooty_evidence_verifier','openfooty.promote_ingestion_batch(uuid)','EXECUTE')
     OR has_function_privilege('openfooty_evidence_verifier','openfooty.promote_verified_ingestion_batch(uuid)','EXECUTE') THEN
    RAISE EXCEPTION 'Discovery role must not receive promotion privileges';
  END IF;
END
$check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('045','Expose corroboration-aware result targets and per-fixture source origins');
COMMIT;
