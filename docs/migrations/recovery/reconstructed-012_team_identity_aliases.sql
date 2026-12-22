-- RECONSTRUCTED CANDIDATE; NOT THE ORIGINAL MIGRATION SOURCE.
-- Reconstructed from the 012 recovery snapshot. The 21 identity alias rows and
-- final readiness view are copied from that exact snapshot.
-- Prerequisite: provision role openfooty_ingestion_worker (LOGIN/INHERIT) separately.
CREATE TABLE openfooty.team_identity_merges (
  old_team_id uuid NOT NULL,
  canonical_team_id uuid NOT NULL,
  old_name text NOT NULL,
  canonical_name text NOT NULL,
  merged_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT team_identity_merges_pkey PRIMARY KEY(old_team_id)
);
INSERT INTO openfooty.team_identity_merges(old_team_id,canonical_team_id,old_name,canonical_name,merged_at)
VALUES
('06414eff-8b9c-47a9-a5bd-bd98d1dc1262'::uuid,'6e8ad19c-57f1-46e9-b868-6332f07c58df'::uuid,'Arsenal FC','Arsenal','2026-12-21 08:14:31.848342+00'::timestamptz),
('f2f4d471-86be-4e15-ab5c-55d9af5cec19'::uuid,'ee4f11f8-cb42-4f4c-a793-645eefcdb0af'::uuid,'Aston Villa FC','Aston Villa','2026-12-21 08:14:31.848342+00'::timestamptz),
('dcfc684b-808a-454c-a884-62ac3414d20e'::uuid,'1f8ff1ca-29e6-4241-96c1-e489d8f2a683'::uuid,'Brentford FC','Brentford','2026-12-21 08:14:31.848342+00'::timestamptz),
('74f46dfa-d396-4e97-92ad-c2a5ebf019f3'::uuid,'f7a36e34-1c9c-4ff7-9248-5361d34552d4'::uuid,'Brighton & Hove Albion FC','Brighton & Hove Albion','2026-12-21 08:14:31.848342+00'::timestamptz),
('ddf57d02-a602-4648-8479-bd3897d3d7ac'::uuid,'bf31654d-b912-499d-ba6c-679b6a4f6d09'::uuid,'Chelsea FC','Chelsea','2026-12-21 08:14:31.848342+00'::timestamptz),
('d85db723-89ca-4402-8d5b-3f100675f3a8'::uuid,'b94aec4c-8872-4fca-bb81-1470b56074a8'::uuid,'Coventry City FC','Coventry City','2026-12-21 08:14:31.848342+00'::timestamptz),
('445952d2-6a70-4c1a-8f8d-16ba3f20e435'::uuid,'4723f364-a991-400c-9852-0864212aa491'::uuid,'Crystal Palace FC','Crystal Palace','2026-12-21 08:14:31.848342+00'::timestamptz),
('18e01c43-b9fe-4385-b350-bf70cf148985'::uuid,'97b2ac22-df55-4794-8eb0-37d65cc94ef8'::uuid,'Everton FC','Everton','2026-12-21 08:14:31.848342+00'::timestamptz),
('05fc1c61-25ef-45a9-a384-2609e2d78f25'::uuid,'52e35ad9-9966-4dc6-be95-c1bfab0595bf'::uuid,'Fulham FC','Fulham','2026-12-21 08:14:31.848342+00'::timestamptz),
('47a7487d-aaf4-49e9-a1b5-b323e2b4e3bb'::uuid,'0f4a12bd-e9a2-4dd2-88a3-1e6549c93014'::uuid,'Galatasaray SK','Galatasaray','2026-12-21 08:14:31.848342+00'::timestamptz),
('134ddc55-473b-4af0-b9ab-b161479514cc'::uuid,'bcbc098d-c347-45a1-8ad3-5d2a2266ea85'::uuid,'Hull City AFC','Hull City','2026-12-21 08:14:31.848342+00'::timestamptz),
('9faaca32-9484-4681-a137-af76c41bbfa3'::uuid,'34d37788-99e8-49ef-b119-a21fec60bee2'::uuid,'Ipswich Town FC','Ipswich Town','2026-12-21 08:14:31.848342+00'::timestamptz),
('f48d77a2-afe8-4908-8e75-01a6f4368616'::uuid,'98ff3a47-47e4-4d48-b66f-8c202e5df73c'::uuid,'Leeds United FC','Leeds United','2026-12-21 08:14:31.848342+00'::timestamptz),
('7bb9da89-2738-41fc-99e5-0f5368d6d864'::uuid,'af0f688d-179e-4908-8472-957ff43b10c5'::uuid,'Liverpool FC','Liverpool','2026-12-21 08:14:31.848342+00'::timestamptz),
('98c9e921-ec75-46c7-8c46-25d0014a8b1b'::uuid,'eed5c8f8-2248-4015-ab81-2529044e2f6a'::uuid,'Manchester City FC','Manchester City','2026-12-21 08:14:31.848342+00'::timestamptz),
('d7136b32-3f3b-4b4e-8412-bacce7820a97'::uuid,'97387fa5-5397-4447-8132-a16640be7c02'::uuid,'Manchester United FC','Manchester United','2026-12-21 08:14:31.848342+00'::timestamptz),
('4c07696c-017c-48a1-9ad5-2ce61b27c140'::uuid,'10b3e425-aa96-4a5d-b074-436429055807'::uuid,'Newcastle United FC','Newcastle United','2026-12-21 08:14:31.848342+00'::timestamptz),
('7910d9ad-4641-47f0-ba88-fc3832dbfab6'::uuid,'d2683e4f-aa90-4184-b2ff-db1ffbf73bbe'::uuid,'Nottingham Forest FC','Nottingham Forest','2026-12-21 08:14:31.848342+00'::timestamptz),
('5daf052c-6f08-4d6d-8291-ddc8dad99055'::uuid,'bacadc51-fb57-4209-8417-ab59657bc181'::uuid,'SK Slavia Praha','Slavia Praha','2026-12-21 08:14:31.848342+00'::timestamptz),
('bf3eaa2f-c7fa-4934-8823-50210d3193da'::uuid,'8213ae8b-2387-44c3-8b01-d74219aab09d'::uuid,'Sunderland AFC','Sunderland','2026-12-21 08:14:31.848342+00'::timestamptz),
('7c073430-db56-461c-94f4-1133b7cc098c'::uuid,'ed85fd9f-db1e-4406-b6dd-beb5452c9654'::uuid,'Tottenham Hotspur FC','Tottenham Hotspur','2026-12-21 08:14:31.848342+00'::timestamptz);
CREATE OR REPLACE FUNCTION openfooty.canonical_team_id(input_team_id uuid)
RETURNS uuid LANGUAGE sql STABLE
AS $$ SELECT COALESCE((SELECT canonical_team_id FROM openfooty.team_identity_merges WHERE old_team_id=input_team_id),input_team_id) $$;
CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS
 WITH team_map AS (
         SELECT t.team_id,
            COALESCE(m.canonical_team_id, t.team_id) AS canonical_team_id
           FROM openfooty.teams t
             LEFT JOIN openfooty.team_identity_merges m ON m.old_team_id = t.team_id
        ), fixture_base AS (
         SELECT f_1.fixture_id,
            f_1.competition_id,
            f_1.competition_key,
            f_1.competition_name,
            f_1.season_id,
            f_1.season_key,
            f_1.season_name,
            f_1.stage_id,
            f_1.round_label,
            f_1.home_team_id,
            f_1.home_team,
            f_1.away_team_id,
            f_1.away_team,
            f_1.venue_id,
            f_1.neutral_venue,
            f_1.lifecycle_status,
            f_1.local_kickoff,
            f_1.timezone_name,
            f_1.kickoff_utc,
            f_1.schedule_status,
            f_1.schedule_observed_at,
            f_1.schedule_evidence_id,
            hm.canonical_team_id AS home_canonical_id,
            am.canonical_team_id AS away_canonical_id
           FROM openfooty.v_prediction_fixtures f_1
             JOIN team_map hm ON hm.team_id = f_1.home_team_id
             JOIN team_map am ON am.team_id = f_1.away_team_id
        ), accepted_fixtures AS (
         SELECT DISTINCT v_prediction_results.fixture_id
           FROM openfooty.v_prediction_results
        ), team_metrics AS (
         SELECT st.fixture_id,
            tm.canonical_team_id,
            count(DISTINCT d.metric_key)::integer AS metric_count
           FROM openfooty.fixture_team_statistics st
             JOIN openfooty.statistic_definitions d ON d.statistic_id = st.statistic_id
             JOIN team_map tm ON tm.team_id = st.team_id
          WHERE st.status = 'accepted'::text
          GROUP BY st.fixture_id, tm.canonical_team_id
        ), appearances AS (
         SELECT f_1.fixture_id,
            f_1.kickoff_utc,
            f_1.home_canonical_id AS canonical_team_id,
            COALESCE(ms.metric_count, 0) AS metric_count
           FROM fixture_base f_1
             JOIN accepted_fixtures ar USING (fixture_id)
             LEFT JOIN team_metrics ms ON ms.fixture_id = f_1.fixture_id AND ms.canonical_team_id = f_1.home_canonical_id
          WHERE f_1.kickoff_utc IS NOT NULL
        UNION ALL
         SELECT f_1.fixture_id,
            f_1.kickoff_utc,
            f_1.away_canonical_id,
            COALESCE(ms.metric_count, 0) AS "coalesce"
           FROM fixture_base f_1
             JOIN accepted_fixtures ar USING (fixture_id)
             LEFT JOIN team_metrics ms ON ms.fixture_id = f_1.fixture_id AND ms.canonical_team_id = f_1.away_canonical_id
          WHERE f_1.kickoff_utc IS NOT NULL
        ), history AS (
         SELECT a.fixture_id,
            a.kickoff_utc,
            a.canonical_team_id,
            a.metric_count,
            count(*) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS result_matches,
            count(*) FILTER (WHERE a.metric_count >= 5) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS stat_matches,
            lead(a.kickoff_utc) OVER (PARTITION BY a.canonical_team_id ORDER BY a.kickoff_utc, a.fixture_id) AS next_kickoff
           FROM appearances a
        ), latest_history AS (
         SELECT DISTINCT ON (history.canonical_team_id, history.kickoff_utc) history.canonical_team_id,
            history.kickoff_utc,
            history.result_matches,
            history.stat_matches,
            history.next_kickoff
           FROM history
          ORDER BY history.canonical_team_id, history.kickoff_utc, history.fixture_id DESC
        ), profiles AS (
         SELECT DISTINCT tm.canonical_team_id,
            tp.season_key
           FROM openfooty.v_prediction_tactical_profiles tp
             JOIN team_map tm ON tm.team_id = tp.team_id
        ), scored AS (
         SELECT f_1.fixture_id,
            f_1.competition_id,
            f_1.competition_key,
            f_1.competition_name,
            f_1.season_id,
            f_1.season_key,
            f_1.season_name,
            f_1.stage_id,
            f_1.round_label,
            f_1.home_team_id,
            f_1.home_team,
            f_1.away_team_id,
            f_1.away_team,
            f_1.venue_id,
            f_1.neutral_venue,
            f_1.lifecycle_status,
            f_1.local_kickoff,
            f_1.timezone_name,
            f_1.kickoff_utc,
            f_1.schedule_status,
            f_1.schedule_observed_at,
            f_1.schedule_evidence_id,
            f_1.home_canonical_id,
            f_1.away_canonical_id,
            h.result_matches AS home_result_matches,
            h.stat_matches AS home_stat_matches,
            a.result_matches AS away_result_matches,
            a.stat_matches AS away_stat_matches,
            (EXISTS ( SELECT 1
                   FROM profiles p
                  WHERE p.canonical_team_id = f_1.home_canonical_id AND (p.season_key = f_1.season_key OR p.season_key IS NULL))) AS home_tactical_profile_present,
            (EXISTS ( SELECT 1
                   FROM profiles p
                  WHERE p.canonical_team_id = f_1.away_canonical_id AND (p.season_key = f_1.season_key OR p.season_key IS NULL))) AS away_tactical_profile_present
           FROM fixture_base f_1
             LEFT JOIN latest_history h ON h.canonical_team_id = f_1.home_canonical_id AND f_1.kickoff_utc > h.kickoff_utc AND (h.next_kickoff IS NULL OR f_1.kickoff_utc <= h.next_kickoff)
             LEFT JOIN latest_history a ON a.canonical_team_id = f_1.away_canonical_id AND f_1.kickoff_utc > a.kickoff_utc AND (a.next_kickoff IS NULL OR f_1.kickoff_utc <= a.next_kickoff)
        )
 SELECT fixture_id,
    competition_key,
    competition_name,
    season_key,
    home_team_id,
    home_team,
    away_team_id,
    away_team,
    lifecycle_status,
    kickoff_utc,
    schedule_status,
    kickoff_utc IS NOT NULL AS has_exact_kickoff,
    (EXISTS ( SELECT 1
           FROM accepted_fixtures ar
          WHERE ar.fixture_id = f.fixture_id)) AS has_accepted_result,
    ( SELECT count(*) AS count
           FROM openfooty.v_prediction_team_statistics st
          WHERE st.fixture_id = f.fixture_id) AS team_statistic_count,
    ( SELECT count(*) AS count
           FROM openfooty.v_prediction_player_statistics st
          WHERE st.fixture_id = f.fixture_id) AS player_statistic_count,
    home_tactical_profile_present,
    away_tactical_profile_present,
        CASE
            WHEN kickoff_utc IS NULL THEN 'missing_exact_kickoff'::text
            WHEN COALESCE(home_result_matches, 0::bigint) < 10 OR COALESCE(away_result_matches, 0::bigint) < 10 THEN 'insufficient_recent_history'::text
            WHEN COALESCE(home_stat_matches, 0::bigint) < 3 OR COALESCE(away_stat_matches, 0::bigint) < 3 THEN 'insufficient_recent_statistics'::text
            WHEN NOT home_tactical_profile_present OR NOT away_tactical_profile_present THEN 'missing_tactical_profile'::text
            ELSE 'core_inputs_present'::text
        END AS core_input_status,
    COALESCE(home_result_matches, 0::bigint) AS home_last10_result_matches,
    COALESCE(home_stat_matches, 0::bigint) AS home_last10_stat_matches,
    COALESCE(away_result_matches, 0::bigint) AS away_last10_result_matches,
    COALESCE(away_stat_matches, 0::bigint) AS away_last10_stat_matches
   FROM scored f;;
