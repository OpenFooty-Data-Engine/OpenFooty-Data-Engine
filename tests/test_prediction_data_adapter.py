import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

from openfooty.prediction_data_adapter import build_stored_prediction_response, main


REQUEST = {
    "request_id": "prediction-req-0001",
    "competition_id": "eng-pl",
    "season_id": "eng-pl:2026-27",
    "home_team": "Arsenal",
    "away_team": "Chelsea",
    "kickoff_date": "2026-12-01",
}
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "contracts" / "prediction-data-response.v1.schema.json")
    .read_text(encoding="utf-8")
)


def write_csv(root, name, fields, rows):
    with (root / (name + ".csv")).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def make_store(root, target_timezone="Europe/London", duplicate=False):
    teams = [
        {"team_id": "ars", "name": "Arsenal"},
        {"team_id": "che", "name": "Chelsea"},
        {"team_id": "opp", "name": "Opponent"},
    ]
    common = {
        "source_id": "openfootball",
        "source_url": "https://github.com/openfootball/football.json",
        "retrieved_at_utc": "2026-11-28T10:00:00Z",
        "parser_version": "openfootball-parser-v1",
        "source_record_id": "",
        "record_hash": "a" * 64,
    }
    fixtures = [
        {
            **common, "fixture_id": "target-1", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team_id": "ars",
            "away_team_id": "che", "kickoff_date": "2026-12-01",
            "kickoff_time_local": "20:00", "kickoff_timezone": target_timezone,
            "status": "scheduled", "venue": "", "round": "15",
        },
        {
            **common, "fixture_id": "history-1", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "home_team_id": "ars",
            "away_team_id": "opp", "kickoff_date": "2026-11-20",
            "kickoff_time_local": "19:00", "kickoff_timezone": "Europe/London",
            "status": "finished", "venue": "", "round": "13",
        },
    ]
    if duplicate:
        fixtures.append(dict(fixtures[0], fixture_id="target-2"))
    write_csv(root, "teams", ["team_id", "name"], teams)
    write_csv(root, "fixtures", list(fixtures[0]), fixtures)
    write_csv(root, "results", ["fixture_id", "home_score", "away_score"], [
        {"fixture_id": "history-1", "home_score": "2", "away_score": "1"},
    ])
    write_csv(root, "match_statistics", ["fixture_id", "team_id", "statistic", "value"], [
        {"fixture_id": "history-1", "team_id": "ars", "statistic": "Shots", "value": "12"},
    ])


def test_valid_stored_fixture_returns_contract_v1_without_writing_to_store(tmp_path):
    make_store(tmp_path)
    before = {path.name: path.read_bytes() for path in tmp_path.glob("*.csv")}
    response = build_stored_prediction_response(REQUEST, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "DATA_AVAILABLE"
    assert response["fixture"]["kickoff_at_utc"] == "2026-12-01T20:00:00Z"
    assert response["team_profiles"]["home"]["recent_matches"][0]["goals_for"] == 2
    assert response["team_profiles"]["home"]["recent_matches"][0]["statistics"]["Shots"] == 12
    assert response["team_profiles"]["away"]["recent_matches"] == []
    Draft202012Validator(SCHEMA).validate(response)
    assert before == {path.name: path.read_bytes() for path in tmp_path.glob("*.csv")}


def test_missing_timezone_is_not_inferred_and_returns_data_incomplete(tmp_path):
    make_store(tmp_path, target_timezone="")
    response = build_stored_prediction_response(REQUEST, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "DATA_INCOMPLETE"
    assert response["fixture"] is None
    assert "fixture.kickoff_timezone_missing" in response["diagnostics"]["missing_fields"]
    Draft202012Validator(SCHEMA).validate(response)


def test_duplicate_exact_fixture_rows_are_ambiguous(tmp_path):
    make_store(tmp_path, duplicate=True)
    response = build_stored_prediction_response(REQUEST, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "FIXTURE_AMBIGUOUS"
    assert response["fixture"] is None
    Draft202012Validator(SCHEMA).validate(response)


def test_unknown_fixture_is_not_guessed(tmp_path):
    make_store(tmp_path)
    request = dict(REQUEST, kickoff_date="2026-12-02")
    response = build_stored_prediction_response(request, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "FIXTURE_NOT_FOUND"
    Draft202012Validator(SCHEMA).validate(response)


def test_nonexistent_dst_local_time_is_rejected(tmp_path):
    make_store(tmp_path)
    path = tmp_path / "fixtures.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[0]["kickoff_date"] = "2027-03-28"
    rows[0]["kickoff_time_local"] = "01:30"
    write_csv(tmp_path, "fixtures", list(rows[0]), rows)
    request = dict(REQUEST, kickoff_date="2027-03-28")
    response = build_stored_prediction_response(request, data_dir=tmp_path, now=NOW)
    assert response["response_status"] == "DATA_INCOMPLETE"
    assert "fixture.kickoff_local_time_nonexistent" in response["diagnostics"]["missing_fields"]
    Draft202012Validator(SCHEMA).validate(response)



def test_adapter_cli_emits_snapshot_error_contract_when_snapshot_is_unavailable(tmp_path, monkeypatch):
    import sys

    request_path = tmp_path / "request.json"
    output_path = tmp_path / "response.json"
    request_path.write_text(json.dumps(REQUEST), encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv",
        [
            "prediction_data_adapter", "--request", str(request_path),
            "--data-dir", str(tmp_path / "missing"),
            "--output", str(output_path),
            "--snapshot-error", "Latest successful canonical snapshot is stale.",
        ],
    )
    assert main() == 0
    response = json.loads(output_path.read_text(encoding="utf-8"))
    assert response["response_status"] == "ERROR"
    assert response["request_id"] == REQUEST["request_id"]
    assert response["error"] == {
        "code": "NO_FRESH_CANONICAL_SNAPSHOT",
        "message": "Latest successful canonical snapshot is stale.",
    }
    Draft202012Validator(SCHEMA).validate(response)


def test_adapter_cli_emits_error_contract_when_snapshot_is_unavailable(tmp_path, monkeypatch):
    import sys

    request_path = tmp_path / "request.json"
    output_path = tmp_path / "response.json"
    request_path.write_text(json.dumps(REQUEST), encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv",
        ["prediction_data_adapter", "--request", str(request_path),
         "--data-dir", str(tmp_path / "missing"), "--output", str(output_path)],
    )
    assert main() == 0
    response = json.loads(output_path.read_text(encoding="utf-8"))
    assert response["response_status"] == "ERROR"
    assert response["request_id"] == REQUEST["request_id"]
    assert response["error"]["code"] == "STORED_DATA_UNAVAILABLE"
    Draft202012Validator(SCHEMA).validate(response)
