-- 051: provide source-agnostic fixture context and canonical team aliases to the discovery Worker.
BEGIN;

CREATE OR REPLACE FUNCTION openfooty.get_worker_discovery_match_context(p_fixture_ids uuid[])
RETURNS TABLE(
  fixture_id uuid,
  kickoff_utc timestamptz,
  home_aliases text[],
  away_aliases text[]
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path TO 'pg_catalog','openfooty'
AS $function$
  SELECT f.fixture_id,
         schedule.kickoff_utc,
         COALESCE((
           SELECT array_agg(DISTINCT btrim(a.alias) ORDER BY btrim(a.alias))
             FROM openfooty.team_aliases a
            WHERE a.team_id=f.home_team_id
              AND NULLIF(btrim(a.alias),'') IS NOT NULL
              AND (a.valid_from IS NULL OR schedule.kickoff_utc IS NULL OR a.valid_from<=schedule.kickoff_utc::date)
              AND (a.valid_to IS NULL OR schedule.kickoff_utc IS NULL OR a.valid_to>=schedule.kickoff_utc::date)
              AND NOT EXISTS (
                SELECT 1 FROM openfooty.team_aliases other
                 WHERE lower(btrim(other.alias))=lower(btrim(a.alias))
                   AND other.team_id<>a.team_id
                   AND (other.valid_from IS NULL OR schedule.kickoff_utc IS NULL OR other.valid_from<=schedule.kickoff_utc::date)
                   AND (other.valid_to IS NULL OR schedule.kickoff_utc IS NULL OR other.valid_to>=schedule.kickoff_utc::date)
              )
         ),ARRAY[]::text[]) AS home_aliases,
         COALESCE((
           SELECT array_agg(DISTINCT btrim(a.alias) ORDER BY btrim(a.alias))
             FROM openfooty.team_aliases a
            WHERE a.team_id=f.away_team_id
              AND NULLIF(btrim(a.alias),'') IS NOT NULL
              AND (a.valid_from IS NULL OR schedule.kickoff_utc IS NULL OR a.valid_from<=schedule.kickoff_utc::date)
              AND (a.valid_to IS NULL OR schedule.kickoff_utc IS NULL OR a.valid_to>=schedule.kickoff_utc::date)
              AND NOT EXISTS (
                SELECT 1 FROM openfooty.team_aliases other
                 WHERE lower(btrim(other.alias))=lower(btrim(a.alias))
                   AND other.team_id<>a.team_id
                   AND (other.valid_from IS NULL OR schedule.kickoff_utc IS NULL OR other.valid_from<=schedule.kickoff_utc::date)
                   AND (other.valid_to IS NULL OR schedule.kickoff_utc IS NULL OR other.valid_to>=schedule.kickoff_utc::date)
              )
         ),ARRAY[]::text[]) AS away_aliases
    FROM openfooty.fixtures f
    LEFT JOIN LATERAL (
      SELECT s.kickoff_utc
        FROM openfooty.fixture_schedule_observations s
       WHERE s.fixture_id=f.fixture_id AND s.is_current IS TRUE
       ORDER BY s.observed_at DESC
       LIMIT 1
    ) schedule ON TRUE
   WHERE f.fixture_id=ANY(COALESCE(p_fixture_ids,ARRAY[]::uuid[]));
$function$;

REVOKE ALL ON FUNCTION openfooty.get_worker_discovery_match_context(uuid[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION openfooty.get_worker_discovery_match_context(uuid[]) TO openfooty_evidence_verifier;

DO $check$
BEGIN
  IF NOT has_function_privilege(
    'openfooty_evidence_verifier',
    'openfooty.get_worker_discovery_match_context(uuid[])',
    'EXECUTE'
  ) THEN
    RAISE EXCEPTION 'Worker match-context permission is missing';
  END IF;
END
$check$;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('051','Provide fixture dates and unambiguous team aliases to Worker');

COMMIT;
