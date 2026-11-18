from __future__ import annotations

import hashlib
import json
from pathlib import Path

from openfooty.openfootapi_probe import request_json, summarize_payload


def test_summarize_payload_preserves_available_provenance_fields() -> None:
    payload = {
        "data": [{
            "id": "comp_example",
            "name": "Example League",
            "season": "2026/27",
            "license": "CC0-1.0",
            "capabilities": {"fixtures": True},
        }],
        "meta": {
            "count": 1,
            "sources": [{"name": "Example Source", "license": "CC0-1.0"}],
        },
    }
    summary = summarize_payload(payload)
    assert summary["data_count"] == 1
    assert summary["sample_records"][0]["license"] == "CC0-1.0"
    assert summary["meta"]["sources"][0]["name"] == "Example Source"


def test_request_json_archives_http_error_body_without_losing_status(
    tmp_path: Path, monkeypatch
) -> None:
    class FakeHeaders:
        def items(self):
            return [
                ("Content-Type", "application/json"),
                ("Date", "Wed, 18 Nov 2026 00:00:00 GMT"),
            ]

    class FakeHTTPError(Exception):
        code = 429
        headers = FakeHeaders()

        def read(self):
            return b'{"error":{"code":"quota_exceeded","message":"slow down"}}'

    def fake_urlopen(*args, **kwargs):
        raise FakeHTTPError()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = request_json("/v1/matches?date=2026-11-18&status=scheduled", tmp_path)
    raw = tmp_path / result["raw_body_file"]
    assert result["http_status"] == 429
    assert result["json_valid"] is True
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == result["body_sha256"]
    assert json.loads(raw.read_text())["error"]["code"] == "quota_exceeded"
