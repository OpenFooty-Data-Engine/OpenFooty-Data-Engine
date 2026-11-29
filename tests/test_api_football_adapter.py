from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError
from io import BytesIO

import pytest

from openfooty.adapters.api_football import (
    APIFootballClient,
    APIFootballError,
    APIFootballQuotaError,
    APIFootballRateLimitError,
)
from openfooty.source_control import SourceControlError


class FakeResponse:
    def __init__(self, payload, headers=None, status=200):
        self.status = status
        self.headers = headers or {}
        self.body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None


def enabled_source_controls(tmp_path: Path, *, enabled: bool = True) -> Path:
    root = Path(__file__).resolve().parents[1]
    payload = json.loads((root / "config" / "source_controls.json").read_text(encoding="utf-8"))
    payload["sources"]["api-football"]["enabled"] = enabled
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_status_reports_only_free_plan_and_quota_fields(tmp_path):
    path = enabled_source_controls(tmp_path)
    payload = {
        "errors": [],
        "response": {
            "account": {"firstname": "Private", "email": "private@example.test"},
            "subscription": {"plan": "Free", "active": True},
            "requests": {"current": 12, "limit_day": 100},
        },
    }
    headers = {
        "x-ratelimit-requests-limit": "100",
        "x-ratelimit-requests-remaining": "88",
        "X-RateLimit-Limit": "10",
        "X-RateLimit-Remaining": "9",
    }
    client = APIFootballClient(
        "test-secret",
        opener=lambda *_args, **_kwargs: FakeResponse(payload, headers),
        request_gap_seconds=6.2,
        sleep_fn=lambda _delay: None,
        source_controls_path=path,
    )
    status = client.status()
    assert status["plan"] == "Free"
    assert status["daily_limit"] == 100
    assert status["daily_remaining"] == 88
    assert status["minute_limit"] == 10
    assert status["minute_remaining"] == 9
    assert "email" not in status
    assert "Private" not in str(status)
    assert client.ensure_free_tier_budget(7)["daily_remaining"] == 88


def test_paid_plan_is_rejected_before_any_data_request(tmp_path):
    path = enabled_source_controls(tmp_path)
    calls = []
    payload = {"errors": [], "response": {"subscription": {"plan": "Pro", "active": True}, "requests": {"current": 1, "limit_day": 7500}}}
    client = APIFootballClient("test-secret", opener=lambda *a, **k: (calls.append(1) or FakeResponse(payload)), request_gap_seconds=6.2, sleep_fn=lambda _delay: None, source_controls_path=path)
    client.status()
    with pytest.raises(APIFootballQuotaError, match="does not use paid tiers"):
        client.ensure_free_tier_budget(7)
    assert len(calls) == 1


def test_fixtures_by_date_normalizes_utc_and_tracks_paging_and_hash(tmp_path):
    path = enabled_source_controls(tmp_path)
    payload = {"errors": [], "paging": {"current": 1, "total": 1}, "response": [{"fixture": {"id": 10}}]}
    headers = {"x-ratelimit-requests-remaining": "87", "X-RateLimit-Remaining": "8"}
    status_payload = {"errors": [], "response": {"subscription": {"plan": "Free", "active": True}, "requests": {"current": 12, "limit_day": 100}}}
    captured = []
    def opener(request, timeout):
        if request.full_url.endswith("/status"):
            return FakeResponse(status_payload, headers)
        captured.append((request.full_url, request.get_header("X-apisports-key"), timeout))
        return FakeResponse(payload, headers)
    client = APIFootballClient("test-secret", opener=opener, request_gap_seconds=6.2, sleep_fn=lambda _delay: None, source_controls_path=path)
    client.status()
    client.ensure_free_tier_budget(1)
    rows = client.fixtures_by_date("2026-11-30", timezone="UTC")
    assert rows == [{"fixture": {"id": 10}}]
    assert "date=2026-11-30" in captured[0][0]
    assert "timezone=UTC" in captured[0][0]
    assert captured[0][1] == "test-secret"
    assert client.last_paging == {"current": 1, "total": 1}
    assert client.last_quota["daily_remaining"] == 87
    assert client.last_raw_sha256
    assert client.data_request_count == 1
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        client.fixtures_by_date("30-11-2026")


