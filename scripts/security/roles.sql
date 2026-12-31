-- OpenFooty least-privilege runtime role deployment (Phase 2, WS1).
--
-- Replaces any reliance on the Layerbase "postgres" superuser with a dedicated
-- read-only application login:
--   openfooty_app_readonly (NOLOGIN group) holds ALL grants;
--   openfooty_app_runtime (LOGIN) is the group member the app actually connects
--     with. Password rotation = ALTER ROLE ... PASSWORD (documented in
--     docs/security/runtime_role_rotation_and_deployment.md).
--
-- The app reads only the 13 v_prediction_* views. Those views are SECURITY
-- INVOKER on PostgreSQL 18+ (the Layerbase canonical runs PostgreSQL 19, and
-- migration 007 creates them with a plain CREATE OR REPLACE VIEW), so the
-- invoking role must ALSO hold SELECT on the 19 underlying base tables (derived
-- live from pg_depend). Granting only the views would make the app fail.
--
-- Write paths remain impossible: no INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES
-- grants are issued, the role gets no CREATE on the schema, no sequences, no
-- createrole/createdb/superuser, and PUBLIC EXECUTE on every openfooty function
-- is revoked so SECURITY DEFINER ingestion/promotion functions cannot be called
-- through a "read-only" login.
--
-- This file does NOT alter live credentials by itself. The password placeholder
-- is replaced by scripts/security/apply_runtime_role.py (which reads it from the
-- environment) or edited by the operator before running psql directly. Operator
-- approval is required before this is applied to the production Layerbase
-- database -- this phase only prepares it.
-- ============================================================================
BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_app_readonly') THEN
        CREATE ROLE openfooty_app_readonly NOLOGIN;
    END IF;
END
$$;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'openfooty_app_runtime') THEN
        CREATE ROLE openfooty_app_runtime LOGIN PASSWORD '__RUNTIME_PASSWORD__';
    ELSE
        ALTER ROLE openfooty_app_runtime WITH LOGIN PASSWORD '__RUNTIME_PASSWORD__';
    END IF;
END
$$;

-- ALTER ROLE cannot take IN ROLE; group membership is granted explicitly and is
-- idempotent (re-granting to an existing member is a no-op).
GRANT openfooty_app_readonly TO openfooty_app_runtime;

-- Close the PUBLIC function-execution path on the schema the role can reach.
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA openfooty FROM PUBLIC;

-- Schema usage only; no CREATE (DDL) on openfooty, no public-schema write grants.
GRANT USAGE ON SCHEMA openfooty TO openfooty_app_readonly;

-- The 13 prediction views the app reads.
GRANT SELECT ON openfooty.v_prediction_availability TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_data_readiness TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_data_readiness_diagnostics TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_data_readiness_evidence TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_fixtures TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_player_statistics TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_qualified_team_statistics TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_results TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_standings TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_tactical_assessments TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_tactical_profiles TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_team_statistics TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_team_statistics_conflicts TO openfooty_app_readonly;

-- The 19 base tables reachable only because the views are security-invoker.
GRANT SELECT ON openfooty.availability_events TO openfooty_app_readonly;
GRANT SELECT ON openfooty.competition_seasons TO openfooty_app_readonly;
GRANT SELECT ON openfooty.competitions TO openfooty_app_readonly;
GRANT SELECT ON openfooty.evidence_records TO openfooty_app_readonly;
GRANT SELECT ON openfooty.fixture_player_statistics TO openfooty_app_readonly;
GRANT SELECT ON openfooty.fixture_results TO openfooty_app_readonly;
GRANT SELECT ON openfooty.fixture_schedule_observations TO openfooty_app_readonly;
GRANT SELECT ON openfooty.fixture_team_statistics TO openfooty_app_readonly;
GRANT SELECT ON openfooty.fixtures TO openfooty_app_readonly;
GRANT SELECT ON openfooty.players TO openfooty_app_readonly;
GRANT SELECT ON openfooty.sources TO openfooty_app_readonly;
GRANT SELECT ON openfooty.standing_rows TO openfooty_app_readonly;
GRANT SELECT ON openfooty.standings_snapshots TO openfooty_app_readonly;
GRANT SELECT ON openfooty.statistic_definitions TO openfooty_app_readonly;
GRANT SELECT ON openfooty.tactical_assessments TO openfooty_app_readonly;
GRANT SELECT ON openfooty.tactical_dimensions TO openfooty_app_readonly;
GRANT SELECT ON openfooty.team_identity_merges TO openfooty_app_readonly;
GRANT SELECT ON openfooty.team_tactical_profiles TO openfooty_app_readonly;
GRANT SELECT ON openfooty.teams TO openfooty_app_readonly;

COMMIT;