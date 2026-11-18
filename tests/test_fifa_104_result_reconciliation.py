import csv
import json
from pathlib import Path


def test_fifa_104_result_reconciliation_has_complete_fixture_coverage():
    root = Path(__file__).resolve().parents[1]
    csv_path = root / "diagnostics" / "FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION.csv"
    summary_path = (
        root / "diagnostics" / "FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION_SUMMARY.json"
    )
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8", newline="")))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))

    assert len(rows) == 104
    assert len({row["provider_match_id"] for row in rows}) == 104
    assert len({row["fifa_match_number"] for row in rows}) == 104
    assert summary["summary"]["fixture_pairings_matched"] == 104
    assert summary["summary"]["missing_or_unmatched_fixtures"] == 0
    assert summary["summary"]["total_numeric_agreements"] == 101
    assert summary["summary"]["provider_unknown_numeric_discrepancies"] == 3


def test_fifa_penalty_discrepancies_are_explicit_and_unknown_is_not_regulation_time():
    root = Path(__file__).resolve().parents[1]
    csv_path = root / "diagnostics" / "FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION.csv"
    summary_path = (
        root / "diagnostics" / "FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION_SUMMARY.json"
    )
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8", newline="")))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))

    discrepancies = [row for row in rows if row["comparison_status"] == "penalty_tally_discrepancy"]
    assert {
        int(row["provider_match_id"]) for row in discrepancies
    } == {82101, 82102, 82112}
    assert summary["summary"]["penalty_tally_agreements"] == "1/4"
    assert summary["summary"]["after_extra_time_score_agreements"] == "9/9"
    assert "does not reinterpret Unknown as a regulation-time result" in (
        summary["interpretation"]["provider_unknown_field"]
    )
    assert "remain unverified" in summary["interpretation"]["regulation_time"]
