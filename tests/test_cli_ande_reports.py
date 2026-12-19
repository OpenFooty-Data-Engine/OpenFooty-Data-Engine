import hashlib
import json
import sys
from pathlib import Path

import pytest

from openfooty import cli
from openfooty.csv_store import CsvStore

NOW = "2026-12-01T00:00:00Z"
CONTRACT = (
    Path(__file__).resolve().parents[1]
    / "docs/ande/contracts/ande_market_requirements.v1.example.json"
)


def _fixture(fixture_id, kickoff_date, status, *, home="home", away="away"):
    return {
        "fixture_id": fixture_id,
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_date": kickoff_date,
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": status,
        "source_id": "test",
        "source_url": "https://example.invalid/fixtures",
        "retrieved_at_utc": "2026-11-30T10:00:00Z",
        "parser_version": "1",
        "record_hash": hashlib.sha256(fixture_id.encode()).hexdigest(),
    }


def _provenance(fixture_id, field):
    stamp = "2026-11-30T12:00:00Z"
    return {
        "fixture_id": fixture_id,
        "field_name": field,
        "provenance_status": "VERIFIED",
        "verified_at_utc": stamp,
        "valid_from_utc": stamp,
        "source_id": "test",
        "source_url": "https://example.invalid/provenance",
        "record_hash": hashlib.sha256(f"{fixture_id}:{field}".encode()).hexdigest(),
    }


def _seed_store(data_dir):
    store = CsvStore(data_dir)
    store.write(
        "seasons",
        [
            {
                "season_id": "eng-pl:2026-27",
                "competition_id": "eng-pl",
                "season_name": "2026-27",
                "is_current": "true",
            }
        ],
    )
    store.write(
        "teams",
        [{"team_id": "home", "name": "Home"}, {"team_id": "away", "name": "Away"}],
    )
    fixtures = [
        _fixture("f-new", "2026-12-20", "scheduled"),
        *[
            _fixture(f"h{index}", f"2026-09-{index + 1:02d}", "completed")
            for index in range(10)
        ],
    ]
    store.write("fixtures", fixtures)
    store.write(
        "results",
        [
            {
                "fixture_id": f"h{index}",
                "home_score": "2",
                "away_score": "1",
                "result_status": "final",
                "source_id": "test",
                "source_url": "https://example.invalid/results",
                "retrieved_at_utc": "2026-11-30T10:00:00Z",
                "record_hash": hashlib.sha256(f"result-h{index}".encode()).hexdigest(),
            }
            for index in range(10)
        ],
    )
    store.write(
        "fixture_field_provenance",
        [_provenance(item["fixture_id"], "kickoff_timezone") for item in fixtures],
    )
    store.write(
        "team_performance",
        [
            {
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
                "team_id": team_id,
                "matches_played": "10",
                "average_goals_for": "1.5",
                "average_goals_against": "1.2",
                "clean_sheets": "3",
                "failed_to_score": "2",
                "form_last_5": "WWDLW",
                "source_id": "test",
                "source_url": "https://example.invalid/performance",
                "retrieved_at_utc": "2026-11-30T10:00:00Z",
                "record_hash": hashlib.sha256(f"perf-{team_id}".encode()).hexdigest(),
            }
            for team_id in ("home", "away")
        ],
    )


def test_ande_market_readiness_cli_writes_report(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    _seed_store(data_dir)
    output = tmp_path / "reports" / "market.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty",
            "ande-market-readiness",
            "--data-dir",
            str(data_dir),
            "--output",
            str(output),
            "--contract",
            str(CONTRACT),
            "--generated-at",
            NOW,
            "--freshness-hours",
            "168",
        ],
    )

    cli.main()

    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["report_version"] == "ande-market-readiness-v1"
    assert report["summary"]["markets"] == 6
    assert report["summary"]["ready"] == 4
    assert any(
        item["fixture_id"] == "f-new"
        and item["market_id"] == "match_outcome"
        and item["status"] in {"CORE_READY", "FULL_READY"}
        for item in report["assessments"]
    )


def test_ande_field_coverage_cli_writes_custom_field(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    _seed_store(data_dir)
    output = tmp_path / "reports" / "coverage.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty",
            "ande-field-coverage",
            "--data-dir",
            str(data_dir),
            "--output",
            str(output),
            "--field",
            "fixtures.kickoff_timezone",
            "--generated-at",
            NOW,
            "--cutoff-hours",
            "168",
        ],
    )

    cli.main()

    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["report_version"] == "field-coverage-v1"
    assert len(report["fields"]) == 1
    row = report["fields"][0]
    assert row["field"] == "kickoff_timezone"
    assert row["eligible"] == 11
    assert row["verified"] == 11
    assert row["fresh"] == 11


def test_ande_field_coverage_cli_uses_default_fields(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    _seed_store(data_dir)
    output = tmp_path / "reports" / "coverage.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty",
            "ande-field-coverage",
            "--data-dir",
            str(data_dir),
            "--output",
            str(output),
            "--generated-at",
            NOW,
        ],
    )

    cli.main()

    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["summary"]["field_rows"] == 17
    assert report["summary"]["unsupported_field_rows"] == 0


def test_ande_field_coverage_cli_rejects_malformed_field(tmp_path, monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openfooty",
            "ande-field-coverage",
            "--data-dir",
            str(tmp_path / "data"),
            "--output",
            str(tmp_path / "coverage.json"),
            "--field",
            "fixtures",
        ],
    )

    with pytest.raises(SystemExit):
        cli.main()
