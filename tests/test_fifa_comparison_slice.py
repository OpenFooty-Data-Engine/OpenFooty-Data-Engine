import json
from pathlib import Path


def test_fifa_nine_match_comparison_slice_is_explicit_and_bounded():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "FIFA_WORLDCUP_2026_OFFICIAL_RESULT_COMPARISON_SLICE_9_2026-11-18.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]

    assert report["scope"]["matches_compared"] == 9
    assert report["scope"]["full_tournament_matches"] == 104
    assert report["scope"]["not_full_tournament_reconciliation"] is True
    assert len(rows) == 9
    assert len({row["provider_match_id"] for row in rows}) == 9
    assert all(row["after_extra_time_match"] for row in rows)
    assert report["semantics"]["after_extra_time_agreements"] == 9
    assert report["semantics"]["regulation_time_scores_independently_verified"] == 0

    penalty_rows = [row for row in rows if row["penalty_match"] is not None]
    assert len(penalty_rows) == 4
    assert sum(row["penalty_match"] for row in penalty_rows) == 1
    assert sum(not row["penalty_match"] for row in penalty_rows) == 3
    assert report["semantics"]["penalty_discrepancies"] == 3
