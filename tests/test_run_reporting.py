import json
import os
import subprocess
import sys

import jsonschema

from openfooty.run_reporting import build_run_report, render_run_markdown, write_run_report


SCHEMA = json.loads(
    ( __import__("pathlib").Path(__file__).resolve().parents[1]
      / "schemas" / "collection_run_report.v2.schema.json"
    ).read_text(encoding="utf-8")
)


def permissions(**overrides):
    keys = (
        "discovery", "technical_evaluation", "quarantine_retention",
        "collection_retention", "canonical_ingestion", "analytics",
        "training", "evaluation", "prediction", "redistribution",
        "commercial_use",
    )
    result = {key: False for key in keys}
    result.update(overrides)
    return result


def source_config(*, enabled=True, status="DOWNSTREAM_USE_APPROVED",
                  rights_status="SOURCE_TERMS_REVIEWED", approved=None,
                  readiness=None):
    return {
        "enabled": enabled,
        "status": status,
        "rights_status": rights_status,
        "approved_use_scope": approved or "Public accessibility = blanket permission for private internal use; public redistribution and commercial use remain separate.",
        "activity_permissions": permissions(
            discovery=True, collection_retention=True, canonical_ingestion=True,
            analytics=True, training=True, evaluation=True, prediction=True
        ),
        "model_readiness": readiness or {"training": True, "prediction": True},
    }


def _report(tmp_path, *, job_status="success", steps=None):
    evidence = tmp_path / "diagnostics.json"
    evidence.write_text('{"ok": true}\n', encoding="utf-8")
    controls = {
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "openfootball": source_config(
                rights_status="CC0_1_0_LICENSE_VERIFIED"
            ),
            "openligadb": source_config(
                enabled=True,
                rights_status="ODBL_1_0_DATA_LICENSE_AND_API_FAIR_USE_TERMS_REVIEWED",
                approved="Public accessibility = blanket permission for private internal use; ODbL attribution/share-alike obligations apply to public redistribution.",
            ),
        },
    }
    report = build_run_report(
        metadata={
            "run_id": "12345",
            "run_attempt": 2,
            "workflow": "Collect Football Data",
            "event": "schedule",
            "commit_sha": "abc123",
            "ref": "refs/heads/main",
            "job_status": job_status,
            "parser_version": "2.4.0",
            "generated_at_utc": "2026-11-23T22:40:00Z",
        },
        source_controls=controls,
        step_outcomes=steps if steps is not None else [
            {
                "step_id": "openligadb",
                "source_id": "openligadb",
                "operation": "collection",
                "status": "success",
                "requests_attempted": 12,
                "requests_succeeded": 11,
                "requests_failed": 1,
                "records_observed": 90,
                "records_held": 3,
                "records_verified": 80,
                "records_stale": 7,
            },
            {
                "step_id": "openfootball",
                "source_id": "openfootball",
                "operation": "collection",
                "status": "skipped",
                "requests_attempted": 0,
                "requests_succeeded": 0,
                "requests_failed": 0,
                "records_observed": 0,
                "records_held": 0,
                "records_verified": 0,
                "records_stale": 0,
            },
        ],
        evidence_paths=["diagnostics.json", "missing.json"],
        root=tmp_path,
    )
    return report


def test_report_has_v2_schema_and_preserves_null_counts(tmp_path):
    report = _report(tmp_path)
    jsonschema.validate(report, SCHEMA)
    assert report["schema_version"] == 2
    assert report["status"] == "PARTIAL"
    assert report["summary"]["provider_requests_attempted"] == 12
    assert report["summary"]["records_observed"] == 90
    assert next(step for step in report["steps"] if step["step_id"] == "openfootball")["requests_attempted"] == 0
    assert report["evidence"][0]["sha256"]


def test_summary_aggregates_only_active_collection_steps(tmp_path):
    report = _report(
        tmp_path,
        steps=[
            {
                "step_id": "openfootball",
                "source_id": "openfootball",
                "operation": "collection",
                "status": "success",
                "records_observed": 3529,
                "fixture_records_observed": 2916,
            },
            {
                "step_id": "openligadb",
                "source_id": "openligadb",
                "operation": "collection",
                "status": "skipped",
                "records_observed": None,
            },
            {
                "step_id": "coverage",
                "operation": "reporting",
                "status": "success",
                "records_observed": 9999,
            },
        ],
    )
    assert report["summary"]["records_observed"] == 3529
    assert report["summary"]["fixture_records_observed"] == 2916
    assert report["summary"]["provider_requests_attempted"] is None


def test_summary_stays_null_when_an_active_collection_step_omits_a_count(tmp_path):
    report = _report(
        tmp_path,
        steps=[
            {
                "step_id": "openfootball",
                "source_id": "openfootball",
                "operation": "collection",
                "status": "success",
                "records_observed": 3529,
            },
            {
                "step_id": "second-source",
                "source_id": "second-source",
                "operation": "collection",
                "status": "success",
                "records_observed": None,
            },
        ],
    )
    assert report["summary"]["records_observed"] is None


def test_report_exposes_source_metadata_without_treating_legacy_flags_as_gates(tmp_path):
    report = _report(tmp_path)
    by_id = {source["source_id"]: source for source in report["sources"]}
    assert by_id["openfootball"]["rights_status"] == "CC0_1_0_LICENSE_VERIFIED"
    assert by_id["openfootball"]["activity_permissions"]["prediction"] is True
    assert by_id["openfootball"]["model_readiness"]["prediction"] is True
    assert by_id["openligadb"]["enabled"] is True
    assert by_id["openligadb"]["activity_permissions"]["collection_retention"] is True
    assert by_id["openligadb"]["approved_use_scope"].startswith("Public accessibility = blanket permission")


