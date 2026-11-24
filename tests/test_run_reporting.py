import json
from pathlib import Path

from jsonschema import Draft202012Validator

from openfooty.run_reporting import build_run_report, render_run_markdown, write_run_report


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "collection_run_report.v1.schema.json"


def _report(tmp_path, job_status="success", outcomes=None):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "current_season_coverage.json").write_text('{"summary": {}}')
    return build_run_report(
        metadata={
            "run_id": "12345",
            "run_attempt": 1,
            "workflow": "Collect Football Data",
            "event": "schedule",
            "commit_sha": "abc123",
            "ref": "refs/heads/main",
            "started_at_utc": "2026-11-23T20:30:00Z",
            "finished_at_utc": "2026-11-23T20:31:00Z",
            "job_status": job_status,
            "generated_at_utc": "2026-11-23T20:31:01Z",
        },
        source_controls={
            "global": {"enabled": True},
            "sources": {
                "openfootball": {
                    "enabled": True,
                                        "rights_status": "approved_public_source",
                },
                "openligadb": {
                    "enabled": False,
                                        "rights_status": "public_api",
                },
            },
        },
        step_outcomes=outcomes or [
            {"step_id": "openfootball", "status": "success", "source_id": "openfootball",
             "operation": "collection", "requests_attempted": 2, "requests_succeeded": 2,
             "records_observed": 380, "source_files_attempted": 8,
             "source_files_succeeded": 8, "source_files_failed": 0,
             "fixture_records_observed": 380, "result_records_observed": 100,
             "team_records_observed": 20, "raw_bytes_observed": 123456},
            {"step_id": "openligadb", "status": "skipped", "source_id": "openligadb",
             "operation": "collection"},
        ],
        evidence_paths=["data/current_season_coverage.json", "data/missing.json"],
        root=tmp_path,
    )


def test_run_report_matches_versioned_schema(tmp_path):
    report = _report(tmp_path)
    schema = json.loads(SCHEMA.read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(report)


def test_skipped_source_is_partial_not_successful_empty_collection(tmp_path):
    report = _report(tmp_path)
    assert report["status"] == "PARTIAL"
    assert report["summary"]["steps_skipped"] == 1
    assert report["sources"][1]["enabled"] is False
    assert report["sources"][0]["project_permission"] == "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION"
    assert "not a successful empty collection" in report["limitations"][0]


def test_cancelled_job_is_never_reported_as_success(tmp_path):
    report = _report(tmp_path, job_status="cancelled", outcomes=[
        {"step_id": "openfootball", "status": "success"},
        {"step_id": "openligadb", "status": "cancelled"},
    ])
    assert report["status"] == "CANCELLED"
    assert report["summary"]["steps_cancelled"] == 1


def test_failed_step_is_reported_as_failed(tmp_path):
    report = _report(tmp_path, job_status="failure", outcomes=[
        {"step_id": "openfootball", "status": "failure"},
    ])
    assert report["status"] == "FAILED"


def test_missing_evidence_is_explicit_and_hashes_are_sha256(tmp_path):
    report = _report(tmp_path)
    available, missing = report["evidence"]
    assert available["available"] is True
    assert len(available["sha256"]) == 64
    assert missing["available"] is False
    assert report["summary"]["evidence_files_missing"] == 1


def test_uninstrumented_counts_remain_null_not_zero(tmp_path):
    report = _report(tmp_path)
    assert report["steps"][0]["requests_attempted"] == 2
    assert report["steps"][1]["requests_attempted"] is None
    assert report["summary"]["provider_requests_attempted"] is None
    assert report["summary"]["records_observed"] is None
    assert report["steps"][0]["source_files_attempted"] == 8
    assert report["steps"][0]["fixture_records_observed"] == 380
    assert report["steps"][0]["raw_bytes_observed"] == 123456


def test_markdown_is_deterministic_and_includes_partial_status(tmp_path):
    report = _report(tmp_path)
    first = render_run_markdown(report)
    second = render_run_markdown(report)
    assert first == second
    assert "**Status:** PARTIAL" in first
    assert "SKIPPED" in first


def test_write_run_report_creates_json_and_markdown(tmp_path):
    report = _report(tmp_path)
    json_path, markdown_path = write_run_report(report, tmp_path / "reports")
    assert json.loads(json_path.read_text()) == report
    assert markdown_path.read_text() == render_run_markdown(report)



def test_cli_run_report_writes_workflow_artifacts(tmp_path, monkeypatch, capsys):
    import sys

    from openfooty.cli import main

    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "data" / "processed").mkdir(parents=True)
    controls = {
        "global": {"enabled": True},
        "sources": {
            "openfootball": {
                "enabled": False,
                                "rights_status": "public_source",
            },
            "openligadb": {
                "enabled": True,
                                "rights_status": "public_api",
            },
        },
    }
    (tmp_path / "config" / "source_controls.json").write_text(json.dumps(controls))
    (tmp_path / "data" / "processed" / "openfootball_collection_progress.json").write_text(
        json.dumps({
            "source_files_attempted": 8,
            "source_files_succeeded": 8,
            "source_files_failed": 0,
            "records_observed": 3200,
            "fixture_records_observed": 2916,
            "result_records_observed": 1000,
            "team_records_observed": 300,
            "raw_bytes_observed": 1234567,
        })
    )
    (tmp_path / "data" / "processed" / "openligadb_collection_progress.json").write_text(
        json.dumps({
            "endpoint_calls_attempted": 7,
            "endpoint_calls_succeeded": 6,
            "endpoint_calls_failed": 1,
            "records_observed": 24,
        })
    )
    monkeypatch.setenv("GITHUB_RUN_ID", "98765")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    monkeypatch.setenv("GITHUB_WORKFLOW", "Collect Football Data")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("GITHUB_SHA", "deadbeef")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("OPENFOOTBALL_ENABLED", "false")
    monkeypatch.setenv("OPENFOOTBALL_OUTCOME", "skipped")
    monkeypatch.setenv("OPENLIGADB_ENABLED", "true")
    monkeypatch.setenv("OPENLIGADB_OUTCOME", "success")
    monkeypatch.setenv("COVERAGE_OUTCOME", "success")
    monkeypatch.setenv("JOB_STATUS", "success")
    monkeypatch.setattr(sys, "argv", ["openfooty", "run-report"])

    main()

    report_path = tmp_path / "data" / "processed" / "run_98765.json"
    markdown_path = tmp_path / "data" / "processed" / "run_98765.md"
    report = json.loads(report_path.read_text())
    assert report["status"] == "PARTIAL"
    assert report["parser_version"] != ""
    assert report["run"]["event"] == "schedule"
    assert report["steps"][1]["status"] == "SKIPPED"
    openligadb_step = next(step for step in report["steps"] if step["step_id"] == "openligadb_collection")
    assert openligadb_step["requests_attempted"] == 7
    assert openligadb_step["requests_succeeded"] == 6
    assert openligadb_step["requests_failed"] == 1
    assert openligadb_step["records_observed"] == 24
    openfootball_step = next(step for step in report["steps"] if step["step_id"] == "openfootball_collection")
    assert openfootball_step["source_files_attempted"] == 8
    assert openfootball_step["fixture_records_observed"] == 2916
    assert report["summary"]["fixture_records_observed"] == 2916
    assert markdown_path.is_file()
    assert "PARTIAL" in capsys.readouterr().out


