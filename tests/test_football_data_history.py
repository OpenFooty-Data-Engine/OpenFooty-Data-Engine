import io
import json
from datetime import date

from openfooty.football_data_history import (
    date_windows,
    fetch_football_data_history,
    future_date_windows,
)


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def _opener(payload):
    def open_request(request, timeout=30):
        assert request.get_header("X-auth-token") == "token"
        return _Response(json.dumps(payload).encode())

    return open_request


def test_date_windows_are_bounded():
    windows = date_windows(20, today=date(2026, 12, 16))

    assert windows == [
        (date(2026, 11, 26), date(2026, 12, 3)),
        (date(2026, 12, 4), date(2026, 12, 11)),
        (date(2026, 12, 12), date(2026, 12, 16)),
    ]


def test_future_date_windows_cover_upcoming_fixtures():
    windows = future_date_windows(20, today=date(2026, 12, 16))

    assert windows == [
        (date(2026, 12, 16), date(2026, 12, 23)),
        (date(2026, 12, 24), date(2026, 12, 31)),
        (date(2027, 1, 1), date(2027, 1, 5)),
    ]


def test_history_fetch_can_request_upcoming_matches(tmp_path):
    report = fetch_football_data_history(
        tmp_path,
        days=0,
        days_ahead=7,
        today=date(2026, 12, 16),
        token="token",
        opener=_opener({"matches": [{"id": 1, "utcDate": "2026-12-20T15:00:00Z"}]}),
        sleep=lambda _: None,
    )

    assert report["windows"] == 2
    assert report["future_windows"] == 1
    assert report["future_matches"] == 1


def test_history_fetch_writes_grounded_raw_windows(tmp_path):
    payload = {
        "matches": [
            {"id": 1, "utcDate": "2026-12-01T20:00:00Z"},
            {"id": 2, "utcDate": "2026-12-02T20:00:00Z"},
        ]
    }

    report = fetch_football_data_history(
        tmp_path,
        days=8,
        token="token",
        opener=_opener(payload),
        sleep=lambda _: None,
    )

    assert report["status"] == "FETCHED"
    assert report["windows"] == 2
    assert report["matches"] == 4
    assert len(list(tmp_path.glob("football_data_matches_history_*.raw"))) == 2


def test_history_fetch_skips_without_secret(tmp_path):
    report = fetch_football_data_history(tmp_path, days=8, token="")

    assert report["status"] == "SKIPPED_SECRET_MISSING"
    assert not list(tmp_path.glob("*.raw"))


def test_history_fetch_records_window_errors_and_continues(tmp_path):
    calls = {"count": 0}

    def flaky(request, timeout=30):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("boom")
        return _Response(json.dumps({"matches": []}).encode())

    report = fetch_football_data_history(
        tmp_path,
        days=8,
        token="token",
        opener=flaky,
        sleep=lambda _: None,
    )

    assert len(report["errors"]) == 1
    assert report["windows"] == 1
