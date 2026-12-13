import json
from pathlib import Path


def test_layer4_live_fixture_source_recheck_preserves_accuracy_and_conflicts():
    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "diagnostics/layer4_live_fixture_source_recheck_2026-11-23.json").read_text()
    )
    openligadb = next(s for s in report["sources"] if s["source_id"] == "openligadb")
    epl = openligadb["premier_league_matchday_12"]
    bundesliga = openligadb["bundesliga_matchdays_12_to_18"]
    worldcup26 = next(s for s in report["sources"] if s["source_id"] == "worldcup26")

    assert epl["rows"] == 10
    assert epl["ordered_team_pairings_matched"] == 10
    assert epl["fixture_dates_matched"] == 10
    assert epl["explicit_utc_kickoff_times_matched"] == 8
    assert len(epl["fixtures"]) == 10
    assert epl["two_kickoff_times_not_published_in_reference"] is True

    assert bundesliga["rows"] == 63
    assert bundesliga["ordered_team_pairings_matched"] == 63
    assert bundesliga["local_kickoff_matches"] == 62
    assert bundesliga["local_kickoff_differences"] == 1
    assert bundesliga["conflict"]["match_id"] == 83298
    assert bundesliga["conflict"]["disposition"] == "FLAG_CONFLICT_DO_NOT_AUTO_CORRECT"

    assert openligadb["status_capability"]["distinguishes_scheduled_postponed_cancelled_live"] is False
    assert worldcup26["decision"] == "REJECT_FOR_FIXTURE_SCHEDULING"
    assert worldcup26["date_and_time_errors"] == 7
    assert report["layer4_complete"] is False
