import json
from pathlib import Path

from openfooty.kickoff_reconciliation import (
    reconcile_kickoff_files,
    reconcile_kickoff_reports,
)


def _backfill(*, missing=3, filled=1, skipped=2, skipped_rows=None, filled_ids=None):
    return {
        "summary": {"missing_local": missing, "filled": filled, "skipped": skipped},
        "filled": [{"fixture_id": fixture_id} for fixture_id in (filled_ids or ["f1"])],
        "skipped": skipped_rows
        if skipped_rows is not None
        else [
            {"fixture_id": "f2", "reason": "skipped_no_utc"},
            {"fixture_id": "f3", "reason": "skipped_date_correction_insufficient_sources"},
        ],
    }


def _readiness(rows):
    return {"fixtures": rows}


def test_reconciliation_explains_skipped_fixture_with_other_primary_blocker():
    report = reconcile_kickoff_reports(
        _backfill(),
        _readiness(
            [
                {"fixture_id": "f2", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
                {"fixture_id": "f3", "primary_blocker": "KICKOFF_DATE_IN_PAST"},
            ]
        ),
        generated_at_utc="2026-12-17T00:00:00Z",
    )

    assert report["status"] == "RECONCILED"
    assert report["counts"]["missing_local"] == 3
    assert report["counts"]["accounted"] == 3
    assert report["counts"]["unaccounted"] == 0
    assert report["counts"]["readiness_missing_clock_primary"] == 1
    assert report["counts"]["skipped_with_missing_clock_primary"] == 1
    assert report["counts"]["skipped_with_other_primary"] == 1
    assert report["by_other_primary_blocker"] == {"KICKOFF_DATE_IN_PAST": 1}
    assert report["fixture_ids"]["skipped_with_other_primary"] == ["f3"]


def test_reconciliation_flags_unassessed_skipped_fixture():
    report = reconcile_kickoff_reports(
        _backfill(),
        _readiness([{"fixture_id": "f2", "primary_blocker": "MISSING_KICKOFF_CLOCK"}]),
    )

    assert report["status"] == "UNEXPLAINED"
    assert report["counts"]["skipped_not_assessed"] == 1
    assert report["fixture_ids"]["skipped_not_assessed"] == ["f3"]


def test_reconciliation_flags_arithmetic_mismatch():
    report = reconcile_kickoff_reports(
        _backfill(
            missing=3,
            filled=1,
            skipped=1,
            skipped_rows=[{"fixture_id": "f2", "reason": "skipped_no_utc"}],
        ),
        _readiness(
            [
                {"fixture_id": "f2", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
                {"fixture_id": "f3", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
            ]
        ),
    )

    assert report["status"] == "UNEXPLAINED"
    assert report["counts"]["unaccounted"] == 1
    assert report["counts"]["missing_clock_not_skipped"] == 1
    assert report["fixture_ids"]["missing_clock_not_skipped"] == ["f3"]


def test_reconciliation_handles_missing_inputs(tmp_path):
    report = reconcile_kickoff_files(tmp_path / "backfill.json", tmp_path / "readiness.json")

    assert report["status"] == "INPUT_MISSING"
    assert len(report["missing_inputs"]) == 2


def test_reconciliation_writes_report(tmp_path):
    from openfooty.kickoff_reconciliation import write_kickoff_reconciliation

    report = reconcile_kickoff_reports(_backfill(), _readiness([]))
    path = write_kickoff_reconciliation(report, tmp_path)

    assert path.name == "kickoff_reconciliation.json"
    assert json.loads(path.read_text())["schema_version"] == "kickoff-readiness-reconciliation-v1"


def test_collection_workflow_reconciles_after_readiness_report():
    workflow = Path(".github/workflows/collect-football-data.yml").read_text(encoding="utf-8")

    assert workflow.index("prediction_readiness_diagnostics.json") < workflow.index(
        "reconcile-kickoff-readiness"
    )
