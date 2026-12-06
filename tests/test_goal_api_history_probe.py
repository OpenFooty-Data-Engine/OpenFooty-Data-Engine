import hashlib
import json

from openfooty.goal_api_history_probe import probe_goal_api_history


class FakeResponse:
    def __init__(self, status=200, headers=None, body=b"{}"):
        self.status = status
        self.headers = headers or {}
        self._body = body if isinstance(body, bytes) else body.encode("utf-8")

    def read(self):
        return self._body


def _opener_for(payloads, calls):
    remaining = list(payloads)

    def opener(request, timeout=25):
        calls.append((request.full_url, timeout))
        status, headers, body = remaining.pop(0)
        return FakeResponse(status=status, headers=headers, body=body)

    return opener


def test_probe_uses_four_ordered_goalclient_requests_and_retains_raw_hashes(tmp_path):
    payloads = [
        (200, {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "56", "X-RateLimit-Reset": "1234"}, json.dumps({"data": [{"id": "r1"}]})),
        (200, {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "55", "X-RateLimit-Reset": "1234"}, json.dumps({"data": [{"id": "r2"}, {"id": "r3"}]})),
        (200, {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "54", "X-RateLimit-Reset": "1234"}, json.dumps({"data": {"goals": 12}})),
        (200, {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "53", "X-RateLimit-Reset": "1234"}, json.dumps({"data": None})),
    ]
    calls = []
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-provider-id",
        "away-provider-id",
        opener=_opener_for(payloads, calls),
        sleep=lambda _: None,
        gap=0,
    )

    expected_paths = [
        "/teams/home-provider-id/results",
        "/teams/away-provider-id/results",
        "/teams/home-provider-id/statistics",
        "/teams/away-provider-id/statistics",
    ]
    assert [url.rsplit("/v1", 1)[-1] for url, _ in calls] == expected_paths
    assert all(timeout == 25 for _, timeout in calls)
    assert report["requests"] == 4
    assert report["stopped"] is False
    assert report["stop_reason"] is None
    assert len(report["results"]) == 4
    assert len(report["manifest"]) == 4
    assert report["results"][0]["data_count"] == 1
    assert report["results"][1]["data_count"] == 2
    assert report["results"][2]["data_type"] == "dict"
    assert report["results"][2]["data_keys"] == ["goals"]
    assert report["results"][3]["data_type"] == "NoneType"
    assert report["results"][3]["data_keys"] == []

    for entry in report["manifest"]:
        raw_path = tmp_path / entry["raw_file"]
        assert raw_path.is_file()
        raw = raw_path.read_bytes()
        assert entry["response_sha256"] == hashlib.sha256(raw).hexdigest()
        assert entry["rate_limit_limit"] == "60"
        assert entry["rate_limit_remaining"] in {"53", "54", "55", "56"}
        assert entry["rate_limit_reset"] == "1234"
    assert "test-secret" not in json.dumps(report)


def test_probe_stops_after_http_429_without_later_requests(tmp_path):
    calls = []
    opener = _opener_for(
        [(429, {"Retry-After": "60"}, "rate limited")],
        calls,
    )
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-provider-id",
        "away-provider-id",
        opener=opener,
        sleep=lambda _: None,
        gap=0,
    )

    assert len(calls) == 1
    assert report["requests"] == 1
    assert report["stopped"] is True
    assert report["stop_reason"] == "HTTP_429"
    assert len(report["manifest"]) == 1
    assert report["results"] == []


def test_probe_stops_on_invalid_json_and_preserves_goalclient_reason(tmp_path):
    calls = []
    opener = _opener_for(
        [(200, {"Content-Type": "application/json"}, "not valid json")],
        calls,
    )
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-provider-id",
        "away-provider-id",
        opener=opener,
        sleep=lambda _: None,
        gap=0,
    )

    assert len(calls) == 1
    assert report["requests"] == 1
    assert report["stopped"] is True
    assert report["stop_reason"] == "INVALID_JSON"
    assert len(report["manifest"]) == 1
    assert report["results"] == []
