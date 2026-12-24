-- 049: only use new-fixture discovery after existing core data gaps are clear.
BEGIN;

CREATE OR REPLACE FUNCTION openfooty.get_worker_has_other_gaps()
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT EXISTS (
    SELECT 1
      FROM openfooty.v_prediction_data_readiness_diagnostics d
     WHERE d.lifecycle_status='completed'
       AND (
         NOT COALESCE(d.home_statistics_ready,false)
         OR NOT COALESCE(d.away_statistics_ready,false)
         OR NOT COALESCE(d.home_tactics_ready,false)
         OR NOT COALESCE(d.away_tactics_ready,false)
         OR COALESCE(d.player_statistic_count,0)=0
       )
  );
$function$;

REVOKE ALL ON FUNCTION openfooty.get_worker_has_other_gaps() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_has_other_gaps() TO openfooty_evidence_verifier;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('049','Gate new fixture discovery on all core data readiness gaps');
COMMIT;
