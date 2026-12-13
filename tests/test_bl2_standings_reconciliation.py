import json
from pathlib import Path


def test_bl2_matchday_11_provider_aggregates_match_official_table():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "OPENLIGADB_2BL_MATCHDAY_11_STANDINGS_RECONCILIATION_2026-11-18.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]

    assert report["summary"]["provider_finished_matches"] == 99
    assert report["summary"]["clubs_compared"] == 18
    assert report["summary"]["exact_aggregate_matches"] == 18
    assert report["summary"]["aggregate_discrepancies"] == 0
    assert len(rows) == 18
    assert len({row["team"] for row in rows}) == 18
    assert all(row["official"] == row["provider_derived"] for row in rows)
    assert all(row["status"] == "exact_aggregate_match" for row in rows)
