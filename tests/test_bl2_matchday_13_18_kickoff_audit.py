import json
from pathlib import Path


def test_bl2_matchday_13_to_18_exact_kickoffs_match_dfb_dfl_schedule():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "OPENLIGADB_2BL_MATCHDAY_13_18_KICKOFF_AUDIT_2026-11-18.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]

    assert report["summary"]["matches_compared"] == 54
    assert report["summary"]["exact_kickoff_matches"] == 54
    assert report["summary"]["discrepancies"] == 0
    assert report["summary"]["missing"] == 0
    assert len(rows) == 54
    assert len({row["provider_match_id"] for row in rows}) == 54
    assert all(row["status"] == "exact_kickoff_match" for row in rows)
    assert all(row["official_utc"] == row["provider_utc"] for row in rows)
    assert report["summary"]["by_matchday"] == {
        str(day): "9/9" for day in range(13, 19)
    }
