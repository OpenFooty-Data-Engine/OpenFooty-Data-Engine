-- 046: simplify discovery into one Worker operation: find gaps, search trusted sources, save canonical records.
BEGIN;

-- Do not block an unfinished record merely because an earlier attempt left a provisional observation.
CREATE OR REPLACE FUNCTION openfooty.get_worker_discovery_targets(p_limit integer DEFAULT 20)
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
  SELECT d.fixture_id,k.entity_key,d.competition_name,d.competition_key,d.season_key,
         d.home_team,d.away_team,d.lifecycle_status,
         NOT COALESCE(d.has_exact_kickoff,false),
         d.lifecycle_status='completed' AND NOT COALESCE(d.has_accepted_result,false)
    FROM openfooty.v_prediction_data_readiness_diagnostics d
    JOIN openfooty.canonical_entity_keys k
      ON k.entity_type='fixture' AND k.entity_id=d.fixture_id
   WHERE (d.lifecycle_status='completed' AND NOT COALESCE(d.has_accepted_result,false))
      OR (d.lifecycle_status='scheduled' AND NOT COALESCE(d.has_exact_kickoff,false))
   ORDER BY CASE WHEN d.lifecycle_status='completed' THEN 0 ELSE 1 END,
            d.competition_key,d.season_key,d.fixture_id
   LIMIT LEAST(GREATEST(COALESCE(p_limit,20),1),30);
$function$;


CREATE OR REPLACE FUNCTION openfooty.get_worker_new_fixture_targets(p_limit integer DEFAULT 8)
RETURNS TABLE(competition_name text,competition_key text,season_key text,display_name text,teams jsonb)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT c.name,c.slug,cs.season_key,cs.display_name,
         (SELECT jsonb_agg(jsonb_build_object('team_key',k.entity_key,'team_name',t.canonical_name)
                           ORDER BY t.canonical_name)
            FROM openfooty.team_season_memberships m
            JOIN openfooty.teams t ON t.team_id=m.team_id
            JOIN openfooty.canonical_entity_keys k ON k.entity_type='team' AND k.entity_id=t.team_id
           WHERE m.season_id=cs.season_id
             AND m.membership_status IN ('participant','qualified')) AS teams
    FROM openfooty.competition_seasons cs
    JOIN openfooty.competitions c ON c.competition_id=cs.competition_id
   WHERE cs.status='active'
     AND (SELECT count(DISTINCT m.team_id) FROM openfooty.team_season_memberships m
           WHERE m.season_id=cs.season_id AND m.membership_status IN ('participant','qualified')) >= 2
   ORDER BY md5(cs.season_key || date_trunc('hour',now())::text),c.slug
   LIMIT LEAST(GREATEST(COALESCE(p_limit,8),1),8);
$function$;

DROP FUNCTION IF EXISTS openfooty.get_worker_discovery_sources();
CREATE FUNCTION openfooty.get_worker_discovery_sources()
RETURNS TABLE(source_id uuid,source_key text,source_family text,publisher text,base_url text,trust_rank integer)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT s.source_id,s.source_key,s.source_family,s.publisher,s.base_url,
         CASE
           WHEN lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) ~ '(internal|derived|ai_research|web-results)' THEN 90
           WHEN lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) ~ '(official.*(league|federation|competition)|uefa|fifa|premier league|laliga|serie a|bundesliga|ligue 1)' THEN 1
           WHEN lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) LIKE '%official%' THEN 2
           WHEN lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) ~ '(espn|fbref|fotmob|sofascore|football-data|match_statistics|sports_results)' THEN 3
           WHEN lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) ~ '(openfootball|fixture_download)' THEN 4
           ELSE 10
         END AS trust_rank
    FROM openfooty.sources s
   WHERE s.active AND s.base_url LIKE 'https://%'
     AND lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) !~ '(internal|derived|ai_research|web-results)'
   ORDER BY trust_rank,s.source_key;
$function$;

-- One narrow call performs the existing evidence capture and canonical promotion.
-- The Worker receives no direct table write grants and no general promotion grant.
CREATE OR REPLACE FUNCTION openfooty.save_worker_discovery_batch(p_batch_id uuid,p_items jsonb)
RETURNS TABLE(item_key text,perimeter text,promotion_status text,outcome_code text,outcome_detail text)
LANGUAGE plpgsql SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
BEGIN
  PERFORM 1 FROM openfooty.stage_ai_ingestion_batch(p_batch_id,p_items);
  RETURN QUERY SELECT * FROM openfooty.promote_ingestion_batch(p_batch_id);
END;
$function$;

REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_targets(integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_sources() FROM PUBLIC;
REVOKE ALL ON FUNCTION openfooty.get_worker_new_fixture_targets(integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION openfooty.save_worker_discovery_batch(uuid,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_targets(integer) TO openfooty_evidence_verifier;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_sources() TO openfooty_evidence_verifier;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_new_fixture_targets(integer) TO openfooty_evidence_verifier;
GRANT EXECUTE ON FUNCTION openfooty.save_worker_discovery_batch(uuid,jsonb) TO openfooty_evidence_verifier;

-- Remove direct staging/promotion permissions: the Worker uses the single save operation above.
REVOKE EXECUTE ON FUNCTION openfooty.stage_ai_ingestion_batch(uuid,jsonb) FROM openfooty_evidence_verifier;
REVOKE EXECUTE ON FUNCTION openfooty.promote_ingestion_batch(uuid) FROM openfooty_evidence_verifier;
REVOKE EXECUTE ON FUNCTION openfooty.promote_verified_ingestion_batch(uuid) FROM openfooty_evidence_verifier;

DO $check$
BEGIN
  IF NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_discovery_targets(integer)','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_discovery_sources()','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.save_worker_discovery_batch(uuid,jsonb)','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier','openfooty.get_worker_new_fixture_targets(integer)','EXECUTE') THEN
    RAISE EXCEPTION 'Single Worker discovery permissions are incomplete';
  END IF;
  IF has_function_privilege('openfooty_evidence_verifier','openfooty.stage_ai_ingestion_batch(uuid,jsonb)','EXECUTE')
     OR has_function_privilege('openfooty_evidence_verifier','openfooty.promote_ingestion_batch(uuid)','EXECUTE') THEN
    RAISE EXCEPTION 'Worker must use only the single save operation';
  END IF;
END
$check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('046','Single Worker trusted-source discovery and direct canonical population');
COMMIT;