def test_empty_step_list_cannot_be_reported_as_success(tmp_path):
    report = build_run_report(
        metadata={"job_status": "success", "run_id": "empty"},
        source_controls={"sources": {}},
        step_outcomes=[],
        root=tmp_path,
    )
    assert report["status"] == "INCOMPLETE"


def test_durable_publication_uses_utc_date_and_preserves_both_formats(tmp_path):
    from openfooty.run_report_publication import prepare_durable_run_report

    report = _report(tmp_path)
    json_path, markdown_path = write_run_report(report, tmp_path / "generated")
    published_json, published_markdown = prepare_durable_run_report(
        json_path, markdown_path, tmp_path / "publication", ref="refs/heads/main"
    )
    assert published_json.relative_to(tmp_path / "publication").as_posix() == (
        "diagnostics/runs/2026/11/23/run_12345.json"
    )
    assert json.loads(published_json.read_text()) == report
    assert published_markdown.read_text() == render_run_markdown(report)


def test_durable_publication_rejects_non_main_refs(tmp_path):
    import pytest

    from openfooty.run_report_publication import prepare_durable_run_report

    report = _report(tmp_path)
    json_path, markdown_path = write_run_report(report, tmp_path / "generated")
    with pytest.raises(ValueError, match="refs/heads/main"):
        prepare_durable_run_report(
            json_path, markdown_path, tmp_path / "publication", ref="refs/heads/feature"
        )


def test_durable_publication_never_overwrites_an_existing_run(tmp_path):
    import pytest

    from openfooty.run_report_publication import prepare_durable_run_report

    report = _report(tmp_path)
    json_path, markdown_path = write_run_report(report, tmp_path / "generated")
    publication = tmp_path / "publication"
    first_json, _ = prepare_durable_run_report(
        json_path, markdown_path, publication, ref="refs/heads/main"
    )
    first_json.write_text("preserve me")
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        prepare_durable_run_report(
            json_path, markdown_path, publication, ref="refs/heads/main"
        )
    assert first_json.read_text() == "preserve me"
