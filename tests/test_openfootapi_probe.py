from __future__ import annotations

import hashlib
import io
import json
import urllib.error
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
    body = b'{"error":{"code":"quota_exceeded","message":"slow down"}}'
    headers = {"Content-Type": "application/json", "Date": "Wed, 18 Nov 2026 00:00:00 GMT"}

    def fake_urlopen(*args, **kwargs):
        raise urllib.error.HTTPError(
            "https://openfootapi.com/v1/matches",
            429,
            "Too Many Requests",
            headers,
            io.BytesIO(body),
        )

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = request_json("/v1/matches?date=2026-11-18&status=scheduled", tmp_path)
    raw = tmp_path / result["raw_body_file"]
    assert result["http_status"] == 429
    assert result["json_valid"] is True
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == result["body_sha256"]
    assert json.loads(raw.read_text())["error"]["code"] == "quota_exceeded"



def test_probe_writes_skip_report_when_manual_switch_is_off(
    tmp_path: Path, monkeypatch
) -> None:
    from openfooty import openfootapi_probe

    monkeypatch.setenv("OPENFOOTAPI_AUDIT_DIR", str(tmp_path))
    monkeypatch.setattr(
        "openfooty.source_control.operation_is_allowed", lambda *args, **kwargs: False
    )
    assert openfootapi_probe.main() == 0
    report = json.loads((tmp_path / "qualification_report.json").read_text())
    assert report["decision"] == "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_BLOCKED"
    assert report["requests_attempted"] == 0
