import pytest

from openfooty.openligadb_snapshot_diff import compare_snapshots


def fixture(
    event_id="1",
    *,
    kickoff="2026-11-24T18:00:00Z",
    finished=False,
    home="10",
    away="20",
    matchday=12,
    updated="2026-11-23T03:00:00",
    raw_hash="a" * 64,
):
    return {
        "source_id": "openligadb",
        "source_event_id": event_id,
        "league_shortcut": "pl",
        "season": 2026,
        "home_team_id": home,
        "home_team": "Home FC",
        "away_team_id": away,
        "away_team": "Away FC",
        "kickoff_local": "2026-11-24T19:00:00",
        "timezone_id": None,
        "kickoff_utc": kickoff,
        "matchday": matchday,
        "matchday_name": f"{matchday}. Spieltag",
        "match_is_finished": finished,
        "status": "unknown" if not finished else "completed",
        "status_basis": "test",
        "last_update_datetime": updated,
        "source_url": "https://api.openligadb.de/getmatchdata/pl/2026",
        "retrieved_at_utc": "2026-11-23T03:00:00Z",
        "raw_sha256": raw_hash,
    }


def snapshot(rows, *, generated="2026-11-23T03:00:00Z"):
    return {
        "report_id": "openligadb_quarantine_collection",
        "generated_at_utc": generated,
        "source_id": "openligadb",
        "season": 2026,
        "fixture_count": len(rows),
        "fixtures": rows,
    }


def test_first_snapshot_reports_no_baseline_not_zero_changes():
    report = compare_snapshots(None, snapshot([fixture()]))

    assert report["baseline_available"] is False
    assert report["change_counts"] is None
    assert report["raw_endpoint_hash_changes"] is None
    assert report["changes"] == []
    assert report["review_required"] is False


def test_unchanged_snapshots_report_stability():
    previous = snapshot([fixture()], generated="2026-11-22T03:00:00Z")
    current = snapshot([fixture()], generated="2026-11-23T03:00:00Z")

    report = compare_snapshots(previous, current)

    assert report["change_counts"]["unchanged_event_count"] == 1
    assert report["change_counts"]["changed_event_count"] == 0
    assert report["raw_endpoint_hash_changes"] == []
    assert report["review_required"] is False


def test_kickoff_change_is_reported_for_review_not_auto_rescheduled():
    previous = snapshot([fixture()])
    current = snapshot([fixture(kickoff="2026-11-25T18:00:00Z")])

    report = compare_snapshots(previous, current)

    assert report["change_counts"]["kickoff_changed"] == 1
    assert report["changes"][0]["change_types"] == ["kickoff_changed"]
    assert report["changes"][0]["review_required"] is True
    assert report["kickoff_change_means_rescheduled"] is False


def test_finished_flag_transition_is_recorded_without_inventing_fixture_state():
    previous = snapshot([fixture(finished=False)])
    current = snapshot([fixture(finished=True)])

    report = compare_snapshots(previous, current)

    assert report["change_counts"]["match_finished_flag_changed"] == 1
    assert report["changes"][0]["previous"]["status"] == "unknown"
    assert report["changes"][0]["current"]["status"] == "completed"


def test_missing_and_added_events_are_not_called_cancelled_or_newly_scheduled():
    previous = snapshot([fixture("1"), fixture("2")])
    current = snapshot([fixture("1"), fixture("3")])

    report = compare_snapshots(previous, current)

    by_id = {row["source_event_id"]: row for row in report["changes"]}
    assert by_id["2"]["change_types"] == ["missing_from_latest_snapshot"]
    assert by_id["3"]["change_types"] == ["new_in_latest_snapshot"]
    assert report["missing_from_latest_means_cancelled"] is False
    assert "absence does not prove" in by_id["2"]["interpretation"]


def test_identity_and_matchday_changes_are_reported():
    previous = snapshot([fixture()])
    current = snapshot([fixture(home="99", matchday=13)])

    report = compare_snapshots(previous, current)

    assert report["change_counts"]["fixture_identity_changed"] == 1
    assert report["change_counts"]["matchday_changed"] == 1


def test_duplicate_event_ids_are_rejected():
    with pytest.raises(ValueError, match="duplicate source_event_id"):
        compare_snapshots(None, snapshot([fixture("1"), fixture("1")]))


def test_timezone_naive_kickoff_is_rejected():
    row = fixture(kickoff="2026-11-24T18:00:00")
    with pytest.raises(ValueError, match="must include a timezone"):
        compare_snapshots(None, snapshot([row]))


def test_snapshot_source_and_season_must_match():
    previous = snapshot([fixture()])
    current = snapshot([fixture()])
    current["season"] = 2027

    with pytest.raises(ValueError, match="same season"):
        compare_snapshots(previous, current)


def test_private_use_permission_is_separate_from_quality_promotion_and_execution():
    report = compare_snapshots(None, snapshot([fixture()]))

    assert report["source_permissions"]["status"] == "DOWNSTREAM_USE_APPROVED"
    assert report["source_permissions"]["rights_status"].startswith("ODBL_1_0")
    assert report["source_permissions"]["activity_permissions"]["canonical_ingestion"] is True
    assert report["source_permissions"]["activity_permissions"]["training"] is True
    assert report["source_permissions"]["activity_permissions"]["prediction"] is True
    assert report["redistribution_authorized"] is False
    assert report["canonical_promotion_authorized"] is False
    assert report["canonical_ingestion_executed"] is False
    assert report["training_use_executed"] is False
    assert report["prediction_use_executed"] is False
    assert report["record_level_quality_gate_required"] is True
