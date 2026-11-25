import json
from datetime import datetime, timezone

import pytest

from openfooty.adapters.strikerapi import (
    CreditBudgetExceeded,
    CreditLedger,
    StrikerAPIClient,
    collect_qualification,
    normalize_game,
)


def _permissions():
    return {
        "discovery": True,
        "technical_evaluation": True,
        "quarantine_retention": True,
        "collection_retention": True,
        "canonical_ingestion": True,
        "analytics": True,
        "training": True,
        "evaluation": True,
        "prediction": True,
        "redistribution": False,
        "commercial_use": False,
    }


def _controls(path):
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "strikerapi": {
                "enabled": True,
                "status": "QUARANTINE_ONLY",
                "rights_status": "PUBLIC_ACCESS_PROJECT_RULE_PRIVATE_USE",
                "approved_use_scope": "Public-access private internal project use.",
                "source_register": {
                    "public_access_evidence": ["https://strikerapi.com/docs/atlas"]
                },
                "activity_permissions": _permissions(),
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }), encoding="utf-8")
    return path


def _game(game_id="g-1", status="scheduled", starts_at="2026-11-28T15:00:00Z"):
    return {
        "game_id": game_id,
        "season": 2026,
        "stage": "Regular Season",
        "date": "2026-11-28",
        "starts_at": starts_at,
        "status": status,
        "status_detail": "Scheduled",
        "home": {"team_id": "10", "name": "Home FC", "abbrev": "HOM", "score": None},
        "away": {"team_id": "20", "name": "Away FC", "abbrev": "AWY", "score": None},
        "result": None,
        "venue": "Test Ground",
    }


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.raw = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return self.raw


def test_normalize_preserves_provider_ids_ordered_teams_and_utc_kickoff():
    row = normalize_game(
        _game(),
        target_competition_id="eng-premier-league",
        competition_name="Premier League",
        provider_league="soccer",
        retrieved_at_utc="2026-11-25T12:00:00Z",
        source_url="https://mcp.strikerapi.com/v1/list_games",
        request_params={"league": "soccer"},
        payload_sha256="abc123",
    )
    assert row["source_game_id"] == "g-1"
    assert row["home_team_id"] == "10"
    assert row["away_team_id"] == "20"
    assert row["kickoff_utc"] == "2026-11-28T15:00:00Z"
    assert row["status"] == "scheduled"
    assert row["home_score"] is None
    assert row["payload_sha256"] == "abc123"


@pytest.mark.parametrize(
    ("starts_at", "flag"),
    [(None, "KICKOFF_MISSING"), ("2026-11-28T15:00:00", "KICKOFF_TIMEZONE_MISSING")],
)
def test_normalize_keeps_missing_kickoff_unknown(starts_at, flag):
    row = normalize_game(
        _game(starts_at=starts_at),
        target_competition_id="eng-premier-league",
        competition_name="Premier League",
        provider_league="soccer",
        retrieved_at_utc="2026-11-25T12:00:00Z",
        source_url="https://example.invalid",
        request_params={},
        payload_sha256="abc",
    )
    assert row["kickoff_utc"] is None
    assert flag in row["quality_flags"]


def test_credit_ledger_reserves_before_call_and_enforces_monthly_and_run_caps(tmp_path):
    ledger = CreditLedger(
        tmp_path / "credits.json",
        monthly_cap=4,
        run_cap=4,
        now=datetime(2026, 11, 25, tzinfo=timezone.utc),
    )
    ledger.reserve(2)
    assert ledger.summary()["monthly_reserved_credits"] == 2
    with pytest.raises(CreditBudgetExceeded, match="Monthly"):
        ledger.reserve(4)
    ledger2 = CreditLedger(
        tmp_path / "other-credits.json",
        monthly_cap=10,
        run_cap=2,
        now=datetime(2026, 11, 25, tzinfo=timezone.utc),
    )
    ledger2.reserve(2)
    with pytest.raises(CreditBudgetExceeded, match="Per-run"):
        ledger2.reserve(2)


def test_client_sends_api_key_and_reads_data_envelope(tmp_path):
    ledger = CreditLedger(tmp_path / "credits.json")
    seen = {}

    def opener(request, timeout):
        seen["key"] = request.get_header("X-api-key")
        seen["body"] = json.loads(request.data)
        seen["timeout"] = timeout
        return FakeResponse({"data": {"games": [], "count": 0}})

    client = StrikerAPIClient("test-secret", ledger, opener=opener)
    data, raw, url = client.post("list_games", {"league": "soccer"})
    assert data["games"] == []
    assert raw
    assert url.endswith("/list_games")
    assert seen["key"] == "test-secret"
    assert seen["body"]["league"] == "soccer"
    assert ledger.summary()["run_reserved_credits"] == 2


def test_collect_qualification_captures_raw_pages_and_stays_quarantine_only(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    ledger = CreditLedger(
        tmp_path / "credits.json",
        monthly_cap=500,
        run_cap=200,
        now=datetime(2026, 11, 25, tzinfo=timezone.utc),
    )

    def opener(request, timeout):
        params = json.loads(request.data)
        status = params["status"]
        game = (
            _game(f"{params['league']}-future")
            if status == "scheduled"
            else _game(f"{params['league']}-past", "final", "2026-11-20T15:00:00Z")
        )
        if status == "final":
            game["home"]["score"] = 2
            game["away"]["score"] = 1
            game["result"] = "H"
        return FakeResponse({"data": {"games": [game], "count": 1, "next_offset": None}})

    client = StrikerAPIClient("test-secret", ledger, opener=opener)
    result = collect_qualification(
        tmp_path / "out",
        api_key="test-secret",
        client=client,
        ledger=ledger,
        now=datetime(2026, 11, 25, 12, tzinfo=timezone.utc),
        control_path=controls,
    )
    report = json.loads((tmp_path / "out" / "strikerapi_qualification.json").read_text())
    assert result["request_count"] == 24
    assert result["credits_reserved"] == 48
    assert report["upcoming_fixture_count"] == 12
    assert report["completed_result_count"] == 12
    assert report["canonical_ingestion"] is False
    assert report["training_use"] is False
    assert report["prediction_use"] is False
    assert len(list((tmp_path / "out" / "raw").glob("*.json"))) == 24
    assert report["fixtures"][0]["source_game_id"] in {"soccer-past", "soccer-future"}


def test_collect_requires_enabled_source_switch(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    payload = json.loads(controls.read_text())
    payload["sources"]["strikerapi"]["enabled"] = False
    controls.write_text(json.dumps(payload))
    ledger = CreditLedger(tmp_path / "credits.json")
    called = False

    def opener(*_args, **_kwargs):
        nonlocal called
        called = True
        return FakeResponse({"data": {"games": []}})

    client = StrikerAPIClient("test-secret", ledger, opener=opener)
    with pytest.raises(Exception, match="switch is OFF"):
        collect_qualification(
            tmp_path / "out",
            api_key="test-secret",
            client=client,
            ledger=ledger,
            now=datetime(2026, 11, 25, tzinfo=timezone.utc),
            control_path=controls,
        )
    assert called is False
    assert ledger.summary()["run_reserved_credits"] == 0
