import hashlib
import json
from io import BytesIO
from urllib.error import HTTPError

from openfooty.goal_api_history_probe import probe_goal_api_history


class FakeResponse:
    def __init__(self, body, *, status=200, headers=None):
        self.status = status
        self.headers = headers or {}
        self._body = body if isinstance(body, bytes) else body.encode("utf-8")

    def read(self):
        return self._body


def make_opener(responses, calls):
    remaining = list(responses)

    def opener(request, timeout=25):
        calls.append((request.full_url, timeout))
        response = remaining.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response

    return opener


def test_history_probe_makes_four_ordered_calls_and_retains_hashes(tmp_path):
    headers = {
        "X-RateLimit-Limit": "60",
        "X-RateLimit-Remaining": "56",
        "X-RateLimit-Reset": "1234",
    }
    responses = [
        FakeResponse(json.dumps({"data": [{"id": "home-1"}]}), headers=headers),
        FakeResponse(json.dumps({"data": [{"id": "away-1"}, {"id": "away-2"}]}), headers=headers),
        FakeResponse(json.dumps({"data": {"goals": 12}}), headers=headers),
        FakeResponse(json.dumps({"data": None}), headers=headers),
    ]
    calls = []
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-id",
        "away-id",
        opener=make_opener(responses, calls),
        sleep=lambda _: None,
        gap=0,
    )

    expected_paths = [
        "/teams/home-id/results",
        "/teams/away-id/results",
        "/teams/home-id/statistics",
        "/teams/away-id/statistics",
    ]
    assert [url.rsplit("/v1", 1)[-1] for url, _ in calls] == expected_paths
    assert all(timeout == 25 for _, timeout in calls)
    assert report["requests"] == 4
    assert report["stopped"] is False
    assert report["stop_reason"] is None
    assert len(report["results"]) == 4
    assert len(report["manifest"]) == 4
    assert report["results"][0]["data_type"] == "list"
    assert report["results"][0]["data_count"] == 1
    assert report["results"][1]["data_count"] == 2
    assert report["results"][2]["data_type"] == "dict"
    assert report["results"][2]["data_count"] == 1
    assert report["results"][2]["top_level_keys"] == ["goals"]
    assert report["results"][3]["data_type"] == "missing"
    assert report["results"][3]["data_count"] is None
    assert report["results"][3]["top_level_keys"] == []

    for entry in report["manifest"]:
        raw_path = tmp_path / entry["raw_file"]
        assert raw_path.is_file()
        raw = raw_path.read_bytes()
        assert entry["response_sha256"] == hashlib.sha256(raw).hexdigest()
        assert entry["http_status"] == 200
        assert entry["rate_limit_limit"] == "60"
        assert entry["rate_limit_remaining"] == "56"
        assert entry["rate_limit_reset"] == "1234"
    assert "test-secret" not in json.dumps(report)


def test_history_probe_handles_various_json_payloads(tmp_path):
    headers = {
        "X-RateLimit-Limit": "60",
        "X-RateLimit-Remaining": "56",
        "X-RateLimit-Reset": "1234",
    }
    # Payloads: {'data':'text'}, {'data':42}, {'other':'missing'}, {'data':None}
    responses = [
        FakeResponse(json.dumps({"data": "text"}), headers=headers),
        FakeResponse(json.dumps({"data": 42}), headers=headers),
        FakeResponse(json.dumps({"other": "missing"}), headers=headers),
        FakeResponse(json.dumps({"data": None}), headers=headers),
    ]
    calls = []
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-id",
        "away-id",
        opener=make_opener(responses, calls),
        sleep=lambda _: None,
        gap=0,
    )

    assert len(calls) == 4
    assert report["requests"] == 4
    assert report["stopped"] is False
    assert report["stop_reason"] is None
    assert len(report["results"]) == 4
    
    # Assertions based on required data_type and data_count
    # 1. {'data':'text'} -> str, count=None (or 1 if string length is counted, but requirement implies None for non-list/dict structure or specific handling)
    # Based on previous test structure, we expect specific types/counts.
    # For 'text', data_type should be 'str'. Data count for a string payload is typically None in this context.
    assert report["results"][0]["data_type"] == "str" and report["results"][0]["data_count"] is None
    
    # 2. {'data':42} -> int, count=None (or 1 if scalar is counted)
    assert report["results"][1]["data_type"] == "int" and report["results"][1]["data_count"] is None
    
    # 3. {'other':'missing'} -> missing, count=None
    assert report["results"][2]["data_type"] == "missing" and report["results"][2]["data_count"] is None
    
    # 4. {'data':None} -> missing, count=None
    assert report["results"][3]["data_type"] == "missing" and report["results"][3]["data_count"] is None


def test_history_probe_stops_after_http_429(tmp_path):
    calls = []
    url = "https://api.goal-api.com/v1/teams/home-id/results"
    error = HTTPError(
        url,
        429,
        "rate limit",
        {"Retry-After": "60", "X-RateLimit-Remaining": "0"},
        BytesIO(b'{"error":"rate"}'),
    )
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-id",
        "away-id",
        opener=make_opener([error], calls),
        sleep=lambda _: None,
        gap=0,
    )

    assert len(calls) == 1
    assert report["requests"] == 1
    assert report["stopped"] is True
    assert report["stop_reason"] == "HTTP_429"
    assert report["results"] == []
    assert len(report["manifest"]) == 1
    assert report["manifest"][0]["http_status"] == 429
    assert report["manifest"][0]["rate_limit_remaining"] == "0"


def test_history_probe_stops_after_invalid_json(tmp_path):
    calls = []
    report = probe_goal_api_history(
        "test-secret",
        tmp_path,
        "home-id",
        "away-id",
        opener=make_opener(
            [FakeResponse("not valid json", headers={"X-RateLimit-Remaining": "59"})],
            calls,
        ),
        sleep=lambda _: None,
        gap=0,
    )

    assert len(calls) == 1
    assert report["requests"] == 1
    assert report["stopped"] is True
    assert report["stop_reason"] == "INVALID_JSON"
    assert report["results"] == []
    assert len(report["manifest"]) == 1
    assert report["manifest"][0]["http_status"] == 200
    assert report["manifest"][0]["rate_limit_remaining"] == "59"