ALTER TABLE openfooty.team_identity_merges OWNER TO openfooty_owner;
ALTER FUNCTION openfooty.canonical_team_id(input_team_id uuid) OWNER TO openfooty_owner;
ALTER VIEW openfooty.v_prediction_data_readiness OWNER TO openfooty_owner;
GRANT USAGE ON SCHEMA openfooty TO openfooty_ingestion_worker;
REVOKE ALL ON FUNCTION openfooty.promote_ingestion_batch(uuid) FROM PUBLIC;
GRANT ALL ON FUNCTION openfooty.promote_ingestion_batch(uuid) TO openfooty_ingest;
GRANT ALL ON FUNCTION openfooty.promote_ingestion_batch(uuid) TO openfooty_ingestion_worker;
GRANT SELECT,INSERT ON TABLE openfooty.evidence_records TO openfooty_ingestion_worker;
GRANT UPDATE(content_sha256) ON TABLE openfooty.evidence_records TO openfooty_ingestion_worker;
GRANT SELECT,INSERT ON TABLE openfooty.ingestion_batch_items TO openfooty_ingestion_worker;
GRANT SELECT,INSERT ON TABLE openfooty.ingestion_batches TO openfooty_ingestion_worker;
GRANT SELECT,INSERT ON TABLE openfooty.ingestion_item_observations TO openfooty_ingestion_worker;
GRANT SELECT,INSERT ON TABLE openfooty.sources TO openfooty_ingestion_worker;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE openfooty.team_identity_merges TO openfooty_ingestion_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE openfooty_owner IN SCHEMA openfooty
GRANT SELECT,USAGE ON SEQUENCES TO openfooty_ingestion_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE openfooty_owner IN SCHEMA openfooty
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLES TO openfooty_ingestion_worker;
INSERT INTO openfooty.schema_migrations(version,description)
VALUES ('012','Add reversible team identity aliases for cross-season readiness')
ON CONFLICT(version) DO NOTHING;
