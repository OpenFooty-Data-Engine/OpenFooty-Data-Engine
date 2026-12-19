from __future__ import annotations

from collections import Counter

from openfooty.canonical_source_gate import evaluate_gate, find_ingestion_reports


def controls(status="DOWNSTREAM_USE_APPROVED", enabled=True):
    return {"status": status, "enabled": enabled}


def test_successful_ingestion_with_rows_passes():
    report = evaluate_gate(
        controls={"pitchapi": controls()},
        counts={"match_statistics": Counter({"pitchapi": 5})},
        reports={"pitchapi": {"rows_written": 5}},
    )
    assert report["status"] == "PASS"


def test_successful_ingestion_with_zero_rows_fails():
    report = evaluate_gate(
        controls={"pitchapi": controls()},
        counts={"match_statistics": Counter()},
        reports={"pitchapi": {"rows_written": 0}},
    )
    assert report["status"] == "FAIL"
    assert report["failures"][0]["reason"] == "SUCCESSFUL_INGESTION_WITH_ZERO_CANONICAL_ROWS"


def test_required_approved_source_without_rows_fails():
    report = evaluate_gate(
        controls={"espn": controls()},
        counts={"match_statistics": Counter()},
        reports={},
        required_sources=("espn",),
    )
    assert report["status"] == "FAIL"
    assert report["failures"][0]["reason"] == "REQUIRED_APPROVED_SOURCE_WITH_ZERO_CANONICAL_ROWS"


def test_unapproved_source_is_not_required():
    report = evaluate_gate(
        controls={"statsbomb": controls(status="TECHNICAL_TEST_ONLY")},
        counts={"match_statistics": Counter()},
        reports={},
        required_sources=("statsbomb",),
    )
    assert report["status"] == "PASS"
    assert report["checked_sources"] == []


def test_find_ingestion_reports_reads_fixture_ingestion_reports(tmp_path):
    (tmp_path / "football-data-org_fixture_ingestion_20261219T000000Z.json").write_text(
        '{"source_id": "football-data-org", "rows_written": 12, "dry_run": false}',
        encoding="utf-8",
    )
    (tmp_path / "unrelated_ingestion_report.json").write_text(
        '{"source_id": "highlightly", "rows_written": 0}', encoding="utf-8"
    )
    reports = find_ingestion_reports(tmp_path)
    assert reports["football-data-org"]["rows_written"] == 12
    assert "highlightly" not in reports
