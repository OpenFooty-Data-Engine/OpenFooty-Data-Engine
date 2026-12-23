-- 012: Canonical team identity aliases for cross-season readiness.
-- This is a reversible identity map; it does not delete or rewrite source team rows.
BEGIN;

CREATE TABLE IF NOT EXISTS openfooty.team_identity_merges (
    old_team_id uuid PRIMARY KEY,
    canonical_team_id uuid NOT NULL,
    old_name text NOT NULL,
    canonical_name text NOT NULL,
    merged_at timestamptz NOT NULL DEFAULT now()
);

INSERT INTO openfooty.team_identity_merges(old_team_id,canonical_team_id,old_name,canonical_name) VALUES
('06414eff-8b9c-47a9-a5bd-bd98d1dc1262','6e8ad19c-57f1-46e9-b868-6332f07c58df','Arsenal FC','Arsenal'),
('f2f4d471-86be-4e15-ab5c-55d9af5cec19','ee4f11f8-cb42-4f4c-a793-645eefcdb0af','Aston Villa FC','Aston Villa'),
('dcfc684b-808a-454c-a884-62ac3414d20e','1f8ff1ca-29e6-4241-96c1-e489d8f2a683','Brentford FC','Brentford'),
('74f46dfa-d396-4e97-92ad-c2a5ebf019f3','f7a36e34-1c9c-4ff7-9248-5361d34552d4','Brighton & Hove Albion FC','Brighton & Hove Albion'),
('ddf57d02-a602-4648-8479-bd3897d3d7ac','bf31654d-b912-499d-ba6c-679b6a4f6d09','Chelsea FC','Chelsea'),
('d85db723-89ca-4402-8d5b-3f100675f3a8','b94aec4c-8872-4fca-bb81-1470b56074a8','Coventry City FC','Coventry City'),
('445952d2-6a70-4c1a-8f8d-16ba3f20e435','4723f364-a991-400c-9852-0864212aa491','Crystal Palace FC','Crystal Palace'),
('18e01c43-b9fe-4385-b350-bf70cf148985','97b2ac22-df55-4794-8eb0-37d65cc94ef8','Everton FC','Everton'),
('05fc1c61-25ef-45a9-a384-2609e2d78f25','52e35ad9-9966-4dc6-be95-c1bfab0595bf','Fulham FC','Fulham'),
('47a7487d-aaf4-49e9-a1b5-b323e2b4e3bb','0f4a12bd-e9a2-4dd2-88a3-1e6549c93014','Galatasaray SK','Galatasaray'),
('134ddc55-473b-4af0-b9ab-b161479514cc','bcbc098d-c347-45a1-8ad3-5d2a2266ea85','Hull City AFC','Hull City'),
('9faaca32-9484-4681-a137-af76c41bbfa3','34d37788-99e8-49ef-b119-a21fec60bee2','Ipswich Town FC','Ipswich Town'),
('f48d77a2-afe8-4908-8e75-01a6f4368616','98ff3a47-47e4-4d48-b66f-8c202e5df73c','Leeds United FC','Leeds United'),
('7bb9da89-2738-41fc-99e5-0f5368d6d864','af0f688d-179e-4908-8472-957ff43b10c5','Liverpool FC','Liverpool'),
('98c9e921-ec75-46c7-8c46-25d0014a8b1b','eed5c8f8-2248-4015-ab81-2529044e2f6a','Manchester City FC','Manchester City'),
('d7136b32-3f3b-4b4e-8412-bacce7820a97','97387fa5-5397-4447-8132-a16640be7c02','Manchester United FC','Manchester United'),
('4c07696c-017c-48a1-9ad5-2ce61b27c140','10b3e425-aa96-4a5d-b074-436429055807','Newcastle United FC','Newcastle United'),
('7910d9ad-4641-47f0-ba88-fc3832dbfab6','d2683e4f-aa90-4184-b2ff-db1ffbf73bbe','Nottingham Forest FC','Nottingham Forest'),
('5daf052c-6f08-4d6d-8291-ddc8dad99055','bacadc51-fb57-4209-8417-ab59657bc181','SK Slavia Praha','Slavia Praha'),
('bf3eaa2f-c7fa-4934-8823-50210d3193da','8213ae8b-2387-44c3-8b01-d74219aab09d','Sunderland AFC','Sunderland'),
('7c073430-db56-461c-94f4-1133b7cc098c','ed85fd9f-db1e-4406-b6dd-beb5452c9654','Tottenham Hotspur FC','Tottenham Hotspur')
ON CONFLICT(old_team_id) DO NOTHING;

CREATE OR REPLACE FUNCTION openfooty.canonical_team_id(input_team_id uuid)
RETURNS uuid
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(
        (SELECT canonical_team_id FROM openfooty.team_identity_merges WHERE old_team_id=input_team_id),
        input_team_id
    );
