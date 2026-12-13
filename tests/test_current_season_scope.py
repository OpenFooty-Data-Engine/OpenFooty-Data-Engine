import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_two_season_scope_is_explicit_and_excludes_older_seasons():
    scope = json.loads((ROOT / "config" / "season_scope.json").read_text())
    assert scope["current_season"] == {
        "id": "2026-27", "label": "2026/27", "start_year": 2026, "end_year": 2027
    }
    assert scope["policy"]["only_current_season"] is True
    assert scope["policy"]["import_historical_seasons"] is False
    assert scope["policy"]["keep_historical_catalogue_metadata_only"] is True
    assert scope["policy"]["previous_season_for_features"] is True
    assert scope["policy"]["maximum_active_seasons"] == 2
    assert scope["policy"]["previous_season_prediction_fixture_requests"] is False
    assert "Do not retrieve or expand" in scope["policy"]["older_seasons"]


def test_openfootball_json_and_text_catalogues_only_configure_2026_27():
    for name in ("openfootball_competitions.toml", "openfootball_text_candidates.toml"):
        config = tomllib.loads((ROOT / "config" / name).read_text())
        for competition in config["competitions"]:
            assert competition["season_id"].endswith(":2026-27")
            assert "2026-27" in competition["path"]


def test_openligadb_and_open_matchday_targets_are_current_season():
    adapter = (ROOT / "src" / "openfooty" / "adapters" / "openligadb.py").read_text()
    probe = (ROOT / "src" / "openfooty" / "openligadb_probe.py").read_text()
    candidates = (ROOT / "src" / "openfooty" / "candidate_source_probes.py").read_text()
    assert "SEASON = 2026" in adapter
    assert "SEASON = 2026" in probe
    assert "fixtures_2627.csv" in candidates


def test_statsbomb_historical_payloads_are_excluded_when_no_current_season_exists():
    scope = json.loads((ROOT / "config" / "season_scope.json").read_text())
    statsbomb = scope["provider_season_mapping"]["statsbomb"]
    assert statsbomb["eligible_records_observed"] == 0
    assert "no historical payload download" in statsbomb["action"]


def test_other_candidate_sources_are_not_mistaken_for_current_season_feeds():
    scope = json.loads((ROOT / "config" / "season_scope.json").read_text())
    assert "qualification only" in scope["provider_season_mapping"]["openfootapi"]["action"]
    assert "written permission" in scope["provider_season_mapping"]["football_data_co_uk"]["action"]
    assert "no data import" in scope["provider_season_mapping"]["openplay"]["action"]
