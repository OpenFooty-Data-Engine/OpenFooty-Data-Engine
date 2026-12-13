import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from openfooty.prediction_fixture_catalogue import (
    FixtureCatalogueError,
    build_fixture_catalogue,
    main,
    validate_catalogue_request,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
REQUEST = {
    "request_id": "catalogue-20261128-01",
    "search_term": "",
    "competition_id": "",
    "season_id": "",
    "window_days": 7,
}
ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "contracts" / "fixture-catalogue-response.v1.schema.json")
    .read_text(encoding="utf-8")
)


def write_csv(root, name, fields, rows):
    with (root / (name + ".csv")).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def make_store(root, timezone_value=""):
    teams = [
        {"team_id": "ars", "name": "Arsenal"},
        {"team_id": "che", "name": "Chelsea"},
        {"team_id": "liv", "name": "Liverpool"},
    ]
    common = {
        "source_id": "openfootball",
        "source_url": "https://github.com/openfootball/football.json",
        "retrieved_at_utc": "2026-11-28T10:00:00Z",
        "parser_version": "openfootball-parser-v1",
        "source_record_id": "",
        "record_hash": "a" * 64,
    }
    fields = [
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash", "fixture_id", "competition_id",
        "season_id", "home_team_id", "away_team_id", "kickoff_date",
        "kickoff_time_local", "kickoff_timezone", "status", "venue", "round",
    ]
    fixtures = [
        {
            **common, "fixture_id": "future-1", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team_id": "ars",
            "away_team_id": "che", "kickoff_date": "2026-12-01",
            "kickoff_time_local": "20:00", "kickoff_timezone": timezone_value,
            "status": "scheduled", "venue": "", "round": "15",
        },
        {
            **common, "fixture_id": "future-2", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team_id": "liv",
            "away_team_id": "che", "kickoff_date": "2026-12-03",
            "kickoff_time_local": "18:30", "kickoff_timezone": "",
            "status": "scheduled", "venue": "", "round": "15",
        },
        {
            **common, "fixture_id": "outside-window", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team_id": "ars",
            "away_team_id": "liv", "kickoff_date": "2026-12-20",
            "kickoff_time_local": "16:00", "kickoff_timezone": "",
            "status": "scheduled", "venue": "", "round": "18",
        },
        {
            **common, "fixture_id": "previous-season", "competition_id": "eng-pl",
            "season_id": "eng-pl:2025-26", "home_team_id": "ars",
            "away_team_id": "che", "kickoff_date": "2026-12-01",
            "kickoff_time_local": "20:00", "kickoff_timezone": "",
            "status": "scheduled", "venue": "", "round": "15",
        },
    ]
    write_csv(root, "teams", ["team_id", "name"], teams)
    write_csv(root, "fixtures", fields, fixtures)