$$;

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
    EXISTS (SELECT 1 FROM openfooty.v_prediction_results r WHERE r.fixture_id=f.fixture_id) AS has_accepted_result,
    (SELECT count(*) FROM openfooty.v_prediction_team_statistics st WHERE st.fixture_id=f.fixture_id) AS team_statistic_count,
    (SELECT count(*) FROM openfooty.v_prediction_player_statistics st WHERE st.fixture_id=f.fixture_id) AS player_statistic_count,
    EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE openfooty.canonical_team_id(tp.team_id)=openfooty.canonical_team_id(f.home_team_id) AND (tp.season_key=f.season_key OR tp.season_key IS NULL)) AS home_tactical_profile_present,
    EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE openfooty.canonical_team_id(tp.team_id)=openfooty.canonical_team_id(f.away_team_id) AND (tp.season_key=f.season_key OR tp.season_key IS NULL)) AS away_tactical_profile_present,
    CASE
      WHEN f.kickoff_utc IS NULL THEN 'missing_exact_kickoff'
      WHEN COALESCE(home_history.result_matches,0)<10 OR COALESCE(away_history.result_matches,0)<10 THEN 'insufficient_recent_history'
      WHEN COALESCE(home_history.stat_matches,0)<3 OR COALESCE(away_history.stat_matches,0)<3 THEN 'insufficient_recent_statistics'
      WHEN NOT EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE openfooty.canonical_team_id(tp.team_id)=openfooty.canonical_team_id(f.home_team_id) AND (tp.season_key=f.season_key OR tp.season_key IS NULL))
        OR NOT EXISTS (SELECT 1 FROM openfooty.v_prediction_tactical_profiles tp WHERE openfooty.canonical_team_id(tp.team_id)=openfooty.canonical_team_id(f.away_team_id) AND (tp.season_key=f.season_key OR tp.season_key IS NULL))
        THEN 'missing_tactical_profile'
      ELSE 'core_inputs_present'
    END AS core_input_status,
    COALESCE(home_history.result_matches,0)::bigint AS home_last10_result_matches,
    COALESCE(home_history.stat_matches,0)::bigint AS home_last10_stat_matches,
    COALESCE(away_history.result_matches,0)::bigint AS away_last10_result_matches,
    COALESCE(away_history.stat_matches,0)::bigint AS away_last10_stat_matches
FROM openfooty.v_prediction_fixtures f
LEFT JOIN LATERAL (
    SELECT count(*)::bigint AS result_matches,
           count(*) FILTER (WHERE recent.metric_count>=5)::bigint AS stat_matches
    FROM (
        SELECT prior.fixture_id,count(DISTINCT prior_stats.metric_key) AS metric_count
        FROM openfooty.v_prediction_fixtures prior
        JOIN openfooty.v_prediction_results prior_result ON prior_result.fixture_id=prior.fixture_id
        LEFT JOIN openfooty.v_prediction_team_statistics prior_stats
          ON prior_stats.fixture_id=prior.fixture_id
         AND openfooty.canonical_team_id(prior_stats.team_id)=openfooty.canonical_team_id(f.home_team_id)
        WHERE prior.kickoff_utc<f.kickoff_utc
          AND (openfooty.canonical_team_id(prior.home_team_id)=openfooty.canonical_team_id(f.home_team_id)
            OR openfooty.canonical_team_id(prior.away_team_id)=openfooty.canonical_team_id(f.home_team_id))
        GROUP BY prior.fixture_id,prior.kickoff_utc
        ORDER BY prior.kickoff_utc DESC LIMIT 10
    ) recent
) home_history ON TRUE
LEFT JOIN LATERAL (
    SELECT count(*)::bigint AS result_matches,
           count(*) FILTER (WHERE recent.metric_count>=5)::bigint AS stat_matches
    FROM (
        SELECT prior.fixture_id,count(DISTINCT prior_stats.metric_key) AS metric_count
        FROM openfooty.v_prediction_fixtures prior
        JOIN openfooty.v_prediction_results prior_result ON prior_result.fixture_id=prior.fixture_id
        LEFT JOIN openfooty.v_prediction_team_statistics prior_stats
          ON prior_stats.fixture_id=prior.fixture_id
         AND openfooty.canonical_team_id(prior_stats.team_id)=openfooty.canonical_team_id(f.away_team_id)
        WHERE prior.kickoff_utc<f.kickoff_utc
          AND (openfooty.canonical_team_id(prior.home_team_id)=openfooty.canonical_team_id(f.away_team_id)
            OR openfooty.canonical_team_id(prior.away_team_id)=openfooty.canonical_team_id(f.away_team_id))
        GROUP BY prior.fixture_id,prior.kickoff_utc
        ORDER BY prior.kickoff_utc DESC LIMIT 10
    ) recent
) away_history ON TRUE;

INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('012','Add reversible team identity aliases for cross-season readiness')
ON CONFLICT(version) DO NOTHING;

COMMIT;
