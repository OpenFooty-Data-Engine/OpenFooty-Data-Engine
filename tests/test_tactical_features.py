from __future__ import annotations

import hashlib
import zipfile
from datetime import date, timedelta

import pytest

from openfooty.tactical_features import (
    build_tactical_features,
    load_11footy_tactical_inputs,
)


def _match(match_id, kickoff, home, away, *, season="270"):
    return {
        "match_id": match_id,
        "source_id": "11footy",
        "source_record_id": match_id,
        "record_hash": f"match-hash-{match_id}",
        "source_url": "https://example.test/11footy.zip",
        "retrieved_at_utc": "2026-11-24T12:00:00Z",
        "season_id": season,
        "competition_id": "1",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_utc": kickoff,
        "status": "played",
        "home_goals": "1",
        "away_goals": "0",
    }


def _target():
    return {
        "fixture_id": "target-1",
        "competition_id": "1",
        "season_id": "270",
        "home_team_id": "A",
        "away_team_id": "B",
        "kickoff_utc": "2026-11-25T18:00:00Z",
        "source_id": "espn",
        "source_record_id": "espn-target-1",
        "record_hash": "target-hash",
        "source_url": "https://example.test/target",
        "retrieved_at_utc": "2026-11-25T12:00:00Z",
    }


def _history_and_layers():
    matches = []
    stats = []
    shots = []
    events = []
    sheets = []
    for team, prefix, start in (
        ("A", "a", date(2026, 11, 1)),
        ("B", "b", date(2026, 10, 20)),
    ):
        for i in range(10):
            day = start + timedelta(days=i)
            match_id = f"{prefix}-match-{i}"
            opponent = f"{prefix}-opponent-{i}"
            matches.append(_match(
                match_id, f"{day.isoformat()}T15:00:00Z",
                team, opponent,
            ))
            accurate_passes = 90 if i >= 5 else 80
            xg = 0.1 if i < 5 else 0.2
            feed = {
                "match_id": match_id,
                "team_id": team,
                "layer": "feed",
                "shots": "2",
                "shots_on_target": "1",
                "shots_blocked": "1",
                "corners": "5",
                "fouls": "8",
                "offsides": "2",
                "yellow_cards": "1",
                "red_cards": "0",
                "possession_percent": "55" if team == "A" else "45",
                "passes": "100",
                "accurate_passes": str(accurate_passes),
                "crosses": "10",
                "accurate_crosses": "5",
                "long_balls": "20",
                "accurate_long_balls": "10",
                "tackles": "10",
                "effective_tackles": "8",
                "interceptions": "4",
                "clearances": "15",
                "effective_clearances": "12",
                "saves": "2",
                "penalties_taken": "0",
                "penalties_scored": "0",
                "woodwork": "",
            }
            stats.append(feed)
            stats.append(dict(feed, layer="report", possession_percent="99"))
            for shot_index in range(2):
                shot_id = f"{match_id}-shot-{shot_index}"
                shots.append({
                    "match_id": match_id,
                    "shot_id": shot_id,
                    "team_id": team,
                    "layer": "tracked",
                    "xg": str(xg / 2),
                    "distance_m": "12",
                    "zone": "penalty_area",
                    "situation": "open_play",
                })
                shots.append({
                    "match_id": match_id,
                    "shot_id": shot_id,
                    "team_id": team,
                    "layer": "commentary",
                    "xg": "",
                    "distance_m": "",
                    "zone": "",
                    "situation": "",
                })
            events.append({
                "match_id": match_id,
                "event_id": f"{match_id}-pbp",
                "team_id": team,
                "layer": "play_by_play",
                "kind": "foul",
            })
            events.append({
                "match_id": match_id,
                "event_id": f"{match_id}-summary",
                "team_id": team,
                "layer": "summary",
                "kind": "foul",
            })
            sheets.append({
                "match_id": match_id,
                "team_id": team,
                "formation": "4-3-3",
                "starters_count": "11",
                "bench_count": "9",
            })
    return matches, stats, shots, events, sheets


