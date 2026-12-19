from __future__ import annotations

from openfooty.forward_corpus_compare import compare_reports


def report(*records):
    return {"records": list(records)}


def record(fixture_id, reasons=(), history=5):
    return {
        "fixture_id": fixture_id,
        "block_reasons": list(reasons),
        "history_prior_completed_matches": history,
        "record_sha256": "a",
    }


def test_cleared_and_unchanged_fixtures_are_classified():
    result = compare_reports(
        report(record("a", ["INSUFFICIENT_HISTORY"]), record("b", ["INSUFFICIENT_HISTORY"])),
        report(record("a"), record("b", ["INSUFFICIENT_HISTORY"])),
    )
    rows = {row["fixture_id"]: row for row in result["fixtures"]}
    assert rows["a"]["change"] == "CLEARED"
    assert rows["b"]["change"] == "UNCHANGED"
    assert result["summary"]["changes"] == {"CLEARED": 1, "UNCHANGED": 1}


def test_added_and_removed_fixtures_are_explicit():
    result = compare_reports(report(record("a")), report(record("b")))
    rows = {row["fixture_id"]: row for row in result["fixtures"]}
    assert rows["a"]["change"] == "REMOVED"
    assert rows["b"]["change"] == "ADDED"


def test_regression_is_explicit():
    result = compare_reports(report(record("a")), report(record("a", ["INSUFFICIENT_HISTORY"])))
    assert result["fixtures"][0]["change"] == "REGRESSED"
