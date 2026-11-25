import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "diagnostics" / "open_matchday_openfootball_139_result_reconciliation_2026-11-26.json"


def test_completed_result_reconciliation_has_exact_five_competition_denominators():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"]["competition_count"] == 5
    assert report["summary"]["matched_completed_results"] == 139
    assert report["summary"]["ordered_pairing_date_matches"] == 139
    assert report["summary"]["score_agreements"] == 139
    assert report["summary"]["score_mismatches"] == 0
    assert report["summary"]["unmatched_openfootball_completed_rows"] == 102
    assert sum(row["matched"] for row in report["competitions"]) == 139
    assert sum(row["score_agreements"] for row in report["competitions"]) == 139
    assert sum(row["score_mismatches"] for row in report["competitions"]) == 0


def test_completed_result_audit_preserves_row_source_tags_and_freshness_limits():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert sum(
        sum(row["matched_by_source"].values())
        for row in report["competitions"]
    ) == 139
    assert report["comparison_commit_date_utc"] == "2026-09-22T09:33:49Z"
    assert "stale" in report["decision"].lower() or "historical" in report["freshness"].lower()
    assert "per-record upstream lineage" in report["limitations"][1].lower()
