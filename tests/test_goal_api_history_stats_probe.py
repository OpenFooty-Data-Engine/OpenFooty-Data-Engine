from __future__ import annotations

import json
import urllib.error
from io import BytesIO
from pathlib import Path

from openfooty.goal_api_history_stats_probe import ProbeClient, probe, summarize_payload


class FakeResponse:
    status = 200
    headers = {"x-ratelimit-remaining": "94"}

    def __init__(self, payload):
        self.body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.body


def test_summarize_payload_counts_and_pagination():
    result = summarize_payload({"data": [{"id": "a"}, {"id": "b"}], "pagination": {"hasMore": False}})
    assert result["data_count"] == 2
    assert result["pagination"] == {"hasMore": False}
    assert result["sample_records"][0]["id"] == "a"


def test_probe_is_bounded_and_retains_hashes(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("openfooty.goal_api_history_stats_probe.source_control.require_source_operation", lambda *_: None)
    calls = []

    def opener(request, timeout=25):
        calls.append(request.full_url)
        return FakeResponse({"data": [{"id": f"row-{len(calls)}"}], "pagination": {"hasMore": False}})

    report = probe("test-key", tmp_path, opener=opener, sleep=lambda _: None)
    assert report["status"] == "COMPLETED"
    assert report["requests_attempted"] == 6
    assert len(calls) == 6
    assert all("Authorization" not in url for url in calls)
    assert all(Path(tmp_path, item["raw_file"]).exists() for item in report["request_manifest"])
    assert all(len(item["response_sha256"]) == 64 for item in report["request_manifest"])


def test_probe_stops_on_rate_limit(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("openfooty.goal_api_history_stats_probe.source_control.require_source_operation", lambda *_: None)
    calls = []

    def opener(request, timeout=25):
        calls.append(request.full_url)
        raise urllib.error.HTTPError(request.full_url, 429, "rate limit", {}, BytesIO(b'{"error":"quota"}'))

    report = probe("test-key", tmp_path, opener=opener, sleep=lambda _: None)
    assert report["status"] == "BLOCKED_QUOTA_EXHAUSTED"
    assert report["requests_attempted"] == 1
    assert report["stop_reason"] == "HTTP_429"
