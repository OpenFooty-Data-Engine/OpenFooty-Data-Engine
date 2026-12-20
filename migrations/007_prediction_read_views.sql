-- OpenFooty migration 007: read-only prediction-facing views and role.
-- The app receives SELECT on views only; no direct canonical table access or writes.
BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='openfooty_app_readonly') THEN
        CREATE ROLE openfooty_app_readonly NOLOGIN;
    END IF;
END
$$;

CREATE OR REPLACE VIEW openfooty.v_prediction_fixtures AS
SELECT f.fixture_id, c.competition_id, c.slug AS competition_key, c.name AS competition_name,
       s.season_id, s.season_key, s.display_name AS season_name,
       f.stage_id, f.round_label, f.home_team_id, ht.canonical_name AS home_team,
       f.away_team_id, away_t.canonical_name AS away_team, f.venue_id, f.neutral_venue,
       f.lifecycle_status, sch.local_kickoff, sch.timezone_name, sch.kickoff_utc,
       sch.schedule_status, sch.observed_at AS schedule_observed_at,
       sch.evidence_id AS schedule_evidence_id
  FROM openfooty.fixtures f
  JOIN openfooty.competition_seasons s ON s.season_id=f.season_id
  JOIN openfooty.competitions c ON c.competition_id=s.competition_id
  JOIN openfooty.teams ht ON ht.team_id=f.home_team_id
  JOIN openfooty.teams away_t ON away_t.team_id=f.away_team_id
  LEFT JOIN openfooty.fixture_schedule_observations sch
    ON sch.fixture_id=f.fixture_id AND sch.is_current=TRUE;

CREATE OR REPLACE VIEW openfooty.v_prediction_results AS
SELECT r.result_id, r.fixture_id, r.home_score, r.away_score, r.result_basis,
       r.valid_at, r.recorded_at, r.evidence_id, e.source_url, e.observed_at
  FROM openfooty.fixture_results r
  JOIN openfooty.evidence_records e ON e.evidence_id=r.evidence_id
 WHERE r.status='accepted' AND r.superseded_at IS NULL;

CREATE OR REPLACE VIEW openfooty.v_prediction_team_statistics AS
SELECT st.team_stat_id, st.fixture_id, st.team_id, t.canonical_name AS team_name,
       d.metric_key, d.display_name AS metric_name, d.value_type, d.unit, d.semantics,
       st.numeric_value, st.valid_at, st.recorded_at, st.evidence_id, e.source_url, e.observed_at
  FROM openfooty.fixture_team_statistics st
  JOIN openfooty.teams t ON t.team_id=st.team_id
  JOIN openfooty.statistic_definitions d ON d.statistic_id=st.statistic_id
  JOIN openfooty.evidence_records e ON e.evidence_id=st.evidence_id
 WHERE st.status='accepted';

CREATE OR REPLACE VIEW openfooty.v_prediction_player_statistics AS
SELECT st.player_stat_id, st.fixture_id, st.player_id, p.canonical_name AS player_name,
       st.team_id, t.canonical_name AS team_name, d.metric_key, d.display_name AS metric_name,
       d.value_type, d.unit, d.semantics, st.numeric_value, st.recorded_at,
       st.evidence_id, e.source_url, e.observed_at
  FROM openfooty.fixture_player_statistics st
  JOIN openfooty.players p ON p.player_id=st.player_id
  LEFT JOIN openfooty.teams t ON t.team_id=st.team_id
  JOIN openfooty.statistic_definitions d ON d.statistic_id=st.statistic_id
  JOIN openfooty.evidence_records e ON e.evidence_id=st.evidence_id
 WHERE st.status='accepted';

CREATE OR REPLACE VIEW openfooty.v_prediction_standings AS
SELECT ss.snapshot_id, ss.season_id, s.season_key, c.slug AS competition_key,
       ss.as_of_at, ss.snapshot_kind, ss.ruleset_version, sr.team_id,
       t.canonical_name AS team_name, sr.played, sr.won, sr.drawn, sr.lost,
       sr.goals_for, sr.goals_against, sr.goal_difference, sr.points,
       sr.official_rank, sr.reconstructed_rank, ss.source_evidence_id,
       e.source_url, e.observed_at
  FROM openfooty.standings_snapshots ss
  JOIN openfooty.competition_seasons s ON s.season_id=ss.season_id
  JOIN openfooty.competitions c ON c.competition_id=s.competition_id
  JOIN openfooty.standing_rows sr ON sr.snapshot_id=ss.snapshot_id
  JOIN openfooty.teams t ON t.team_id=sr.team_id
  JOIN openfooty.evidence_records e ON e.evidence_id=ss.source_evidence_id;

