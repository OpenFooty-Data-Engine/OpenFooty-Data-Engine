from __future__ import annotations

import hashlib

from openfooty.statsbomb_open_data_audit import (
    git_blob_sha1_bytes,
    normalize_competition_name,
    summarize_events,
    summarize_lineups,
    summarize_matches,
    summarize_three_sixty,
)


def test_git_blob_sha1_bytes_uses_git_object_format():
    payload = b"hello"
    expected = hashlib.sha1(b"blob 5\\0hello").hexdigest()
    assert git_blob_sha1_bytes(payload) == expected


def test_normalize_competition_name_maps_aliases_to_project_targets():
    assert normalize_competition_name("1. Bundesliga") == "Bundesliga"
    assert normalize_competition_name("FA Women's Super League") == "Women's Super League"
    assert normalize_competition_name("Major League Soccer") == "MLS"
    assert normalize_competition_name("Unlisted Competition") is None


def test_summarize_matches_counts_event_lineup_and_360_coverage_without_timezone_inference():
    competition = {
        "competition_id": 9,
        "season_id": 281,
        "competition_name": "1. Bundesliga",
        "country_name": "Germany",
        "competition_gender": "male",
        "season_name": "2023/2024",
        "match_available": "2024-09-28T20:46:38.893391",
    }
    matches = [{
        "match_id": 123,
        "match_date": "2024-04-06",
        "kick_off": "15:30:00.000",
        "home_team": {"home_team_id": 1, "home_team_name": "Union Berlin"},
        "away_team": {"away_team_id": 2, "away_team_name": "Bayer Leverkusen"},
        "match_status": "available",
        "match_status_360": "available",
    }]
    tree_paths = {"data/events/123.json", "data/lineups/123.json", "data/three-sixty/123.json"}
    summary = summarize_matches(competition, matches, tree_paths)
    assert summary["match_count"] == 1
    assert summary["unique_team_ids"] == 2
    assert summary["event_files_present"] == 1
    assert summary["lineup_files_present"] == 1
    assert summary["three_sixty_files_present"] == 1
    assert summary["project_target_competition"] == "Bundesliga"
    assert summary["kickoff_timezone_status"] == "UNVERIFIED_SOURCE_CLOCK_NOT_CONVERTED_TO_UTC"


def test_summarize_events_counts_tactical_event_types_and_integrity():
    events = [
        {"id": "a", "index": 1, "type": {"name": "Shot"}, "shot": {"statsbomb_xg": 0.4}, "location": [100, 40], "player": {"id": 1}, "team": {"id": 2}, "period": 1, "timestamp": "00:01:00.000"},
        {"id": "b", "index": 2, "type": {"name": "Pressure"}, "location": [90, 30], "player": {"id": 3}, "team": {"id": 4}, "period": 1, "timestamp": "00:01:05.000"},
        {"id": "c", "index": 3, "type": {"name": "Pass"}, "location": [121, 40], "player": None, "team": {"id": 2}, "period": 1, "timestamp": "00:01:04.000"},
    ]
    summary = summarize_events(events, "123", {"sha256": "abc"})
    assert summary["event_count"] == 3
    assert summary["shot_events"] == 1
    assert summary["shots_with_xg"] == 1
    assert summary["pressure_events"] == 1
    assert summary["pass_events"] == 1
    assert summary["out_of_bounds_locations"] == 1
    assert summary["events_without_player"] == 1
    assert summary["non_monotonic_event_times_within_period"] == 1
    assert summary["duplicate_event_ids"] == 0


def test_summarize_lineups_and_three_sixty():
    lineups = [
        {"team_id": 1, "lineup": [{"player_id": 10, "positions": [{"position": "Centre Back"}], "cards": []}]},
        {"team_id": 2, "lineup": [{"player_id": 20, "positions": [{"position": "Striker"}, {"position": "Winger"}], "cards": [{"card_type": "Yellow Card"}]}]},
    ]
    lineup_summary = summarize_lineups(lineups, "123", {"sha256": "lineup"})
    assert lineup_summary["team_count"] == 2
    assert lineup_summary["player_count"] == 2
    assert lineup_summary["position_entries"] == 3
    assert lineup_summary["card_entries"] == 1
    frames = [{"freeze_frame": [{"player": {"id": 1}}, {"player": {"id": 2}}]}, {"freeze_frame": [{"player": {"id": 3}}]}]
    summary_360 = summarize_three_sixty(frames, "123", {"sha256": "360"})
    assert summary_360["frame_count"] == 2
    assert summary_360["average_players_per_frame"] == 1.5
    assert summary_360["min_players_per_frame"] == 1
    assert summary_360["max_players_per_frame"] == 2
