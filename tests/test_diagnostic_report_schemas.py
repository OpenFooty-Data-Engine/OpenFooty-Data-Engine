import json
from pathlib import Path

from jsonschema import Draft202012Validator

from openfooty.audit import audit_collection
from openfooty.coverage import build_current_season_coverage
from openfooty.csv_store import CsvStore


ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "collection_audit": ROOT / "schemas" / "collection_audit.v4.schema.json",
    "coverage": ROOT / "schemas" / "current_season_coverage.v1.schema.json",
}


def _validate_report(schema_name, report):
    schema = json.loads(SCHEMAS[schema_name].read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(report)


def _provenance():
    return {
        "source_id": "test-source",
        "source_url": "https://example.invalid/source.json",
        "retrieved_at_utc": "2026-11-22T07:00:00Z",
        "parser_version": "1",
    }


def test_collection_audit_output_matches_versioned_schema(tmp_path):
    store = CsvStore(tmp_path)
    store.write("competitions", [{
        **_provenance(), "competition_id": "league", "name": "League",
    }])
    store.write("seasons", [{
        **_provenance(), "season_id": "league:2026", "competition_id": "league",
    }])
    store.write("teams", [
        {**_provenance(), "team_id": "home", "name": "Home"},
        {**_provenance(), "team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [{
        **_provenance(), "fixture_id": "fixture", "competition_id": "league",
        "season_id": "league:2026", "home_team_id": "home", "away_team_id": "away",
        "kickoff_date": "2026-11-22", "kickoff_time_local": "20:00",
        "kickoff_timezone": "", "status": "finished",
    }])
    store.write("results", [{
        **_provenance(), "fixture_id": "fixture", "home_score": "2",
        "away_score": "1", "result_status": "final",
    }])
    catalogue = {
        "source_id": "test-source",
        "competitions": [{
            "competition_id": "league", "name": "League", "expected_match_count": 1,
        }],
    }

    report = audit_collection(
        store, catalogue, retrieved_at_utc="2026-11-22T07:00:00Z"
    )
    _validate_report("collection_audit", report)


def test_current_season_coverage_output_matches_versioned_schema(tmp_path):
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        **_provenance(), "season_id": "league:2026-27", "season_name": "2026-27",
        "competition_id": "league", "is_current": "true",
    }])
    store.write("competitions", [{
        **_provenance(), "competition_id": "league", "name": "League",
    }])
    store.write("teams", [
        {**_provenance(), "team_id": "home", "name": "Home"},
        {**_provenance(), "team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [{
        **_provenance(), "fixture_id": "fixture", "competition_id": "league",
        "season_id": "league:2026-27", "home_team_id": "home", "away_team_id": "away",
    }])
    store.write("results", [{
        **_provenance(), "fixture_id": "fixture", "home_score": "2", "away_score": "1",
    }])

    report = build_current_season_coverage(
        store, generated_at_utc="2026-11-22T07:00:00Z"
    )
    _validate_report("coverage", report)


def test_report_schema_rejects_missing_top_level_summary(tmp_path):
    store = CsvStore(tmp_path)
    report = build_current_season_coverage(
        store, generated_at_utc="2026-11-22T07:00:00Z"
    )
    report.pop("summary")
    schema = json.loads(SCHEMAS["coverage"].read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors(report))