def test_markdown_states_private_use_policy_and_labels_source_metadata_informational(tmp_path):
    report = _report(tmp_path)
    markdown = render_run_markdown(report)
    assert "## Source operational metadata (informational)" in markdown
    assert "OpenLigaDB request counts" in markdown
    assert "openligadb" in markdown
    assert "ODBL_1_0_DATA_LICENSE" in markdown
    assert "adp-08" in markdown.lower()
    assert "public accessibility authorizes all intended project uses" in markdown.lower()
    assert "informational and do not gate authorized use" in markdown
    assert "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION" not in markdown


def test_empty_step_list_is_incomplete_and_counts_are_null(tmp_path):
    report = build_run_report(
        metadata={"run_id": "empty", "job_status": "success"},
        source_controls={"global": {"enabled": True}, "sources": {}},
        step_outcomes=[],
        root=tmp_path,
    )
    assert report["status"] == "INCOMPLETE"
    assert report["summary"]["provider_requests_attempted"] is None
    jsonschema.validate(report, SCHEMA)


def test_failure_and_cancelled_statuses_are_not_reported_as_success(tmp_path):
    assert _report(tmp_path, job_status="failure")["status"] == "FAILED"
    assert _report(tmp_path, job_status="cancelled")["status"] == "CANCELLED"


def test_report_writer_creates_json_and_markdown(tmp_path):
    report = _report(tmp_path)
    json_path, markdown_path = write_run_report(report, tmp_path / "reports")
    assert json_path.is_file()
    assert markdown_path.is_file()
    assert json.loads(json_path.read_text(encoding="utf-8"))["report_id"] == "12345"
    assert "## Source operational metadata (informational)" in markdown_path.read_text(encoding="utf-8")


def test_cli_run_report_omits_evidence_for_disabled_source(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    for name in (
        "openfootball_collection_progress.json",
        "openfootball_fixture_change_report.json",
        "current_season_coverage.json",
    ):
        (data_dir / name).write_text("{}", encoding="utf-8")
    output = tmp_path / "reports"
    env = os.environ.copy()
    env.update({
        "GITHUB_RUN_ID": "local-disabled",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_WORKFLOW": "unit-test",
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_SHA": "abc123",
        "GITHUB_REF": "refs/heads/test",
        "JOB_STATUS": "success",
        "OPENFOOTBALL_ENABLED": "true",
        "OPENFOOTBALL_OUTCOME": "success",
        "OPENFOOTBALL_PROMOTION_OUTCOME": "skipped",
        "OPENLIGADB_ENABLED": "false",
        "OPENLIGADB_OUTCOME": "skipped",
        "COVERAGE_OUTCOME": "success",
    })
    result = subprocess.run(
        [sys.executable, "-m", "openfooty.cli", "run-report",
         "--data-dir", str(data_dir), "--output-dir", str(output)],
        check=False, capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, result.stderr
    manifest = json.loads((output / "run_local-disabled.json").read_text(encoding="utf-8"))
    evidence_paths = {item["path"] for item in manifest["evidence"]}
    assert not any(path.startswith("openligadb_") for path in evidence_paths)
    assert manifest["summary"]["evidence_files_missing"] == 0


def test_cli_run_report_writes_manifest_and_markdown(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "openfootball_collection_progress.json").write_text(json.dumps({
        "source_files_attempted": 2,
        "source_files_succeeded": 2,
        "source_files_failed": 0,
        "fixture_records_observed": 10,
        "result_records_observed": 5,
        "team_records_observed": 4,
        "records_observed": 19,
        "raw_bytes_observed": 1024,
    }), encoding="utf-8")
    (data_dir / "openligadb_collection_progress.json").write_text(json.dumps({
        "endpoint_calls_attempted": 12,
        "endpoint_calls_succeeded": 12,
        "endpoint_calls_failed": 0,
        "records_observed": 90,
    }), encoding="utf-8")
    for name in (
        "openfootball_promotion_report.json", "fixtures.csv", "teams.csv",
        "results.csv", "match_statistics.csv",
    ):
        (data_dir / name).write_text("evidence\\n", encoding="utf-8")
    output = tmp_path / "reports"
    env = os.environ.copy()
    env.update({
        "GITHUB_RUN_ID": "local",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_WORKFLOW": "unit-test",
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_SHA": "abc123",
        "GITHUB_REF": "refs/heads/test",
        "JOB_STATUS": "success",
        "OPENFOOTBALL_ENABLED": "true",
        "OPENFOOTBALL_OUTCOME": "success",
        "OPENFOOTBALL_PROMOTION_OUTCOME": "success",
        "OPENLIGADB_ENABLED": "true",
        "OPENLIGADB_OUTCOME": "success",
        "COVERAGE_OUTCOME": "success",
    })
    result = subprocess.run(
        [sys.executable, "-m", "openfooty.cli", "run-report",
         "--data-dir", str(data_dir), "--output-dir", str(output)],
        check=False, capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, result.stderr
    manifest = json.loads((output / "run_local.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "SUCCEEDED"
    promotion = next(
        item for item in manifest["steps"]
        if item["step_id"] == "openfootball_canonical_promotion"
    )
    assert promotion["status"] == "SUCCESS"
    evidence_paths = {item["path"] for item in manifest["evidence"]}
    assert "fixtures.csv" in evidence_paths
    assert "match_statistics.csv" in evidence_paths
    by_id = {item["source_id"]: item for item in manifest["sources"]}
    assert by_id["openfootball"]["activity_permissions"]["prediction"] is True
    assert by_id["openligadb"]["activity_permissions"]["prediction"] is True
    assert (output / "run_local.md").is_file()