def test_source_switch_blocks_network_request_before_opener(tmp_path):
    path = enabled_source_controls(tmp_path, enabled=False)
    calls = []
    client = APIFootballClient("test-secret", opener=lambda *a, **k: calls.append(1), request_gap_seconds=6.2, sleep_fn=lambda _delay: None, source_controls_path=path)
    with pytest.raises(SourceControlError):
        client.fixtures_by_date("2026-11-30")
    assert calls == []


def test_rate_limit_stops_without_retry(tmp_path):
    path = enabled_source_controls(tmp_path)
    calls = []
    def opener(request, timeout):
        calls.append(request.full_url)
        if request.full_url.endswith("/status"):
            return FakeResponse({"errors": [], "response": {"subscription": {"plan": "Free", "active": True}, "requests": {"current": 0, "limit_day": 100}}})
        raise HTTPError(request.full_url, 429, "Too Many Requests", {}, BytesIO(b""))
    client = APIFootballClient("test-secret", opener=opener, request_gap_seconds=6.2, sleep_fn=lambda _delay: None, source_controls_path=path)
    client.status()
    client.ensure_free_tier_budget(1)
    with pytest.raises(APIFootballRateLimitError, match="do not retry"):
        client.fixtures_by_date("2026-11-30")
    assert len(calls) == 2
    assert calls[-1].endswith("/fixtures?date=2026-11-30&timezone=UTC")


def test_request_gap_and_per_run_cap_are_enforced(tmp_path):
    path = enabled_source_controls(tmp_path)
    sleeps = []
    calls = []
    payload = {"errors": [], "response": []}
    status_payload = {"errors": [], "response": {"subscription": {"plan": "Free", "active": True}, "requests": {"current": 0, "limit_day": 100}}}
    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(status_payload if request.full_url.endswith("/status") else payload)
    client = APIFootballClient(
        "test-secret",
        opener=opener,
        request_gap_seconds=6.2,
        max_requests_per_run=2,
        sleep_fn=sleeps.append,
        monotonic_fn=lambda: 0.0,
        source_controls_path=path,
    )
    client.status()
    client.ensure_free_tier_budget(2)
    client.fixtures_by_date("2026-11-30")
    client.fixtures_by_date("2026-12-01")
    assert sleeps == [6.2, 6.2]
    with pytest.raises(APIFootballQuotaError, match="Per-run API-Football cap"):
        client.fixtures_by_date("2026-12-02")
    assert len(calls) == 3
    assert calls[0].endswith("/status")


def test_free_tier_daily_remaining_must_cover_planned_window(tmp_path):
    path = enabled_source_controls(tmp_path)
    payload = {"errors": [], "response": {"subscription": {"plan": "Free", "active": True}, "requests": {"current": 98, "limit_day": 100}}}
    client = APIFootballClient("test-secret", opener=lambda *a, **k: FakeResponse(payload), request_gap_seconds=6.2, sleep_fn=lambda _delay: None, source_controls_path=path)
    client.status()
    with pytest.raises(APIFootballQuotaError, match="Only 2"):
        client.ensure_free_tier_budget(7)


def test_api_key_is_not_leaked_in_provider_error(tmp_path):
    path = enabled_source_controls(tmp_path)
    payload = {"errors": {"key": "test-secret", "reason": "invalid test-secret"}, "response": []}
    status_payload = {"errors": [], "response": {"subscription": {"plan": "Free", "active": True}, "requests": {"current": 0, "limit_day": 100}}}
    client = APIFootballClient(
        "test-secret",
        opener=lambda request, timeout: FakeResponse(status_payload if request.full_url.endswith("/status") else payload),
        request_gap_seconds=6.2,
        sleep_fn=lambda _delay: None,
        source_controls_path=path,
    )
    client.status()
    client.ensure_free_tier_budget(1)
    with pytest.raises(APIFootballError) as exc:
        client.fixtures_by_date("2026-11-30")
    assert "test-secret" not in str(exc.value)
