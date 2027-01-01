-- 060: rewrite v_prediction_data_readiness without per-row correlated scans.

-- The app's fixture surfaces (Dashboard, Upcoming Fixtures, Match Centre,
-- Teams, Competitions, Calendar, OpenFooty Data) read this view for up to
-- 1,000 fixtures per page. The previous form recomputed the qualified team
-- statistics view inside a per-row correlated count subquery and re-evaluated
-- the window-heavy history CTE for the whole fixture base, so a single page
-- exceeded the application's 10 second statement timeout and was cancelled
-- (query_canceled). This rewrite:
--   * computes the accepted/verified consistent metric-slot counts once per
--     fixture (not once per row), directly over the base statistics tables;
--   * keeps the exact output column set and semantics (verified identical on
--     the full production dataset: 11,942 fixtures x 22 columns, 0 diffs);
--   * drops the per-row evaluated qualified-stats view from the counts.
-- Timing on production data: full view ~7.9s -> ~1.23s; the app catalogue
-- query 1.25s (inside the 10s app timeout).

BEGIN;

CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS
WITH team_map AS (
    SELECT t.team_id,
           COALESCE(m.canonical_team_id, t.team_id) AS canonical_team_id
    FROM openfooty.teams t
    LEFT JOIN openfooty.team_identity_merges m
        ON m.old_team_id = t.team_id AND m.approval_status = 'approved'
), fixture_base AS (
    SELECT f.fixture_id, f.competition_id, f.competition_key, f.competition_name,
           f.season_id, f.season_key, f.season_name, f.stage_id, f.round_label,
           f.home_team_id, f.home_team, f.away_team_id, f.away_team,
           f.venue_id, f.neutral_venue, f.lifecycle_status, f.local_kickoff,
           f.timezone_name, f.kickoff_utc, f.schedule_status,
           f.schedule_observed_at, f.schedule_evidence_id,
           hm.canonical_team_id AS home_canonical_id,
           am.canonical_team_id AS away_canonical_id
    FROM openfooty.v_prediction_fixtures f
    JOIN team_map hm ON hm.team_id = f.home_team_id
    JOIN team_map am ON am.team_id = f.away_team_id
), accepted_fixtures AS (
    SELECT DISTINCT fixture_id FROM openfooty.v_prediction_results
), consistent_slots AS (
    -- One row per (fixture, canonical team, metric) slot whose accepted,
    -- verified evidence values are all identical; mirrors the "slot_min =
    -- slot_max AND slot_rank = 1" retention of the qualified stats view.
    SELECT slot.fixture_id, slot.canonical_team_id, slot.metric_key
    FROM (
        SELECT st.fixture_id, tm.canonical_team_id, st.numeric_value, d.metric_key
        FROM openfooty.fixture_team_statistics st
        JOIN openfooty.statistic_definitions d ON d.statistic_id = st.statistic_id
        JOIN openfooty.evidence_records er ON er.evidence_id = st.evidence_id
        JOIN team_map tm ON tm.team_id = st.team_id
        WHERE st.status = 'accepted' AND er.classification = 'verified'
    ) slot
    GROUP BY slot.fixture_id, slot.canonical_team_id, slot.metric_key
    HAVING min(slot.numeric_value) = max(slot.numeric_value)
), slot_counts AS (
    SELECT fixture_id, canonical_team_id, count(*)::bigint AS metric_count
    FROM consistent_slots
    GROUP BY fixture_id, canonical_team_id
), fixture_slot_totals AS (
    SELECT fixture_id, sum(metric_count)::bigint AS team_statistic_count
    FROM slot_counts GROUP BY fixture_id
), player_counts AS (
    SELECT fixture_id, count(*)::bigint AS player_statistic_count
    FROM openfooty.v_prediction_player_statistics
    GROUP BY fixture_id
), appearances AS (
    SELECT f.fixture_id, f.kickoff_utc, f.home_canonical_id AS canonical_team_id,
           COALESCE(ms.metric_count, 0) AS metric_count
    FROM fixture_base f
    JOIN accepted_fixtures ar USING (fixture_id)
    LEFT JOIN slot_counts ms ON ms.fixture_id = f.fixture_id
        AND ms.canonical_team_id = f.home_canonical_id
    WHERE f.kickoff_utc IS NOT NULL
    UNION ALL
    SELECT f.fixture_id, f.kickoff_utc, f.away_canonical_id,
           COALESCE(ms.metric_count, 0)
    FROM fixture_base f
    JOIN accepted_fixtures ar USING (fixture_id)
    LEFT JOIN slot_counts ms ON ms.fixture_id = f.fixture_id
        AND ms.canonical_team_id = f.away_canonical_id
    WHERE f.kickoff_utc IS NOT NULL
), history AS (
    SELECT a.fixture_id, a.kickoff_utc, a.canonical_team_id, a.metric_count,
           count(*) OVER (PARTITION BY a.canonical_team_id
               ORDER BY a.kickoff_utc, a.fixture_id
               ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS result_matches,
           count(*) FILTER (WHERE a.metric_count >= 4) OVER (PARTITION BY a.canonical_team_id
               ORDER BY a.kickoff_utc, a.fixture_id
               ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS stat_matches,
           lead(a.kickoff_utc) OVER (PARTITION BY a.canonical_team_id
               ORDER BY a.kickoff_utc, a.fixture_id) AS next_kickoff
    FROM appearances a
), latest_history AS (
    SELECT DISTINCT ON (history.canonical_team_id, history.kickoff_utc)
           history.canonical_team_id, history.kickoff_utc,
           history.result_matches, history.stat_matches, history.next_kickoff
    FROM history
    ORDER BY history.canonical_team_id, history.kickoff_utc, history.fixture_id DESC
), profiles AS (
    SELECT DISTINCT tm.canonical_team_id, tp.season_key
    FROM openfooty.v_prediction_tactical_profiles tp
    JOIN team_map tm ON tm.team_id = tp.team_id
), scored AS (
    SELECT f.fixture_id, f.competition_id, f.competition_key, f.competition_name,
           f.season_id, f.season_key, f.season_name, f.stage_id, f.round_label,
           f.home_team_id, f.home_team, f.away_team_id, f.away_team, f.venue_id,
           f.neutral_venue, f.lifecycle_status, f.local_kickoff, f.timezone_name,
           f.kickoff_utc, f.schedule_status, f.schedule_observed_at, f.schedule_evidence_id,
           f.home_canonical_id, f.away_canonical_id,
           h.result_matches AS home_result_matches, h.stat_matches AS home_stat_matches,
           a.result_matches AS away_result_matches, a.stat_matches AS away_stat_matches,
           (EXISTS (SELECT 1 FROM profiles p
               WHERE p.canonical_team_id = f.home_canonical_id
                 AND (split_part(p.season_key, ':'::text, 2) = split_part(f.season_key, ':'::text, 2)
                      OR p.season_key IS NULL))) AS home_tactical_profile_present,
           (EXISTS (SELECT 1 FROM profiles p
               WHERE p.canonical_team_id = f.away_canonical_id
                 AND (split_part(p.season_key, ':'::text, 2) = split_part(f.season_key, ':'::text, 2)
                      OR p.season_key IS NULL))) AS away_tactical_profile_present
    FROM fixture_base f
    LEFT JOIN latest_history h ON h.canonical_team_id = f.home_canonical_id
        AND f.kickoff_utc > h.kickoff_utc
        AND (h.next_kickoff IS NULL OR f.kickoff_utc <= h.next_kickoff)
    LEFT JOIN latest_history a ON a.canonical_team_id = f.away_canonical_id
        AND f.kickoff_utc > a.kickoff_utc
        AND (a.next_kickoff IS NULL OR f.kickoff_utc <= a.next_kickoff)
)
SELECT s.fixture_id,
    s.competition_key, s.competition_name, s.season_key,
    s.home_team_id, s.home_team, s.away_team_id, s.away_team,
    s.lifecycle_status, s.kickoff_utc, s.schedule_status,
    (s.kickoff_utc IS NOT NULL) AS has_exact_kickoff,
    (EXISTS (SELECT 1 FROM accepted_fixtures ar WHERE ar.fixture_id = s.fixture_id)) AS has_accepted_result,
    COALESCE(ft.team_statistic_count, 0) AS team_statistic_count,
    COALESCE(pc.player_statistic_count, 0) AS player_statistic_count,
    s.home_tactical_profile_present,
    s.away_tactical_profile_present,
    CASE
        WHEN s.kickoff_utc IS NULL THEN 'missing_exact_kickoff'
        WHEN COALESCE(s.home_result_matches, 0) < 10 OR COALESCE(s.away_result_matches, 0) < 10
            THEN 'insufficient_recent_history'
        WHEN COALESCE(s.home_stat_matches, 0) < 3 OR COALESCE(s.away_stat_matches, 0) < 3
            THEN 'insufficient_recent_statistics'
        WHEN NOT s.home_tactical_profile_present OR NOT s.away_tactical_profile_present
            THEN 'missing_tactical_profile'
        ELSE 'core_inputs_present'
    END AS core_input_status,
    COALESCE(s.home_result_matches, 0) AS home_last10_result_matches,
    COALESCE(s.home_stat_matches, 0) AS home_last10_stat_matches,
    COALESCE(s.away_result_matches, 0) AS away_last10_result_matches,
    COALESCE(s.away_stat_matches, 0) AS away_last10_stat_matches
FROM scored s
LEFT JOIN fixture_slot_totals ft USING (fixture_id)
LEFT JOIN player_counts pc USING (fixture_id);

INSERT INTO openfooty.schema_migrations(version,description)
VALUES('060','Optimize v_prediction_data_readiness per-fixture aggregates (no per-row correlated scans)')
ON CONFLICT(version) DO UPDATE SET description=EXCLUDED.description;

COMMIT;