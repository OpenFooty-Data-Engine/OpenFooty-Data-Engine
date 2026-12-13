import json
from pathlib import Path


def test_laliga_team_356_crosswalk_matches_barcelona_schedule_and_flags_opponents():
    path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "OPENLIGADB_LALIGA_TEAM356_BARCELONA_CROSSWALK_2026-11-18.json"
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]

    assert len(rows) == 38
    assert len({row["provider_match_id"] for row in rows}) == 38
    assert report["scope"]["dates_aligned"] == 38
    assert report["scope"]["opponent_identity_matches"] == 32
    assert report["scope"]["opponent_identity_mismatches"] == 6
    assert report["scope"]["completed_results_compared"] == 11
    assert report["scope"]["completed_result_agreements"] == 11
    assert all(row["team_position_match"] for row in rows)
    assert all(row["provider_team_is_home"] == row["official_barcelona_is_home"] for row in rows)
    assert sum(row["opponent_identity_match"] for row in rows) == 32
    assert sum(row["status"] == "score_agreement" for row in rows) == 11
    assert sum(row["status"] == "provider_result_missing" for row in rows) == 1
    assert {row["provider_match_id"] for row in rows if not row["opponent_identity_match"]} == {
        85344, 85445, 85521, 85561, 85585, 85670
    }
