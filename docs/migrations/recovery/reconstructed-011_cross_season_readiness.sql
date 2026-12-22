-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the 010 baseline and the 012 recovery snapshot.
-- Intent: cross-season last-10 history; require at least three stat-bearing matches.
CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS
WITH accepted_fixtures AS (
    SELECT DISTINCT fixture_id FROM openfooty.v_prediction_results
), team_metrics AS (
    SELECT st.fixture_id,st.team_id,COUNT(DISTINCT d.metric_key)::integer AS metric_count
    FROM openfooty.fixture_team_statistics st
    JOIN openfooty.statistic_definitions d ON d.statistic_id=st.statistic_id
    WHERE st.status='accepted'
    GROUP BY st.fixture_id,st.team_id
), appearances AS (
    SELECT f.fixture_id,f.kickoff_utc,f.home_team_id AS team_id,COALESCE(ms.metric_count,0) AS metric_count
    FROM openfooty.v_prediction_fixtures f
    JOIN accepted_fixtures ar USING(fixture_id)
    LEFT JOIN team_metrics ms ON ms.fixture_id=f.fixture_id AND ms.team_id=f.home_team_id
    WHERE f.kickoff_utc IS NOT NULL
    UNION ALL
    SELECT f.fixture_id,f.kickoff_utc,f.away_team_id AS team_id,COALESCE(ms.metric_count,0) AS metric_count
    FROM openfooty.v_prediction_fixtures f
    JOIN accepted_fixtures ar USING(fixture_id)
    LEFT JOIN team_metrics ms ON ms.fixture_id=f.fixture_id AND ms.team_id=f.away_team_id
    WHERE f.kickoff_utc IS NOT NULL
), history AS (
    SELECT a.fixture_id,a.kickoff_utc,a.team_id,a.metric_count,
           COUNT(*) OVER (PARTITION BY a.team_id ORDER BY a.kickoff_utc,a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS result_matches,
           COUNT(*) FILTER (WHERE a.metric_count>=5) OVER (PARTITION BY a.team_id ORDER BY a.kickoff_utc,a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS stat_matches,
           LEAD(a.kickoff_utc) OVER (PARTITION BY a.team_id ORDER BY a.kickoff_utc,a.fixture_id) AS next_kickoff
    FROM appearances a
), latest_history AS (
    SELECT DISTINCT ON (h.team_id,h.kickoff_utc) h.team_id,h.kickoff_utc,h.result_matches,h.stat_matches,h.next_kickoff
    FROM history h ORDER BY h.team_id,h.kickoff_utc,h.fixture_id DESC
), profiles AS (
    SELECT DISTINCT tp.team_id,tp.season_key FROM openfooty.v_prediction_tactical_profiles tp
), scored AS (
    SELECT f.*,h.result_matches AS home_result_matches,h.stat_matches AS home_stat_matches,
           a.result_matches AS away_result_matches,a.stat_matches AS away_stat_matches,
           EXISTS(SELECT 1 FROM profiles p WHERE p.team_id=f.home_team_id AND (p.season_key=f.season_key OR p.season_key IS NULL)) AS home_tactical_profile_present,
           EXISTS(SELECT 1 FROM profiles p WHERE p.team_id=f.away_team_id AND (p.season_key=f.season_key OR p.season_key IS NULL)) AS away_tactical_profile_present
    FROM openfooty.v_prediction_fixtures f
    LEFT JOIN latest_history h ON h.team_id=f.home_team_id AND f.kickoff_utc>h.kickoff_utc AND (h.next_kickoff IS NULL OR f.kickoff_utc<=h.next_kickoff)
    LEFT JOIN latest_history a ON a.team_id=f.away_team_id AND f.kickoff_utc>a.kickoff_utc AND (a.next_kickoff IS NULL OR f.kickoff_utc<=a.next_kickoff)
)
SELECT fixture_id,competition_key,competition_name,season_key,home_team_id,home_team,away_team_id,away_team,
       lifecycle_status,kickoff_utc,schedule_status,(kickoff_utc IS NOT NULL) AS has_exact_kickoff,
       EXISTS(SELECT 1 FROM accepted_fixtures ar WHERE ar.fixture_id=f.fixture_id) AS has_accepted_result,
       (SELECT COUNT(*) FROM openfooty.v_prediction_team_statistics st WHERE st.fixture_id=f.fixture_id) AS team_statistic_count,
       (SELECT COUNT(*) FROM openfooty.v_prediction_player_statistics st WHERE st.fixture_id=f.fixture_id) AS player_statistic_count,
       home_tactical_profile_present,away_tactical_profile_present,
       CASE WHEN kickoff_utc IS NULL THEN 'missing_exact_kickoff'
            WHEN COALESCE(home_result_matches,0)<10 OR COALESCE(away_result_matches,0)<10 THEN 'insufficient_recent_history'
            WHEN COALESCE(home_stat_matches,0)<3 OR COALESCE(away_stat_matches,0)<3 THEN 'insufficient_recent_statistics'
            WHEN NOT home_tactical_profile_present OR NOT away_tactical_profile_present THEN 'missing_tactical_profile'
            ELSE 'core_inputs_present' END AS core_input_status,
       COALESCE(home_result_matches,0) AS home_last10_result_matches,
       COALESCE(home_stat_matches,0) AS home_last10_stat_matches,
       COALESCE(away_result_matches,0) AS away_last10_result_matches,
       COALESCE(away_stat_matches,0) AS away_last10_stat_matches
FROM scored f;
ALTER VIEW openfooty.v_prediction_data_readiness OWNER TO openfooty_owner;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('011','Count cross-season history and require three stat-bearing matches')
ON CONFLICT(version) DO NOTHING;