def test_tactical_profiles_use_feed_tracked_and_play_by_play_layers_separately():
    matches, stats, shots, events, sheets = _history_and_layers()
    result = build_tactical_features(
        matches, stats, shots, events, sheets, [_target()],
        current_season_id="270",
        previous_season_id="269",
        archive_sha256="a" * 64,
    )[0]

    home = result["home_team"]
    assert home["history_complete"] is True
    assert home["playing_style"]["pass_accuracy_percent"] == 86.0
    assert home["playing_style"]["possession_percent"] == 55.0
    assert home["attacking_approach"]["tracked_xg"] == 0.16
    assert home["attacking_approach"]["xg_per_tracked_shot"] == 0.08
    assert home["attacking_approach"]["penalty_area_shot_share"] == 1.0
    assert home["defensive_structure"]["defensive_actions"] == 30.0
    assert home["event_context"]["event_fouls"] == 1.0
    assert home["formation_profile"]["weighted_formation_shares"] == {"4-3-3": 1.0}
    assert result["source"]["report_rows_preserved_not_merged"] == 20
    assert result["source"]["summary_rows_preserved_not_merged"] == 20
    assert result["source"]["commentary_rows_preserved_not_merged"] == 40
    assert result["tactical_matchup"]["compatibility_score"] is None
    assert result["readiness"]["prediction_ready"] is False


def test_summary_and_commentary_layers_never_fill_missing_play_by_play_or_tracked_data():
    matches, stats, shots, events, sheets = _history_and_layers()
    events = [
        row for row in events
        if not (row["match_id"] == "a-match-0" and row["layer"] == "play_by_play")
    ]
    shots = [
        row for row in shots
        if not (row["match_id"] == "a-match-0" and row["layer"] == "tracked")
    ]
    result = build_tactical_features(
        matches, stats, shots, events, sheets, [_target()],
        current_season_id="270",
        previous_season_id="269",
        archive_sha256="b" * 64,
    )[0]
    home = result["home_team"]
    assert home["event_context"]["event_fouls"] is None
    assert home["feature_coverage"]["event_fouls"]["complete"] is False
    assert home["attacking_approach"]["tracked_xg"] is None
    assert home["missing_layer_counts"]["play_by_play_events"] == 1
    assert home["missing_layer_counts"]["tracked_shots_missing_when_feed_positive"] == 1
    assert "MISSING_PLAY_BY_PLAY_LAYER" in home["quality_flags"]


def test_feed_metrics_are_null_when_one_selected_feed_row_is_missing():
    matches, stats, shots, events, sheets = _history_and_layers()
    stats = [
        row for row in stats
        if not (row["match_id"] == "a-match-0" and row["layer"] == "feed")
    ]
    result = build_tactical_features(
        matches, stats, shots, events, sheets, [_target()],
        current_season_id="270",
        previous_season_id="269",
        archive_sha256="c" * 64,
    )[0]
    home = result["home_team"]
    assert home["playing_style"]["possession_percent"] is None
    assert home["feature_coverage"]["possession_percent"]["available_values"] == 9
    assert home["feature_coverage"]["possession_percent"]["complete"] is False
    assert "MISSING_TEAM_STATISTICS_FEED" in home["quality_flags"]


def test_zero_shots_are_not_converted_to_missing_xg_when_feed_confirms_zero():
    matches, stats, shots, events, sheets = _history_and_layers()
    feed = next(row for row in stats if row["match_id"] == "a-match-0" and row["layer"] == "feed")
    feed["shots"] = "0"
    feed["shots_on_target"] = "0"
    feed["shots_blocked"] = "0"
    shots = [
        row for row in shots
        if not (row["match_id"] == "a-match-0" and row["layer"] == "tracked")
    ]
    result = build_tactical_features(
        matches, stats, shots, events, sheets, [_target()],
        current_season_id="270",
        previous_season_id="269",
        archive_sha256="d" * 64,
    )[0]
    first = next(row for row in result["home_team"]["match_level_features"] if row["match_id"] == "a-match-0")
    assert first["metrics"]["tracked_xg"] == 0.0
    assert first["metrics"]["xg_per_tracked_shot"] is None


