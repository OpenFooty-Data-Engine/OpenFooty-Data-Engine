-- OpenFooty migration 008: pre-match historical-input readiness.
-- Readiness for a future fixture must inspect each club's prior completed matches,
-- not demand statistics for the fixture being predicted.
BEGIN;

CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS
SELECT
    f.fixture_id,
    f.competition_key,
    f.competition_name,
    f.season_key,
    f.home_team_id,
    f.home_team,
    f.away_team_id,
    f.away_team,
    f.lifecycle_status,
    f.kickoff_utc,
    f.schedule_status,
    (f.kickoff_utc IS NOT NULL) AS has_exact_kickoff,
    EXISTS (
        SELECT 1
          FROM openfooty.v_prediction_results r
         WHERE r.fixture_id=f.fixture_id
    ) AS has_accepted_result,
    (
        SELECT count(*)
          FROM openfooty.v_prediction_team_statistics st
         WHERE st.fixture_id=f.fixture_id
    ) AS team_statistic_count,
    (
        SELECT count(*)
          FROM openfooty.v_prediction_player_statistics st
         WHERE st.fixture_id=f.fixture_id
    ) AS player_statistic_count,
    EXISTS (
        SELECT 1
          FROM openfooty.v_prediction_tactical_profiles tp
         WHERE tp.team_id=f.home_team_id
           AND (tp.season_key=f.season_key OR tp.season_key IS NULL)
    ) AS home_tactical_profile_present,
    EXISTS (
        SELECT 1
          FROM openfooty.v_prediction_tactical_profiles tp
         WHERE tp.team_id=f.away_team_id
           AND (tp.season_key=f.season_key OR tp.season_key IS NULL)
    ) AS away_tactical_profile_present,
    CASE
        WHEN f.kickoff_utc IS NULL THEN 'missing_exact_kickoff'
        WHEN COALESCE(home_history.result_matches,0)<10
          OR COALESCE(away_history.result_matches,0)<10
            THEN 'insufficient_recent_history'
        WHEN COALESCE(home_history.stat_matches,0)<10
          OR COALESCE(away_history.stat_matches,0)<10
            THEN 'insufficient_recent_statistics'
        WHEN NOT EXISTS (
            SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp
             WHERE tp.team_id=f.home_team_id
               AND (tp.season_key=f.season_key OR tp.season_key IS NULL)
        ) OR NOT EXISTS (
            SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp
             WHERE tp.team_id=f.away_team_id
               AND (tp.season_key=f.season_key OR tp.season_key IS NULL)
        ) THEN 'missing_tactical_profile'
        ELSE 'core_inputs_present'
    END AS core_input_status,
    COALESCE(home_history.result_matches,0)::bigint AS home_last10_result_matches,
    COALESCE(home_history.stat_matches,0)::bigint AS home_last10_stat_matches,
    COALESCE(away_history.result_matches,0)::bigint AS away_last10_result_matches,
    COALESCE(away_history.stat_matches,0)::bigint AS away_last10_stat_matches
FROM openfooty.v_prediction_fixtures f
LEFT JOIN LATERAL (
    SELECT
        count(*)::bigint AS result_matches,
        count(*) FILTER (WHERE recent.metric_count>=5)::bigint AS stat_matches
    FROM (
        SELECT
            prior.fixture_id,
            count(DISTINCT prior_stats.metric_key) AS metric_count
        FROM openfooty.v_prediction_fixtures prior
        JOIN openfooty.v_prediction_results prior_result
          ON prior_result.fixture_id=prior.fixture_id
        LEFT JOIN openfooty.v_prediction_team_statistics prior_stats
          ON prior_stats.fixture_id=prior.fixture_id
         AND prior_stats.team_id=f.home_team_id
        WHERE prior.season_key=f.season_key
          AND prior.kickoff_utc<f.kickoff_utc
          AND (prior.home_team_id=f.home_team_id OR prior.away_team_id=f.home_team_id)
        GROUP BY prior.fixture_id,prior.kickoff_utc
        ORDER BY prior.kickoff_utc DESC
        LIMIT 10
    ) recent
) home_history ON TRUE
LEFT JOIN LATERAL (
    SELECT
        count(*)::bigint AS result_matches,
        count(*) FILTER (WHERE recent.metric_count>=5)::bigint AS stat_matches
    FROM (
        SELECT
            prior.fixture_id,
            count(DISTINCT prior_stats.metric_key) AS metric_count
        FROM openfooty.v_prediction_fixtures prior
        JOIN openfooty.v_prediction_results prior_result
          ON prior_result.fixture_id=prior.fixture_id
        LEFT JOIN openfooty.v_prediction_team_statistics prior_stats
          ON prior_stats.fixture_id=prior.fixture_id
         AND prior_stats.team_id=f.away_team_id
        WHERE prior.season_key=f.season_key
          AND prior.kickoff_utc<f.kickoff_utc
          AND (prior.home_team_id=f.away_team_id OR prior.away_team_id=f.away_team_id)
        GROUP BY prior.fixture_id,prior.kickoff_utc
        ORDER BY prior.kickoff_utc DESC
        LIMIT 10
    ) recent
) away_history ON TRUE;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('008','Pre-match readiness based on each team last ten completed matches')
ON CONFLICT (version) DO NOTHING;

COMMIT;
