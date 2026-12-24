-- 048: keep discovery moving across unfinished fixtures and rank official sources correctly.
BEGIN;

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
   ORDER BY md5(d.fixture_id::text || date_trunc('minute',now())::text)
   LIMIT LEAST(GREATEST(COALESCE(p_limit,20),1),30);
$function$;

CREATE OR REPLACE FUNCTION openfooty.get_worker_discovery_sources()
RETURNS TABLE(source_id uuid,source_key text,source_family text,publisher text,base_url text,trust_rank integer)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT s.source_id,s.source_key,s.source_family,s.publisher,s.base_url,
         CASE
           WHEN lower(concat_ws(' ',s.source_family,s.publisher,s.source_key)) ~ '(internal|derived|ai_research|web-results)' THEN 90
           WHEN lower(COALESCE(s.source_family,'')) ~ 'official.*(league|federation|competition)'
             OR lower(COALESCE(s.source_key,'')) LIKE 'official:%'
             OR lower(COALESCE(s.publisher,'')) IN ('uefa','fifa') THEN 1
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

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('048','Rotate unfinished fixture discovery and correct trusted source ranking');
COMMIT;
