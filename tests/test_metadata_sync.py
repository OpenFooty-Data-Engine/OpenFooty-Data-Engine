import uuid

import pytest

from openfooty import metadata_sync


@pytest.fixture
def sample_report():
    return {
        "report_id": "12345",
        "generated_at_utc": "2026-11-23T12:00:00+00:00",
        "status": "PARTIAL",
        "run": {
            "run_id": "12345",
            "run_attempt": 2,
            "workflow": "Collect Football Data",
            "event": "schedule",
            "commit_sha": "deadbeef",
            "ref": "refs/heads/main",
            "started_at_utc": "2026-11-23T11:00:00+00:00",
            "finished_at_utc": "2026-11-23T12:00:00+00:00",
        },
        "sources": [
            {
                "source_id": "openfootball",
                "enabled": True,
                "rights_status": "approved_public_source",
            }
        ],
        "steps": [],
        "summary": {
            "steps_total": 2,
            "steps_succeeded": 1,
            "steps_skipped": 1,
            "records_observed": 380,
        },
    }


def _capture_sync(monkeypatch):
    calls = {}

    def record_run(**kwargs):
        calls["run"] = kwargs

    def record_report(**kwargs):
        calls["report"] = kwargs
        return "stored-report-id"

    monkeypatch.setattr(metadata_sync.metadata_db, "record_collection_run", record_run)
    monkeypatch.setattr(metadata_sync.metadata_db, "record_diagnostic_report", record_report)
    return calls


def test_sync_run_report_writes_only_operational_metadata(monkeypatch, sample_report):
    calls = _capture_sync(monkeypatch)
    result = metadata_sync.sync_run_report(
        sample_report, storage_uri="https://github.com/example/reports/run_12345.json"
    )

    expected_uuid = str(
        uuid.uuid5(uuid.NAMESPACE_URL, "openfooty:github-actions:12345:2")
    )
    assert result == {"run_id": expected_uuid, "report_id": "stored-report-id"}
    assert calls["run"]["run_id"] == expected_uuid
    assert calls["run"]["status"] == "partial"
    assert calls["run"]["metrics"]["records_observed"] == 380
    assert calls["run"]["metrics"]["github_run_id"] == "12345"
    assert calls["report"]["run_id"] == expected_uuid
    assert calls["report"]["report_type"] == "collection_run"
    assert calls["report"]["storage_uri"].endswith("run_12345.json")
    assert calls["report"]["payload"] == sample_report


def test_sync_run_report_uses_finish_boundary_when_start_is_missing(monkeypatch, sample_report):
    calls = _capture_sync(monkeypatch)
    sample_report["run"]["started_at_utc"] = None
    sample_report["run"]["finished_at_utc"] = "2026-11-23T11:59:59.999990+00:00"
    sample_report["generated_at_utc"] = "2026-11-23T12:00:00+00:00"

    metadata_sync.sync_run_report(sample_report)

    assert calls["run"]["started_at"] == "2026-11-23T11:59:59.999990+00:00"
    assert calls["run"]["finished_at"] == "2026-11-23T11:59:59.999990+00:00"
    assert calls["run"]["metrics"]["reported_started_at_utc"] is None
    assert calls["run"]["metrics"]["timestamp_quality"] == (
        "start_missing_started_at_uses_finish_boundary"
    )


def test_sync_run_report_does_not_persist_reversed_timestamp_interval(monkeypatch, sample_report):
    calls = _capture_sync(monkeypatch)
    sample_report["run"]["started_at_utc"] = "2026-11-23T12:00:00+00:00"
    sample_report["run"]["finished_at_utc"] = "2026-11-23T11:59:59+00:00"

    metadata_sync.sync_run_report(sample_report)

    assert calls["run"]["started_at"] == "2026-11-23T12:00:00+00:00"
    assert calls["run"]["finished_at"] is None
    assert calls["run"]["metrics"]["reported_finished_at_utc"] == (
        "2026-11-23T11:59:59+00:00"
    )
    assert calls["run"]["metrics"]["timestamp_quality"] == (
        "reported_finish_precedes_start_finish_not_persisted"
    )


def test_sync_run_report_is_idempotent_for_same_workflow_attempt(monkeypatch, sample_report):
    run_ids = []
    monkeypatch.setattr(
        metadata_sync.metadata_db,
        "record_collection_run",
        lambda **kwargs: run_ids.append(kwargs["run_id"]),
    )
    monkeypatch.setattr(
        metadata_sync.metadata_db, "record_diagnostic_report", lambda **kwargs: "report"
    )

    metadata_sync.sync_run_report(sample_report)
    metadata_sync.sync_run_report(sample_report)

    assert len(set(run_ids)) == 1


def test_sync_run_report_rejects_missing_run_metadata(sample_report):
    del sample_report["run"]["run_id"]
    with pytest.raises(ValueError, match="run.run_id"):
        metadata_sync.sync_run_report(sample_report)


def test_sync_run_report_maps_failed_and_cancelled_statuses(monkeypatch, sample_report):
    statuses = []
    monkeypatch.setattr(
        metadata_sync.metadata_db,
        "record_collection_run",
        lambda **kwargs: statuses.append(kwargs["status"]),
    )
    monkeypatch.setattr(
        metadata_sync.metadata_db, "record_diagnostic_report", lambda **kwargs: "report"
    )

    for report_status, expected in [("FAILED", "failed"), ("CANCELLED", "failed")]:
        sample_report["status"] = report_status
        metadata_sync.sync_run_report(sample_report)

    assert statuses == ["failed", "failed"]
