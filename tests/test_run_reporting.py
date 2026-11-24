import json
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
        "approved_use_scope": approved or "Only explicitly approved activities are permitted.",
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
                enabled=False,
                rights_status="ODBL_1_0_DATA_LICENSE_AND_API_FAIR_USE_TERMS_REVIEWED",
                approved="Internal model use under ODbL; API fair-use conditions apply.",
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
                "requests_attempted": None,
                "requests_succeeded": None,
                "requests_failed": None,
                "records_observed": None,
                "records_held": None,
                "records_verified": None,
                "records_stale": None,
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
    assert report["steps"][1]["requests_attempted"] is None
    assert report["evidence"][0]["sha256"]


def test_report_exposes_source_specific_rights_and_activity_permissions(tmp_path):
    report = _report(tmp_path)
    by_id = {source["source_id"]: source for source in report["sources"]}
    assert by_id["openfootball"]["rights_status"] == "CC0_1_0_LICENSE_VERIFIED"
    assert by_id["openfootball"]["activity_permissions"]["prediction"] is True
    assert by_id["openfootball"]["model_readiness"]["prediction"] is True
    assert by_id["openligadb"]["enabled"] is False
    assert by_id["openligadb"]["activity_permissions"]["collection_retention"] is True
    assert by_id["openligadb"]["approved_use_scope"].startswith("Internal model use")


def test_markdown_includes_activity_permissions_and_policy_limitations(tmp_path):
    report = _report(tmp_path)
    markdown = render_run_markdown(report)
    assert "## Source permissions" in markdown
    assert "OpenLigaDB" not in markdown  # stable source ID is used, not display-name guessing
    assert "openligadb" in markdown
    assert "ODBL_1_0_DATA_LICENSE" in markdown
    assert "Public accessibility alone is not permission" in markdown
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
    assert "## Source permissions" in markdown_path.read_text(encoding="utf-8")


def test_cli_run_report_writes_manifest_and_markdown(tmp_path):
    controls = tmp_path / "controls.json"
    controls.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {"openfootball": source_config()},
    }), encoding="utf-8")
    steps = tmp_path / "steps.json"
    steps.write_text(json.dumps([
        {"step_id": "openfootball", "status": "success", "source_id": "openfootball",
         "operation": "collection", "records_observed": 10}
    ]), encoding="utf-8")
    output = tmp_path / "reports"
    result = subprocess.run(
        [
            sys.executable, "-m", "openfooty.cli", "run-report",
            "--metadata-json", json.dumps({"run_id": "local", "job_status": "success"}),
            "--source-controls", str(controls),
            "--steps-json", str(steps),
            "--output-dir", str(output),
        ],
        check=False, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    manifest = json.loads((output / "run_local.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "SUCCEEDED"
    assert manifest["sources"][0]["activity_permissions"]["prediction"] is True
    assert (output / "run_local.md").is_file()
