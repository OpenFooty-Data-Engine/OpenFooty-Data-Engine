import json
from pathlib import Path

import pytest
from datetime import date
from io import BytesIO
from urllib.error import HTTPError

from openfooty.datasportsapi_fixture_statistics_snapshots import (
    collect_fixture_statistics,
    explain_target_selection,
)
from openfooty.free_tier_provider_qualification import qualify_datasportsapi
from openfooty.provider_state import ProviderStateStore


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


def _record(**overrides):
    row = {
        "lifecycle_raw": "finished",
        "home_score": 1,
        "away_score": 0,
        "target_competition": "eng-premier-league",
        "provider_event_id": "e1",
        "kickoff_utc": "2026-12-15T15:00:00Z",
        "provider_competition_id": "c1",
        "provider_season_id": "s1",
        "home_team_id": "h",
        "home_team": "Home",
        "away_team_id": "a",
        "away_team": "Away",
    }
    row.update(overrides)
    return row


def test_target_selection_explains_each_rejection_reason():
    report = {
        "generated_at_utc": "2026-12-16T00:00:00Z",
        "providers": {"datasportsapi": {"records": [
            _record(),
            _record(lifecycle_raw="scheduled"),
            _record(home_score=None),
            _record(target_competition=""),
            _record(kickoff_utc="not-a-time"),
            _record(kickoff_utc="2026-01-01T00:00:00Z"),
        ]}},
    }
    selection = explain_target_selection(report)
    assert selection["provider_records"] == 6
    assert selection["eligible"] == 1
    assert selection["selected"] == 1
    assert selection["lifecycle_not_finished"] == 1
    assert selection["missing_scores"] == 1
    assert selection["missing_competition_or_event"] == 1
    assert selection["invalid_kickoff"] == 1
    assert selection["outside_seven_day_window"] == 1


def test_durable_402_state_skips_statistics_before_any_request(tmp_path):
    report_path = tmp_path / "qualification.json"
    report_path.write_text(json.dumps({
        "generated_at_utc": "2026-12-16T00:00:00Z",
        "providers": {"datasportsapi": {"records": [_record()]}},
    }), encoding="utf-8")
    state_path = tmp_path / "state.jsonl"
    ProviderStateStore(state_path).set_state(
        "datasportsapi", "ENTITLEMENT_BLOCKED", reason="payment_required",
    )
    calls = []
    result = collect_fixture_statistics(
        report_path, tmp_path / "out", api_key="test-key",
        state_path=state_path, opener=lambda *a, **k: calls.append(1),
    )
    assert result["status"] == "SKIPPED_PROVIDER_STATE_BLOCKED"
    assert result["requests_attempted"] == 0
    assert calls == []


def test_provider_402_error_code_is_preserved(tmp_path, monkeypatch):
    monkeypatch.setenv("DATASPORTSAPI_API_KEY", "test-key")
    def opener(*args, **kwargs):
        raise HTTPError(
            "https://api.datasportsapi.com/v2/fixtures/summary",
            402, "Payment Required", {},
            BytesIO(b'{"error":{"code":"free_trial_ended","message":"trial over"}}'),
        )

    report = qualify_datasportsapi(
        tmp_path, [], opener=opener, request_cap=1,
        windows=[("recent", [date(2026, 12, 15)])],
    )
    assert report["stop_reason"] == "HTTP_402_PAYMENT_REQUIRED"
    assert report["responses"][0]["provider_error"]["error_code"] == "free_trial_ended"
    assert report["responses"][0]["provider_error"]["state"] == "ENTITLEMENT_BLOCKED"
