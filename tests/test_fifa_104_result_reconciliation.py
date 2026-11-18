import csv
import json
from pathlib import Path


def _load_rows(root):
    path = root / "diagnostics" / "FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_fifa_104_result_reconciliation_matches_cumulative_final_outcomes():
    root = Path(__file__).resolve().parents[1]
    rows = _load_rows(root)
    summary = json.loads(
        (root / "diagnostics" / "FIFA_WORLD_CUP_2026_104_RESULT_RECONCILIATION_SUMMARY.json")
        .read_text(encoding="utf-8")
    )

    assert len(rows) == 104
    assert len({row["provider_match_id"] for row in rows}) == 104
    assert len({row["fifa_match_number"] for row in rows}) == 104
    assert all(
        row["provider_unknown_score"] == row["fifa_cumulative_final_score"]
        for row in rows
    )
    assert summary["summary"]["fixture_pairings_matched"] == 104
    assert summary["summary"]["missing_or_unmatched_fixtures"] == 0
    assert summary["summary"]["total_numeric_agreements"] == 104
    assert summary["summary"]["provider_unknown_numeric_discrepancies"] == 0
    assert summary["summary"]["penalty_tally_normalized_agreements"] == "4/4"


def test_fifa_penalty_scores_are_normalized_from_cumulative_provider_results():
    root = Path(__file__).resolve().parents[1]
    rows = _load_rows(root)
    pso_rows = [row for row in rows if row["fifa_result_type"] == "PSO"]

    assert len(pso_rows) == 4
    for row in pso_rows:
        after_extra = tuple(map(int, row["fifa_score_after_extra_time"].split("-")))
        penalties = tuple(map(int, row["fifa_penalty_tally"].split("-")))
        cumulative = tuple(map(int, row["fifa_cumulative_final_score"].split("-")))
        provider = tuple(map(int, row["provider_unknown_score"].split("-")))
        assert (after_extra[0] + penalties[0], after_extra[1] + penalties[1]) == cumulative
        assert provider == cumulative
        assert row["normalized_comparison_status"] == "cumulative_after_penalties_match"


def test_fifa_source_native_penalty_details_confirm_all_four_tallies():
    root = Path(__file__).resolve().parents[1]
    evidence = json.loads(
        (root / "diagnostics" / "OPENLIGADB_FIFA_PENALTY_NORMALIZATION_2026-11-18.json")
        .read_text(encoding="utf-8")
    )

    assert evidence["summary"]["details_retrieved"] == 4
    assert evidence["summary"]["detail_retrieval_errors"] == 0
    assert evidence["summary"]["normalized_penalty_tallies_agree"] == "4/4"
    assert all(match["penalty_tally_agrees"] for match in evidence["matches"])
    for match in evidence["matches"]:
        result_rows = match["result_rows"]
        after_extra = next(row for row in result_rows if row["resultTypeKind"] == "AfterExtraTime")
        after_penalties = next(row for row in result_rows if row["resultTypeKind"] == "AfterPenalties")
        unknown = next(row for row in result_rows if row["resultTypeKind"] == "Unknown")
        assert after_penalties["score"] == unknown["score"]
        assert after_extra["score"] == match["after_extra_time"]
