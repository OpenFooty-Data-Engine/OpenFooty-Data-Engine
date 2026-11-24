import pytest

from openfooty.open_matchday_snapshot_diff import compare_snapshots


def fixture(
    fixture_id="fixture-1",
    *,
    date="2026-11-29",
    time="19:00",
    round_value="17",
    home="Home FC",
    away="Away FC",
    record_hash="a" * 64,
    payload_hash="b" * 64,
):
    return {
        "source_id": "open-matchday",
        "competition_id": "esp-segunda",
        "competition": "Spanish Segunda División",
        "season": "2026/27",
        "round": round_value,
        "source_date": date,
        "source_time": time,
        "kickoff_source_time": time,
        "kickoff_timezone_id": None,
        "kickoff_utc": None,
        "home_team": home,
        "away_team": away,
        "source_record_id": None,
        "source_record_id_status": "not_provided_by_source",
        "fixture_id": fixture_id,
        "status": "unknown",
        "record_hash": record_hash,
        "source_url": "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/ESP_2_segunda-division/fixtures_2627.csv",
        "retrieved_at_utc": "2026-11-23T14:09:56Z",
        "source_payload_sha256": payload_hash,
    }


def snapshot(rows, *, generated="2026-11-23T14:09:56Z"):
    return {
        "report_id": "open_matchday_quarantine_collection",
        "generated_at_utc": generated,
        "source_id": "open-matchday",
        "season": "2026/27",
        "fixture_count": len(rows),
        "fixtures": rows,
    }


def test_first_snapshot_reports_no_baseline_not_zero_changes():
    report = compare_snapshots(None, snapshot([fixture()]))
    assert report["baseline_available"] is False
    assert report["change_counts"] is None
    assert report["payload_hash_changes"] is None
    assert report["changes"] == []
    assert report["review_required"] is False


def test_unchanged_snapshots_report_stability():
    report = compare_snapshots(
        snapshot([fixture()], generated="2026-11-23T14:00:00Z"),
        snapshot([fixture()], generated="2026-11-26T05:17:00Z"),
    )
    assert report["change_counts"]["unchanged_fixture_count"] == 1
    assert report["change_counts"]["changed_fixture_count"] == 0
    assert report["payload_hash_changes"] == []
    assert report["review_required"] is False


def test_kickoff_date_and_time_changes_are_flagged_not_auto_rescheduled():
    report = compare_snapshots(
        snapshot([fixture()]),
        snapshot([fixture(date="2026-12-01", time="20:00")]),
    )
    assert report["change_counts"]["kickoff_date_changed"] == 1
    assert report["change_counts"]["kickoff_time_changed"] == 1
    assert report["kickoff_change_means_rescheduled"] is False
    assert report["changes"][0]["review_required"] is True


def test_missing_and_new_fixtures_are_not_called_cancelled_or_scheduled():
    report = compare_snapshots(
        snapshot([fixture("old"), fixture("same")]),
        snapshot([fixture("same"), fixture("new")]),
    )
    changes = {item["fixture_id"]: item for item in report["changes"]}
    assert changes["old"]["change_types"] == ["missing_from_latest_snapshot"]
    assert changes["new"]["change_types"] == ["new_in_latest_snapshot"]
    assert report["missing_fixture_means_cancelled"] is False
    assert report["all_statuses_remain_unknown"] is True


def test_identity_round_and_source_row_changes_are_reported():
    report = compare_snapshots(
        snapshot([fixture()]),
        snapshot([fixture(home="Changed FC", round_value="18")]),
    )
    assert report["change_counts"]["fixture_identity_changed"] == 1
    assert report["change_counts"]["round_changed"] == 1


def test_payload_hash_change_is_reported_even_if_fixture_rows_match():
    report = compare_snapshots(
        snapshot([fixture(payload_hash="b" * 64)]),
        snapshot([fixture(payload_hash="c" * 64)]),
    )
    assert report["payload_hash_changes"][0]["competition_id"] == "esp-segunda"
    assert report["review_required"] is True


def test_duplicate_fixture_ids_are_rejected():
    with pytest.raises(ValueError, match="duplicate fixture_id"):
        compare_snapshots(None, snapshot([fixture("same"), fixture("same")]))


def test_non_unknown_status_or_invented_source_id_is_rejected():
    row = fixture()
    row["status"] = "scheduled"
    with pytest.raises(ValueError, match="status=unknown"):
        compare_snapshots(None, snapshot([row]))
    row = fixture()
    row["source_record_id"] = "generated-123"
    with pytest.raises(ValueError, match="must not invent"):
        compare_snapshots(None, snapshot([row]))


def test_source_and_season_are_validated():
    current = snapshot([fixture()])
    current["season"] = "2025/26"
    with pytest.raises(ValueError, match="season must be 2026/27"):
        compare_snapshots(None, current)



def test_private_use_permission_is_separate_from_collection_and_quality_state():
    report = compare_snapshots(None, snapshot([fixture()]))
    assert report["source_permissions"]["status"] == "TECHNICAL_TEST_ONLY"
    assert report["source_permissions"]["activity_permissions"]["quarantine_retention"] is False
    assert report["source_permissions"]["activity_permissions"]["canonical_ingestion"] is False
    assert report["source_permissions"]["activity_permissions"]["training"] is False
    assert report["source_permissions"]["activity_permissions"]["prediction"] is False
    assert report["redistribution_authorized"] is False
    assert report["canonical_ingestion_executed"] is False
    assert report["training_use_executed"] is False
    assert report["prediction_use_executed"] is False
    assert report["record_level_quality_gate_required"] is True