CREATE OR REPLACE VIEW openfooty.v_prediction_tactical_profiles AS
SELECT p.profile_id,p.team_id,t.canonical_name AS team_name,p.season_id,
       s.season_key,p.profile_version,p.profile,p.confidence,p.valid_from,p.valid_to,
       p.recorded_at,p.evidence_id,e.source_url,e.observed_at
  FROM openfooty.team_tactical_profiles p
  JOIN openfooty.teams t ON t.team_id=p.team_id
  LEFT JOIN openfooty.competition_seasons s ON s.season_id=p.season_id
  JOIN openfooty.evidence_records e ON e.evidence_id=p.evidence_id
 WHERE p.status='accepted';

CREATE OR REPLACE VIEW openfooty.v_prediction_tactical_assessments AS
SELECT a.assessment_id,a.team_id,t.canonical_name AS team_name,a.fixture_id,
       d.dimension_key,d.display_name AS dimension_name,a.assessment_value,
       a.confidence,a.method_version,a.assessor,a.valid_from,a.valid_to,
       a.recorded_at,a.evidence_id,e.source_url,e.observed_at
  FROM openfooty.tactical_assessments a
  JOIN openfooty.teams t ON t.team_id=a.team_id
  JOIN openfooty.tactical_dimensions d ON d.dimension_id=a.dimension_id
  JOIN openfooty.evidence_records e ON e.evidence_id=a.evidence_id
 WHERE a.status='accepted';

CREATE OR REPLACE VIEW openfooty.v_prediction_availability AS
SELECT a.availability_event_id,a.player_id,p.canonical_name AS player_name,
       a.team_id,t.canonical_name AS team_name,a.event_type,a.availability_status,
       a.reason,a.expected_return_from,a.expected_return_to,a.valid_from,a.valid_to,
       a.recorded_at,a.evidence_id,e.source_url,e.observed_at
  FROM openfooty.availability_events a
  JOIN openfooty.players p ON p.player_id=a.player_id
  LEFT JOIN openfooty.teams t ON t.team_id=a.team_id
  JOIN openfooty.evidence_records e ON e.evidence_id=a.evidence_id;

CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS
SELECT f.fixture_id, f.competition_key, f.competition_name, f.season_key,
       f.home_team_id, f.home_team, f.away_team_id, f.away_team,
       f.lifecycle_status, f.kickoff_utc, f.schedule_status,
       (f.kickoff_utc IS NOT NULL) AS has_exact_kickoff,
       EXISTS (SELECT 1 FROM openfooty.v_prediction_results r WHERE r.fixture_id=f.fixture_id) AS has_accepted_result,
       (SELECT count(*) FROM openfooty.v_prediction_team_statistics st WHERE st.fixture_id=f.fixture_id) AS team_statistic_count,
       (SELECT count(*) FROM openfooty.v_prediction_player_statistics st WHERE st.fixture_id=f.fixture_id) AS player_statistic_count,
       EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE tp.team_id=f.home_team_id) AS home_tactical_profile_present,
       EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE tp.team_id=f.away_team_id) AS away_tactical_profile_present,
       CASE WHEN f.kickoff_utc IS NULL THEN 'missing_exact_kickoff'
            WHEN NOT EXISTS (SELECT 1 FROM openfooty.v_prediction_team_statistics st WHERE st.fixture_id=f.fixture_id) THEN 'missing_team_statistics'
            WHEN NOT EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE tp.team_id=f.home_team_id)
              OR NOT EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE tp.team_id=f.away_team_id)
              THEN 'missing_tactical_profile'
            ELSE 'core_inputs_present'
       END AS core_input_status
  FROM openfooty.v_prediction_fixtures f;

GRANT USAGE ON SCHEMA openfooty TO openfooty_app_readonly;
GRANT SELECT ON openfooty.v_prediction_fixtures,
    openfooty.v_prediction_results,
    openfooty.v_prediction_team_statistics,
    openfooty.v_prediction_player_statistics,
    openfooty.v_prediction_standings,
    openfooty.v_prediction_tactical_profiles,
    openfooty.v_prediction_tactical_assessments,
    openfooty.v_prediction_availability,
    openfooty.v_prediction_data_readiness
TO openfooty_app_readonly;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('007','Read-only prediction-facing views and application role')
ON CONFLICT (version) DO NOTHING;

COMMIT;
