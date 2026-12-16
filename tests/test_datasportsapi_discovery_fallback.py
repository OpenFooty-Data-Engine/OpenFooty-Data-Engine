from __future__ import annotations

import io
import json
from urllib.error import HTTPError

from openfooty.datasportsapi_fixture_statistics_snapshots import collect_fixture_statistics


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
