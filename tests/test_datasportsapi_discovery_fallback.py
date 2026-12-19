from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from urllib.error import HTTPError

from openfooty.datasportsapi_fixture_statistics_snapshots import collect_fixture_statistics


@pytest.fixture(autouse=True)
def _enable_datasportsapi_for_policy_tests(monkeypatch, tmp_path):
    policy = tmp_path / "provider_policy.json"
    policy.write_text(json.dumps({
        "schema_version": "provider-policy-v1",
        "providers": {"datasportsapi": {"collection_enabled": True, "state": "READY"}},
    }), encoding="utf-8")
    monkeypatch.setattr("openfooty.provider_policy.DEFAULT_PATH", policy)
    controls = json.loads(Path("config/source_controls.json").read_text(encoding="utf-8"))
    state = controls["sources"]["datasportsapi"]
    state["enabled"] = True
    state["excluded_operations"] = []
    control_path = tmp_path / "source_controls.json"
    control_path.write_text(json.dumps(controls), encoding="utf-8")
    monkeypatch.setattr("openfooty.source_control.CONFIG_PATH", control_path)


class _PaymentRequiredOpener:
    def __init__(self):
        self.calls = 0

    def __call__(self, request, timeout=None):
        self.calls += 1
        raise HTTPError(
            request.full_url,
            402,
            "Payment Required",
            {},
            io.BytesIO(b'{"error":"trial expired"}'),
        )


def test_zero_eligible_fixtures_attempts_discovery_and_reports_402(tmp_path, monkeypatch):
    monkeypatch.setenv("DATASPORTSAPI_API_KEY", "test-key")
    qualification = tmp_path / "qualification_report.json"
    qualification.write_text(json.dumps({
        "generated_at_utc": "2026-12-14T00:00:00Z",
        "providers": {"datasportsapi": {"records": []}},
    }), encoding="utf-8")
    opener = _PaymentRequiredOpener()

    report = collect_fixture_statistics(
        qualification,
        tmp_path / "out",
        api_key="test-key",
        opener=opener,
        max_requests=2,
        gap_seconds=0,
    )

    assert report["status"] == "PROVIDER_ACCESS_BLOCKED"
    assert report["stop_reason"] == "HTTP_402_PAYMENT_REQUIRED"
    assert report["discovery_fallback"]["requests_attempted"] == 1
    assert opener.calls == 1
    assert (tmp_path / "out" / "report.json").is_file()
