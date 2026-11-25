import json
from pathlib import Path


def test_project_scope_limits_active_data_to_current_and_previous_season():
    path = Path(__file__).parents[1] / "config" / "project_scope.json"
    scope = json.loads(path.read_text(encoding="utf-8"))
    assert scope["status"] == "BINDING_PROJECT_OWNER_SCOPE"
    assert scope["season_window"] == {
        "current_season": 1,
        "previous_seasons": 1,
        "maximum_active_seasons": 2,
    }
    assert scope["model_form"]["window_matches"] == 10
    assert scope["model_form"]["latest_five_weight"] == 0.6
    assert scope["model_form"]["preceding_five_weight"] == 0.4
    assert scope["model_form"]["older_season_fallback"] is False
    assert "Do not retrieve" in scope["collection_rules"]["older_seasons"]



def test_runtime_season_policy_separates_feature_history_from_fixture_requests():
    path = Path(__file__).parents[1] / "config" / "season_scope.json"
    policy = json.loads(path.read_text(encoding="utf-8"))["policy"]
    assert policy["only_current_season"] is True
    assert policy["previous_season_for_features"] is True
    assert policy["maximum_active_seasons"] == 2
    assert policy["previous_season_prediction_fixture_requests"] is False
    assert policy["import_historical_seasons"] is False
