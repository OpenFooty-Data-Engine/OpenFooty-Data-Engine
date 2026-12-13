import json
from datetime import datetime, timedelta, timezone

import pytest

from openfooty.espn_tactical_features import (
    METRIC_MAP,
    build_espn_tactical_features,
    load_espn_summary_archive,
    normalize_target_fixtures,
)


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def digest(payload):
    import hashlib
    return hashlib.sha256(canonical(payload).encode()).hexdigest()


def metric_values(possession=55, shots=10):
    values = {
        "totalShots": shots,
        "shotsOnTarget": 5,
        "blockedShots": 2,
        "wonCorners": 3,
        "foulsCommitted": 8,
        "offsides": 1,
        "yellowCards": 1,
        "redCards": 0,
        "possessionPct": possession,
        "totalPasses": 500,
        "accuratePasses": 400,
        "totalCrosses": 15,
        "accurateCrosses": 5,
        "totalLongBalls": 30,
        "accurateLongBalls": 15,
        "totalTackles": 20,
        "effectiveTackles": 15,
        "interceptions": 10,
        "totalClearance": 25,
        "effectiveClearance": 20,
        "saves": 3,
        "penaltyKickShots": 0,
        "penaltyKickGoals": 0,
    }
    return values


def observation(event_id, kickoff, season_year, home_possession, *, missing_cross=False):
    home_metrics = metric_values(home_possession)
    away_metrics = metric_values(45)
    if missing_cross:
        home_metrics.pop("totalCrosses")
    teams = [
        {"home_away": "home", "team_id": "H", "team_name": "Home FC", "metrics": home_metrics},
        {"home_away": "away", "team_id": "A", "team_name": "Away FC", "metrics": away_metrics},
    ]
    home_raw, away_raw = "2", "1"
    home_goals, away_goals = 2, 1
    team_hash = digest(teams)
    result_hash = digest({
        "home_score_raw": home_raw,
        "away_score_raw": away_raw,
        "home_goals": home_goals,
        "away_goals": away_goals,
    })
    record_hash = digest({
        "team_stats_sha256": team_hash,
        "match_result_sha256": result_hash,
    })
    retrieved = (
        datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        + timedelta(hours=2)
    ).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    season_label = "2025/26" if season_year == 2025 else "2026/27"
    return {
        "source_id": "espn",
        "source_event_id": str(event_id),
        "competition_slug": "eng.1",
        "season_year": season_year,
        "season_label": season_label,
        "home_team_id": "H",
        "home_team": "Home FC",
        "away_team_id": "A",
        "away_team": "Away FC",
        "home_score_raw": home_raw,
        "away_score_raw": away_raw,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "score_complete": True,
        "kickoff_utc": kickoff,
        "source_retrieved_at_utc": retrieved,
        "fixture_retrieved_at_utc": retrieved,
        "status": "completed",
        "summary_source_url": f"https://site.api.espn.com/summary?event={event_id}",
        "fixture_source_url": f"https://site.api.espn.com/scoreboard?event={event_id}",
        "teams": teams,
        "team_stats_sha256": team_hash,
        "match_result_sha256": result_hash,
        "record_sha256": record_hash,
        "source_response_sha256": "a" * 64,
    }


def write_archive(root, observations):
    index = {"schema_version": 1, "observations": {}, "revisions": {}}
    for obs in observations:
        key = f"{obs['season_label']}/{obs['competition_slug']}/{obs['source_event_id']}"
        path = f"observations/{obs['season_label'].replace('/', '-')}/{obs['source_event_id']}.json"
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(obs), encoding="utf-8")
        index["observations"][key] = {
            "path": path,
            "latest_revision_path": None,
            "source_event_id": obs["source_event_id"],
            "competition_slug": obs["competition_slug"],
            "season_year": obs["season_year"],
            "record_sha256": obs["record_sha256"],
            "team_stats_sha256": obs["team_stats_sha256"],
        }
    (root / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")


def target_report(*, retrieved="2026-11-25T12:00:00Z"):
    return {
        "source_id": "espn",
        "fixtures": [{
            "source_event_id": "TARGET",
            "season": 2026,
            "competition_slug": "eng.1",
            "home_team_id": "H",
            "away_team_id": "A",
            "kickoff_utc": "2026-11-25T20:00:00Z",
            "retrieved_at_utc": retrieved,
            "status": "scheduled",
            "status_completed": False,
            "source_url": "https://site.api.espn.com/scoreboard?event=TARGET",
        }],
    }


def make_ten_match_archive(root, *, missing_cross=False):
    rows = []
    for i in range(10):
        season_year = 2025 if i < 5 else 2026
        if season_year == 2025:
            kickoff = datetime(2026, 5, 1, tzinfo=timezone.utc) + timedelta(days=i)
        else:
            kickoff = datetime(2026, 11, 1, tzinfo=timezone.utc) + timedelta(days=i)
        kickoff_text = kickoff.isoformat().replace("+00:00", "Z")
        rows.append(observation(
            f"M{i}",
            kickoff_text,
            season_year,
            50 + i,
            missing_cross=missing_cross and i == 0,
        ))
    write_archive(root, rows)


def test_archive_loader_maps_team_metrics_and_excludes_older_seasons(tmp_path):
    rows = [
        observation("OLD", "2024-05-01T12:00:00Z", 2024, 50),
        observation("CUR", "2026-11-01T12:00:00Z", 2026, 55),
    ]
    write_archive(tmp_path, rows)
    loaded = load_espn_summary_archive(tmp_path)
    assert len(loaded["history_matches"]) == 1
    assert loaded["scope_counts"]["older_season_observations_excluded"] == 1
    assert loaded["team_statistics"][0]["possession_percent"] == 55.0
    assert loaded["team_statistics"][0]["shots"] == 10
    assert "tracked_xg" not in loaded["team_statistics"][0]


def test_espn_tactical_features_use_last10_and_60_40_weights(tmp_path):
    make_ten_match_archive(tmp_path)
    report = build_espn_tactical_features(tmp_path, target_report())
    assert report["feature_count"] == 1
    feature = report["features"][0]
    assert feature["home_team"]["history_match_count"] == 10
    assert feature["away_team"]["history_match_count"] == 10
    assert feature["home_team"]["history_complete"] is True
    assert feature["home_team"]["playing_style"]["possession_percent"] == 55.0
    assert feature["home_team"]["attacking_approach"]["tracked_xg"] is None
    assert feature["tactical_matchup"]["compatibility_score"] is None
    assert feature["readiness"]["prediction_ready"] is False
    assert report["prediction_ready"] is False


def test_missing_optional_metric_is_not_imputed(tmp_path):
    make_ten_match_archive(tmp_path, missing_cross=True)
    report = build_espn_tactical_features(tmp_path, target_report())
    feature = report["features"][0]
    assert feature["home_team"]["playing_style"]["crosses_per_100_passes"] is None
    assert feature["home_team"]["feature_coverage"]["crosses_per_100_passes"]["complete"] is False


def test_target_retrieval_at_or_after_kickoff_is_rejected():
    with pytest.raises(ValueError, match="retrieved at/after kickoff"):
        normalize_target_fixtures(
            target_report(retrieved="2026-11-25T20:00:00Z")
        )


def test_metric_map_covers_expected_espn_team_stats():
    assert len(METRIC_MAP) == 23
    assert METRIC_MAP["possessionPct"] == "possession_percent"
    assert METRIC_MAP["effectiveTackles"] == "effective_tackles"
