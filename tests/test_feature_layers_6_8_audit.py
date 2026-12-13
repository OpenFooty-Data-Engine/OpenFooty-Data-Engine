import json
from pathlib import Path


def test_feature_layers_6_8_audit_preserves_coverage_and_gates():
    root = Path(__file__).parents[1]
    path = root / "data/verification/feature_layers_6_8_coverage_audit_2026-11-27.json"
    report = json.loads(path.read_text(encoding="utf-8"))

    assert report["layer_6_standings"]["rows"] == 960
    assert report["layer_6_standings"]["duplicate_season_matchday_team_keys"] == 0
    assert report["layer_7_match_statistics"]["team_statistics"]["feed_rows"] == 960
    assert report["layer_7_match_statistics"]["shots"]["matches_without_tracked_shot_rows"] == 12
    assert report["layer_8_player_information_and_availability"]["player_absences"]["kind_unknown"] == 323
    assert report["layer_8_player_information_and_availability"]["fpl_snapshot"]["snapshot_count"] == 2
    assert report["datasportsapi_feature_snapshot_pilot"]["first_attempt"]["http_status"] == 400
    assert report["datasportsapi_feature_snapshot_pilot"]["first_attempt"]["retry_performed"] is False
    assert report["datasportsapi_feature_snapshot_pilot"]["corrected_run"]["requests_attempted"] == 40
    assert report["datasportsapi_feature_snapshot_pilot"]["corrected_run"]["status"] == "COMPLETED"
    assert report["layer_6_standings"]["official_validation"]["same_day_exact_rows"] == 42
    assert report["project_policy"]["public_accessibility_is_blanket_private_use_permission"] is True
    assert report["production_decision"]["player_availability_feature_activated"] is False
