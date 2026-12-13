from datetime import datetime, timedelta, timezone
import json

import pytest

from openfooty.adapters.espn_budget import reserve_requests


def test_reserves_49_before_collection_and_persists_run_id(tmp_path):
    path = tmp_path / "ledger.json"
    now = datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)

    result = reserve_requests(path, run_id="run-1", now=now)

    assert result["requests_reserved"] == 49
    assert result["active_requests_after_reservation"] == 49
    ledger = json.loads(path.read_text())
    assert ledger["source_id"] == "espn"
    assert ledger["reservations"][0]["run_id"] == "run-1"
    assert ledger["reservations"][0]["reservation_status"] == "CHARGED_BEFORE_COLLECTION"


def test_blocks_second_collection_inside_rolling_seven_days(tmp_path):
    path = tmp_path / "ledger.json"
    now = datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)
    reserve_requests(path, run_id="run-1", now=now)

    with pytest.raises(RuntimeError, match="rolling seven-day budget exhausted"):
        reserve_requests(path, run_id="run-2", now=now + timedelta(days=6, hours=23))


def test_allows_new_collection_after_previous_reservation_expires(tmp_path):
    path = tmp_path / "ledger.json"
    now = datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)
    reserve_requests(path, run_id="run-1", now=now)

    result = reserve_requests(path, run_id="run-2", now=now + timedelta(days=7))

    assert result["active_requests_before_reservation"] == 0
    assert result["active_requests_after_reservation"] == 49


def test_failed_or_partial_run_reservation_remains_charged(tmp_path):
    path = tmp_path / "ledger.json"
    now = datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)
    reserve_requests(path, run_id="failed-run", now=now)

    with pytest.raises(RuntimeError, match="rolling seven-day budget exhausted"):
        reserve_requests(path, run_id="retry-run", now=now + timedelta(hours=1))


def test_duplicate_run_id_is_rejected(tmp_path):
    path = tmp_path / "ledger.json"
    now = datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)
    reserve_requests(path, run_id="same-run", now=now)

    with pytest.raises(ValueError, match="already has"):
        reserve_requests(path, run_id="same-run", now=now + timedelta(minutes=1))


def test_rejects_naive_clock_and_malformed_ledger(tmp_path):
    path = tmp_path / "ledger.json"
    with pytest.raises(ValueError, match="timezone-aware"):
        reserve_requests(path, run_id="run-1", now=datetime(2026, 12, 9, 5, 0))
    path.write_text(json.dumps({"schema_version": 9, "source_id": "espn", "reservations": []}))
    with pytest.raises(ValueError, match="Invalid ESPN request-budget ledger"):
        reserve_requests(path, run_id="run-2")
