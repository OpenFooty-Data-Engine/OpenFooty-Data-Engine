import json
from pathlib import Path

from jsonschema import Draft202012Validator

from openfooty.audit import audit_collection
from openfooty.coverage import build_current_season_coverage
from openfooty.csv_store import CsvStore


ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "collection_audit": ROOT / "schemas" / "collection_audit.v12.schema.json",
    "coverage": ROOT / "schemas" / "current_season_coverage.v1.schema.json",
    "source_qualification": ROOT / "schemas" / "source_qualification_report.v1.schema.json",
    "openfootapi_public_demo": ROOT / "schemas" / "openfootapi_public_demo_probe.v1.schema.json",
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



def test_source_qualification_report_matches_versioned_schema():
    report = {
        "schema_version": 1,
        "report_id": "example_source_qualification",
        "generated_at_utc": "2026-11-22T07:00:00Z",
        "source_id": "example-source",
        "operation": "qualification",
        "canonical_ingestion": False,
        "model_use_authorized": False,
        "requests_attempted": 1,
        "provider_requests_attempted": 1,
        "successful_responses": 1,
        "decision": "QUALIFICATION_SAMPLES_CAPTURED",
        "results": [{
            "name": "sample_endpoint",
            "url": "https://example.invalid/fixtures",
            "http_status": 200,
            "retrieved_at_utc": "2026-11-22T07:00:00Z",
            "body_bytes": 12,
            "sha256": "a" * 64,
            "raw_file": "sample_endpoint.raw",
            "validation": {"valid": True},
            "response_headers": {},
            "transport_error": None,
        }],
        "limitations": ["A successful response does not establish source rights."],
    }
    _validate_report("source_qualification", report)


def test_local_file_qualification_report_matches_versioned_schema():
    report = {
        "schema_version": 1,
        "report_id": "football_data_local_csv_qualification",
        "generated_at_utc": "2026-11-22T07:00:00Z",
        "source_id": "football-data-co-uk",
        "operation": "local_file_qualification",
        "provider_requests_attempted": 0,
        "input_file_name": "fixtures.csv",
        "row_count": 1,
        "columns": ["HomeTeam", "AwayTeam"],
        "decision": "LOCAL_FILE_STRUCTURALLY_READ",
        "canonical_ingestion": False,
        "model_use_authorized": False,
        "limitations": ["The local file was not independently verified."],
    }
    _validate_report("source_qualification", report)


def test_source_qualification_schema_rejects_model_use_authorization():
    report = {
        "schema_version": 1,
        "report_id": "unsafe_report",
        "generated_at_utc": "2026-11-22T07:00:00Z",
        "source_id": "example-source",
        "operation": "local_file_qualification",
        "provider_requests_attempted": 0,
        "input_file_name": "fixtures.csv",
        "row_count": 1,
        "columns": ["HomeTeam"],
        "decision": "LOCAL_FILE_STRUCTURALLY_READ",
        "canonical_ingestion": False,
        "model_use_authorized": True,
        "limitations": [],
    }
    schema = json.loads(SCHEMAS["source_qualification"].read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors(report))



def test_openfootapi_public_demo_probe_evidence_matches_versioned_schema():
    report_path = ROOT / "diagnostics" / "openfootapi_public_demo_probe_2026-11-18.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    _validate_report("openfootapi_public_demo", report)


def test_openfootapi_probe_schema_rejects_model_use_authorization():
    report_path = ROOT / "diagnostics" / "openfootapi_public_demo_probe_2026-11-18.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["model_use_authorized"] = True
    schema = json.loads(SCHEMAS["openfootapi_public_demo"].read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors(report))