def test_catalogue_returns_current_season_date_candidates_without_claiming_readiness(tmp_path):
    make_store(tmp_path)
    response = build_fixture_catalogue(REQUEST, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "CATALOGUE_AVAILABLE"
    assert [row["fixture_id"] for row in response["fixtures"]] == ["future-1", "future-2"]
    assert all(row["prediction_ready"] is False for row in response["fixtures"])
    assert all(row["lifecycle_status"] == "unknown" for row in response["fixtures"])
    assert response["fixtures"][0]["kickoff_at_utc"] is None
    assert "kickoff_timezone_missing" in response["fixtures"][0]["missing_fields"]
    Draft202012Validator(SCHEMA).validate(response)


def test_search_term_filters_exact_stored_team_names(tmp_path):
    make_store(tmp_path)
    request = dict(REQUEST, search_term="arsenal")
    response = build_fixture_catalogue(request, data_dir=tmp_path, now=NOW)
    assert [row["fixture_id"] for row in response["fixtures"]] == ["future-1"]


def test_no_match_returns_empty_catalogue_not_guessed_fixture(tmp_path):
    make_store(tmp_path)
    request = dict(REQUEST, search_term="Manchester City")
    response = build_fixture_catalogue(request, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "NO_FIXTURES_FOUND"
    assert response["fixtures"] == []
    Draft202012Validator(SCHEMA).validate(response)


def test_catalogue_window_is_bounded_and_current_season_only(tmp_path):
    make_store(tmp_path)
    request = dict(REQUEST, window_days=3)
    response = build_fixture_catalogue(request, data_dir=tmp_path, now=NOW)
    assert response["diagnostics"]["matched_count"] == 1
    assert response["source_calendar_window"]["end_date"] == "2026-12-01"


def test_result_limit_is_reported_without_silent_truncation(tmp_path):
    make_store(tmp_path)
    response = build_fixture_catalogue(REQUEST, data_dir=tmp_path, now=NOW, max_results=1)
    assert response["diagnostics"]["matched_count"] == 2
    assert response["diagnostics"]["returned_count"] == 1
    assert response["diagnostics"]["truncated"] is True


def test_default_catalogue_returns_every_matching_fixture_over_250(tmp_path):
    make_store(tmp_path)
    path = tmp_path / "fixtures.csv"
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    template = dict(rows[0])
    for index in range(300):
        row = dict(template)
        row["fixture_id"] = f"unbounded-{index:03d}"
        row["kickoff_date"] = "2026-12-01"
        row["source_record_id"] = row["fixture_id"]
        rows.append(row)
    write_csv(tmp_path, "fixtures", fields, rows)

    response = build_fixture_catalogue(REQUEST, data_dir=tmp_path, now=NOW)

    assert response["diagnostics"]["matched_count"] == 302
    assert response["diagnostics"]["returned_count"] == 302
    assert response["diagnostics"]["truncated"] is False
    assert len(response["fixtures"]) == 302


@pytest.mark.parametrize("changes", [
    {"window_days": 0},
    {"window_days": 15},
    {"window_days": True},
    {"request_id": "bad"},
    {"extra": "field"},
])
def test_invalid_catalogue_requests_are_rejected(changes):
    request = dict(REQUEST)
    request.update(changes)
    with pytest.raises(FixtureCatalogueError):
        validate_catalogue_request(request)



def test_explicit_timezone_can_produce_utc_but_never_prediction_readiness(tmp_path):
    make_store(tmp_path, timezone_value="Europe/London")
    request = dict(REQUEST, search_term="Arsenal")
    response = build_fixture_catalogue(request, data_dir=tmp_path, now=NOW)
    fixture = response["fixtures"][0]
    assert fixture["kickoff_at_utc"] == "2026-12-01T20:00:00Z"
    assert fixture["lifecycle_status"] == "unknown"
    assert fixture["prediction_ready"] is False
    Draft202012Validator(SCHEMA).validate(response)


def test_catalogue_cli_emits_structured_error_when_snapshot_is_unavailable(tmp_path, monkeypatch):
    import sys

    request_path = tmp_path / "request.json"
    output_path = tmp_path / "response.json"
    request_path.write_text(json.dumps(REQUEST), encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv",
        ["prediction_fixture_catalogue", "--request", str(request_path),
         "--data-dir", str(tmp_path / "missing"), "--output", str(output_path)],
    )
    assert main() == 0
    response = json.loads(output_path.read_text(encoding="utf-8"))
    assert response["response_status"] == "ERROR"
    assert response["error"]["code"] == "STORED_CATALOGUE_UNAVAILABLE"
    Draft202012Validator(SCHEMA).validate(response)



def test_catalogue_workflow_uses_configured_current_season_for_snapshot_validation():
    workflow = (
        ROOT / ".github" / "workflows" / "prediction-fixture-catalogue.yml"
    ).read_text(encoding="utf-8")
    assert 'validate_canonical_fixture_snapshot("snapshot/processed")' in workflow
    assert 'current_season="2026-27"' not in workflow
