-- 044: give the scheduled discovery Worker a bounded view of gaps and staging-only access.
BEGIN;
DO $preflight$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='043') THEN
    RAISE EXCEPTION 'Migration 044 requires migration 043';
  END IF;
  IF EXISTS (SELECT 1 FROM openfooty.schema_migrations WHERE version='044') THEN
    RAISE EXCEPTION 'Migration 044 is already recorded';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_evidence_verifier') THEN
    RAISE EXCEPTION 'openfooty_evidence_verifier role is missing';
  END IF;
END
$preflight$;

CREATE OR REPLACE FUNCTION openfooty.get_worker_discovery_targets(p_limit integer DEFAULT 20)
RETURNS TABLE (
  fixture_id uuid,
  competition_name text,
  competition_key text,
  season_key text,
  home_team text,
  away_team text,
  need_kickoff boolean,
  need_result boolean
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT d.fixture_id,
         d.competition_name,
         d.competition_key,
         d.season_key,
         d.home_team,
         d.away_team,
         NOT COALESCE(d.has_exact_kickoff,false),
         NOT COALESCE(d.has_accepted_result,false)
    FROM openfooty.v_prediction_data_readiness_diagnostics d
   WHERE NOT COALESCE(d.has_exact_kickoff,false)
     AND NOT EXISTS (
       SELECT 1 FROM openfooty.ingestion_item_observations o
        WHERE o.perimeter='fixture_schedule'
          AND o.natural_key->>'fixture_id'=d.fixture_id::text
          AND o.promotion_status IN ('provisional','eligible','promoted')
     )
   ORDER BY
     CASE WHEN NOT COALESCE(d.has_exact_kickoff,false) THEN 0 ELSE 1 END,
     d.competition_key,d.season_key,d.fixture_id
   LIMIT LEAST(GREATEST(COALESCE(p_limit,20),1),30);
$function$;

REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_targets(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_targets(integer) TO openfooty_evidence_verifier;

-- Staging only: this function validates source registration and stores immutable
-- provisional evidence. It does not grant direct table writes or promotion.
GRANT EXECUTE ON FUNCTION openfooty.stage_ai_ingestion_batch(uuid,jsonb) TO openfooty_evidence_verifier;

DO $postflight$
BEGIN
  IF NOT has_function_privilege('openfooty_evidence_verifier',
       'openfooty.get_worker_discovery_targets(integer)','EXECUTE')
     OR NOT has_function_privilege('openfooty_evidence_verifier',
       'openfooty.stage_ai_ingestion_batch(uuid,jsonb)','EXECUTE') THEN
    RAISE EXCEPTION 'Discovery Worker function grants are incomplete';
  END IF;
  IF has_function_privilege('openfooty_evidence_verifier',
       'openfooty.promote_ingestion_batch(uuid)','EXECUTE')
     OR has_function_privilege('openfooty_evidence_verifier',
       'openfooty.promote_verified_ingestion_batch(uuid)','EXECUTE') THEN
    RAISE EXCEPTION 'Discovery Worker must not have canonical promotion privileges';
  END IF;
END
$postflight$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('044','Bounded Worker discovery targets and provisional staging access');
COMMIT;
