from __future__ import annotations

from openfooty.completeness import build_field_completeness
from openfooty.csv_store import CsvStore


def _prov():
    return {
        "source_id": "openfootball",
        "source_url": "https://example.invalid/data",
        "retrieved_at_utc": "2026-11-20T10:00:00Z",
        "parser_version": "1",
        "record_hash": "a" * 64,
    }


def test_field_completeness_measures_present_and_missing_fields(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "", "status": "scheduled", "venue": "", "round": "1",
    }])
    store.write("results", [{
        **_prov(), "fixture_id": "f1", "home_score": "", "away_score": "",
        "half_time_home_score": "", "half_time_away_score": "", "result_status": "",
    }])
    store.write("source_observations", [{
        **_prov(), "observation_id": "o1", "dataset": "fixtures",
        "entity_key": "eng-pl|2026-12-20|h|a", "field_name": "venue",
        "observed_value": "Stadium", "observed_at_utc": "2026-11-20T10:00:00Z",
    }])

    report = build_field_completeness(
        store, generated_at_utc="2026-11-21T00:00:00Z", freshness_days=21
    )
    cells = {
        (cell["competition_id"], cell["dataset"], cell["field_name"]): cell
        for cell in report["competition_field_matrix"]
    }
    assert cells[("eng-pl", "fixtures", "status")]["status"] == "COMPLETE"
    assert cells[("eng-pl", "fixtures", "venue")]["status"] == "MISSING"
    assert cells[("eng-pl", "results", "home_score")]["status"] == "MISSING"
    assert report["summary"]["current_season_fixtures"] == 1
    assert report["summary"]["provider_observation_cells"] == 1
    assert report["summary"]["overall_completeness"] < 1


def test_field_completeness_uses_no_denominator_for_absent_datasets(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_prov(), "season_id": "eng-pl:2026-27", "competition_id": "eng-pl",
        "season_name": "2026-27", "is_current": "true",
    }])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "h", "away_team_id": "a",
        "kickoff_date": "2026-12-20", "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "venue": "Stadium", "round": "1",
    }])
    report = build_field_completeness(store, generated_at_utc="2026-11-21T00:00:00Z")
    cells = {
        (cell["competition_id"], cell["dataset"], cell["field_name"]): cell
        for cell in report["competition_field_matrix"]
    }
    assert cells[("eng-pl", "standings", "points")]["status"] == "NO_DENOMINATOR"