def test_duplicate_layer_keys_and_invalid_xg_fail_closed():
    matches, stats, shots, events, sheets = _history_and_layers()
    with pytest.raises(ValueError, match="duplicate key"):
        build_tactical_features(
            matches, stats + [dict(stats[0])], shots, events, sheets, [_target()],
            current_season_id="270",
            previous_season_id="269",
            archive_sha256="e" * 64,
        )

    invalid = [dict(row) for row in shots]
    next(row for row in invalid if row["layer"] == "tracked")["xg"] = "1.5"
    with pytest.raises(ValueError, match="outside"):
        build_tactical_features(
            matches, stats, invalid, events, sheets, [_target()],
            current_season_id="270",
            previous_season_id="269",
            archive_sha256="f" * 64,
        )


def test_archive_loader_verifies_hash_and_limits_table_rows_to_two_seasons(tmp_path):
    members = {
        "seasons.csv": (
            "season_id,competition_id\n269,1\n270,1\n"
        ),
        "competitions.csv": (
            "competition_id,code,name\n1,PL,Premier League\n"
        ),
        "matches.csv": (
            "match_id,season_id,competition_code,kickoff_utc,home_team_id,away_team_id,status,home_goals,away_goals\n"
            "old,268,PL,2024-10-01T15:00:00Z,X,Y,played,1,0\n"
            "prev,269,PL,2025-10-01T15:00:00Z,A,B,played,1,0\n"
            "curr,270,PL,2026-10-01T15:00:00Z,A,B,played,1,0\n"
        ),
        "match_team_statistics.csv": "match_id,team_id,layer,shots\nprev,A,feed,2\nold,X,feed,1\n",
        "shots.csv": "match_id,shot_id,team_id,layer,xg\nprev,s1,A,tracked,0.2\nold,s2,X,tracked,0.1\n",
        "match_events.csv": "match_id,event_id,team_id,layer,kind\nprev,e1,A,play_by_play,foul\nold,e2,X,play_by_play,foul\n",
        "match_team_sheets.csv": "match_id,team_id,formation\nprev,A,4-3-3\nold,X,4-4-2\n",
    }
    archive_path = tmp_path / "tiny.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for name, text in members.items():
            archive.writestr(name, text)
    payload = archive_path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    result = load_11footy_tactical_inputs(
        archive_path,
        retrieved_at_utc="2026-11-24T12:00:00Z",
        current_season_id="270",
        previous_season_id="269",
        expected_sha256=digest,
        expected_size=len(payload),
    )
    assert result["archive_sha256"] == digest
    assert result["scope_counts"]["active_season_match_rows"] == 2
    assert result["scope_counts"]["older_season_match_rows_excluded"] == 1
    assert len(result["team_statistics"]) == 1
    assert len(result["shots"]) == 1
    assert len(result["events"]) == 1
    assert len(result["team_sheets"]) == 1

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_11footy_tactical_inputs(
            archive_path,
            retrieved_at_utc="2026-11-24T12:00:00Z",
            current_season_id="270",
            previous_season_id="269",
            expected_sha256="0" * 64,
            expected_size=len(payload),
        )


def test_invalid_archive_digest_and_target_fixture_leakage_fail_closed():
    matches, stats, shots, events, sheets = _history_and_layers()
    with pytest.raises(ValueError, match="hexadecimal archive"):
        build_tactical_features(
            matches, stats, shots, events, sheets, [_target()],
            current_season_id="270",
            previous_season_id="269",
            archive_sha256="not-a-hash",
        )
    target = _target()
    matches.append(_match(
        target["fixture_id"], target["kickoff_utc"],
        target["home_team_id"], target["away_team_id"],
    ))
    with pytest.raises(ValueError, match="also present in history"):
        build_tactical_features(
            matches, stats, shots, events, sheets, [target],
            current_season_id="270",
            previous_season_id="269",
            archive_sha256="1" * 64,
        )
