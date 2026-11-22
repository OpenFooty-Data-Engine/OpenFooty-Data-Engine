import json
from pathlib import Path


def test_bl2_matchday_19_to_34_pairings_are_complete_and_ordered():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "OPENLIGADB_2BL_MATCHDAY_19_34_PAIRING_AUDIT_2026-11-18.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]

    assert report["summary"]["official_pairings"] == 144
    assert report["summary"]["exact_ordered_pairing_matches"] == 144
    assert report["summary"]["missing"] == 0
    assert report["summary"]["duplicates"] == 0
    assert len(rows) == 144
    assert len({row["provider_match_id"] for row in rows}) == 144
    assert all(row["pairing_status"] == "exact_ordered_pairing_match" for row in rows)
    assert all(row["dfl_home"] and row["dfl_away"] for row in rows)
    assert report["summary"]["by_matchday"] == {
        str(day): {"expected": 9, "matched": 9} for day in range(19, 35)
    }
