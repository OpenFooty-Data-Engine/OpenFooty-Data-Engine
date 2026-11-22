import json
from pathlib import Path


def test_bl2_matchday_7_to_10_result_audit_is_complete_and_consistent():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "OPENLIGADB_2BL_MATCHDAY_7_10_RESULT_AUDIT_2026-11-18.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]

    assert report["summary"]["matches_compared"] == 36
    assert report["summary"]["provider_pair_matches"] == 36
    assert report["summary"]["score_agreements"] == 36
    assert report["summary"]["score_discrepancies"] == 0
    assert len(rows) == 36
    assert len({row["provider_match_id"] for row in rows}) == 36
    assert all(row["official_after90"] == row["provider_after90"] for row in rows)
    assert all(row["status"] == "exact_score_agreement" for row in rows)
    assert report["summary"]["by_matchday"] == {
        "7": "9/9",
        "8": "9/9",
        "9": "9/9",
        "10": "9/9",
    }
