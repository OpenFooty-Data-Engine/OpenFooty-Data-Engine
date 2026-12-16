from __future__ import annotations

import base64
import hashlib
import json
import tomllib
from pathlib import Path
from io import BytesIO
from urllib.error import HTTPError

import pytest

from scripts import qualify_api_trials
from openfooty.provider_policy import ProviderPolicyBlocked, require_collection_allowed

from openfooty.provider_api_trials import (
    APIFootballClient,
    APINinjasClient,
    ProviderAPIError,
    RequestBudget,
)


@pytest.fixture(autouse=True)
def _allow_api_ninjas_for_adapter_tests(monkeypatch, tmp_path):
    policy = tmp_path / "provider_policy.json"
    policy.write_text(json.dumps({
        "schema_version": "provider-policy-v1",
        "providers": {
            "api_ninjas": {"collection_enabled": True, "state": "READY"},
        },
    }), encoding="utf-8")
    monkeypatch.setattr("openfooty.provider_policy.DEFAULT_PATH", policy)

    controls = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json")
        .read_text(encoding="utf-8")
    )
    api_ninjas = controls["sources"]["api-ninjas"]
    api_ninjas["enabled"] = True
    api_ninjas["status"] = "COLLECTION_APPROVED"
    api_ninjas["activity_permissions"]["collection_retention"] = True
    api_ninjas["excluded_operations"] = []
    controls_path = tmp_path / "source_controls.json"
    controls_path.write_text(json.dumps(controls), encoding="utf-8")
    monkeypatch.setattr("openfooty.source_control.CONFIG_PATH", controls_path)


def test_api_ninjas_is_blocked_by_the_committed_policy():
    with pytest.raises(ProviderPolicyBlocked) as error:
        require_collection_allowed(
            "api-ninjas",
            path=Path(__file__).resolve().parents[1] / "config" / "provider_policy.json",
        )
    assert error.value.status == "DISABLED_BY_POLICY"


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.body = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


def test_api_ninjas_uses_documented_header_and_endpoint():
    seen = {}

    def opener(request, timeout):
        seen["url"] = request.full_url
        seen["headers"] = request.headers
        seen["timeout"] = timeout
        return FakeResponse([{"game_id": "epl-20261127-ars-che"}])

    client = APINinjasClient(
        api_key="test-key",
        budget=RequestBudget(2),
        opener=opener,
    )
    result = client.matches(league="epl", season=2026)

    assert result[0]["game_id"] == "epl-20261127-ars-che"
    assert seen["url"].endswith("/soccermatches?league=epl&season=2026")
    assert seen["headers"]["X-api-key"] == "test-key"
    raw = base64.b64decode(client.evidence[0].response_body_base64)
    assert hashlib.sha256(raw).hexdigest() == client.evidence[0].response_sha256
    assert len(raw) == client.evidence[0].response_bytes
    assert client.evidence[0].remaining_budget == 1


def test_api_football_uses_v3_header_and_response_envelope():
    seen = {}

    def opener(request, timeout):
        seen["url"] = request.full_url
        seen["headers"] = request.headers
        return FakeResponse({"response": [{"league": {"id": 39}}], "errors": []})

    client = APIFootballClient(
        api_key="test-key",
        budget=RequestBudget(2),
        opener=opener,
    )
    result = client.leagues(season=2026)

    assert result["response"][0]["league"]["id"] == 39
    assert seen["url"].endswith("/leagues?season=2026")
    assert seen["headers"]["X-apisports-key"] == "test-key"


def test_budget_stops_before_extra_request():
    client = APINinjasClient(
        api_key="test-key",
        budget=RequestBudget(1),
        opener=lambda request, timeout: FakeResponse([]),
    )
    client.matches(league="epl")
    with pytest.raises(ProviderAPIError, match="budget exhausted"):
        client.matches(league="epl")


def test_http_429_is_not_retried():
    calls = 0

    def opener(request, timeout):
        nonlocal calls
        calls += 1
        raise HTTPError(request.full_url, 429, "Too Many Requests", {}, BytesIO(b"slow down"))

    client = APIFootballClient(
        api_key="test-key",
        budget=RequestBudget(5),
        opener=opener,
    )
    with pytest.raises(ProviderAPIError, match="without retry") as error:
        client.fixtures(league=39, season=2026)
    assert error.value.status_code == 429
    assert calls == 1


def test_missing_key_fails_before_network():
    with pytest.raises(ProviderAPIError, match="API key is missing"):
        APIFootballClient(api_key="", budget=RequestBudget(1))

def test_api_ninjas_error_payload_is_not_treated_as_empty_success():
    client = APINinjasClient(
        api_key="test-key",
        budget=RequestBudget(1),
        opener=lambda request, timeout: FakeResponse({"error": "invalid league"}),
    )
    with pytest.raises(ProviderAPIError, match="invalid league"):
        client.matches(league="not-a-league")

def test_api_football_status_endpoint():
    seen = {}

    def opener(request, timeout):
        seen["url"] = request.full_url
        return FakeResponse({
            "response": {
                "subscription": {"plan": "Free", "active": True},
                "requests": {"current": 4, "limit_day": 100},
            },
            "errors": [],
        })

    client = APIFootballClient(api_key="test-key", budget=RequestBudget(1), opener=opener)
    result = client.status()

    assert seen["url"].endswith("/status")
    assert result["response"]["subscription"]["plan"] == "Free"

def test_api_football_rate_limit_payload_stops_as_429():
    client = APIFootballClient(
        api_key="test-key",
        budget=RequestBudget(2),
        opener=lambda request, timeout: FakeResponse({
            "response": [],
            "errors": {"rateLimit": "Too many requests"},
        }),
    )
    with pytest.raises(ProviderAPIError) as error:
        client.leagues(season=2024)
    assert error.value.status_code == 429



def test_api_ninjas_multidate_probe_tracks_duplicate_ids_and_utc_kickoffs(monkeypatch):
    monkeypatch.setenv("API_NINJAS_API_KEY", "test-key")

    class FakeClient:
        TARGET_COMPETITIONS = ("epl",)
        DOCUMENTED_FREE_COMPETITIONS = ("epl",)

        def __init__(self, *, api_key, budget, timeout):
            self.requests_attempted = 0
            self.evidence = []
            self.budget = budget

        def matches(self, *, league, date):
            self.requests_attempted += 1
            return [{
                "game_id": "epl-20261128-ars-che",
                "league": "epl",
                "date": date,
                "start_time": "2026-11-28T15:00:00Z",
                "status": "scheduled",
                "home_team": {"team_id": "soccer-arsenal", "name": "Arsenal"},
                "away_team": {"team_id": "soccer-chelsea", "name": "Chelsea"},
            }]

    monkeypatch.setattr(qualify_api_trials, "APINinjasClient", FakeClient)
    result = qualify_api_trials._api_ninjas_probe(["2026-11-28", "2026-11-29"])

    assert result["status"] == "completed"
    assert result["requests_attempted"] == 2
    assert result["observation_count"] == 2
    assert result["unique_provider_fixture_ids"] == 1
    assert result["duplicate_provider_fixture_ids_across_queries"] == [
        "epl-20261128-ars-che"
    ]
    assert result["qualification_checks"]["missing_or_non_utc_kickoffs"] == 0
    assert result["qualification_checks"]["missing_home_or_away_team_ids"] == 0



def test_api_ninjas_rate_limit_marks_date_partial_and_stops(monkeypatch):
    monkeypatch.setenv("API_NINJAS_API_KEY", "test-key")

    class FakeClient:
        TARGET_COMPETITIONS = ("epl", "laliga")
        DOCUMENTED_FREE_COMPETITIONS = ("epl",)

        def __init__(self, *, api_key, budget, timeout):
            self.requests_attempted = 0
            self.evidence = []
            self.budget = budget

        def matches(self, *, league, date):
            self.requests_attempted += 1
            if league == "laliga":
                raise ProviderAPIError("api_ninjas", "rate limited", status_code=429)
            return []

    monkeypatch.setattr(qualify_api_trials, "APINinjasClient", FakeClient)
    result = qualify_api_trials._api_ninjas_probe(["2026-11-28", "2026-11-29"])

    assert result["status"] == "rate_limited"
    assert result["requests_attempted"] == 2
    assert result["dates_attempted"] == ["2026-11-28"]
    assert result["dates_completed"] == []


def test_api_ninjas_project_target_competition_codes_match_registry_scope():
    registry_path = Path(__file__).parents[1] / "config" / "target_competitions.toml"
    registry = tomllib.loads(registry_path.read_text(encoding="utf-8"))
    registry_ids = {item["competition_id"] for item in registry["competitions"]}
    mapping = APINinjasClient.PROJECT_COMPETITION_CODES
    codes = APINinjasClient.PROJECT_TARGET_COMPETITIONS

    assert len(registry_ids) == registry["target_count"] == 20
    assert set(mapping) == registry_ids
    assert len(codes) == len(set(codes)) == 20
    assert "mls" not in codes
    assert set(codes).issubset(set(APINinjasClient.TARGET_COMPETITIONS))


def test_api_ninjas_probe_rejects_explicit_empty_competition_scope(monkeypatch):
    monkeypatch.setenv("API_NINJAS_API_KEY", "test-key")
    with pytest.raises(ValueError, match="non-empty unique sequence"):
        qualify_api_trials._api_ninjas_probe(
            ["2026-11-28"], competition_codes=[]
        )


def test_api_ninjas_probe_accepts_explicit_project_competition_codes(monkeypatch):
    monkeypatch.setenv("API_NINJAS_API_KEY", "test-key")
    seen = []

    class FakeClient:
        TARGET_COMPETITIONS = ("epl", "laliga")
        DOCUMENTED_FREE_COMPETITIONS = ("epl",)

        def __init__(self, *, api_key, budget, timeout):
            self.requests_attempted = 0
            self.evidence = []
            self.budget = budget

        def matches(self, *, league, date):
            seen.append((league, date))
            self.requests_attempted += 1
            return []

    monkeypatch.setattr(qualify_api_trials, "APINinjasClient", FakeClient)
    result = qualify_api_trials._api_ninjas_probe(
        ["2026-11-28"], competition_codes=("epl", "laliga")
    )
    assert result["competitions_requested_per_date"] == 2
    assert result["competition_codes_requested"] == ["epl", "laliga"]
    assert seen == [("epl", "2026-11-28"), ("laliga", "2026-11-28")]


def test_api_ninjas_probe_preserves_rows_without_fixture_ids(monkeypatch):
    monkeypatch.setenv("API_NINJAS_API_KEY", "test-key")
    source_row = {
        "league": "epl",
        "date": "2026-11-28",
        "start_time": "2026-11-28T15:00:00Z",
        "status": "scheduled",
        "home_team": {"name": "Arsenal"},
        "away_team": {"name": "Chelsea"},
    }

    class FakeClient:
        TARGET_COMPETITIONS = ("epl",)
        DOCUMENTED_FREE_COMPETITIONS = ("epl",)

        def __init__(self, *, api_key, budget, timeout):
            self.requests_attempted = 0
            self.evidence = []
            self.budget = budget

        def matches(self, *, league, date):
            self.requests_attempted += 1
            return [source_row]

    monkeypatch.setattr(qualify_api_trials, "APINinjasClient", FakeClient)
    result = qualify_api_trials._api_ninjas_probe(["2026-11-28"])

    assert result["observation_count"] == 1
    assert result["unique_provider_fixture_ids"] == 0
    assert result["observations"][0]["game_id"] is None
    assert result["observations"][0]["identity_status"] == "missing_provider_fixture_id"
    assert result["observations"][0]["raw_provider_row"] == source_row


def test_http_error_evidence_preserves_verifiable_raw_body():
    body = b'{"error":"rate limited"}'

    def opener(request, timeout):
        raise HTTPError(request.full_url, 429, "Too Many Requests", {}, BytesIO(body))

    client = APINinjasClient(api_key="test-key", budget=RequestBudget(1), opener=opener)
    with pytest.raises(ProviderAPIError):
        client.matches(league="epl")

    evidence = client.evidence[0]
    raw = base64.b64decode(evidence.response_body_base64)
    assert raw == body
    assert hashlib.sha256(raw).hexdigest() == evidence.response_sha256
    assert len(raw) == evidence.response_bytes


def test_api_ninjas_probe_reports_original_date_and_fixture_id_date_tokens(monkeypatch):
    monkeypatch.setenv("API_NINJAS_API_KEY", "test-key")

    class FakeClient:
        TARGET_COMPETITIONS = ("laliga",)
        DOCUMENTED_FREE_COMPETITIONS = ("laliga",)

        def __init__(self, *, api_key, budget, timeout):
            self.requests_attempted = 0
            self.evidence = []
            self.budget = budget

        def matches(self, *, league, date):
            self.requests_attempted += 1
            return [{
                "game_id": "laliga-20270207-rma-rso",
                "league": "laliga",
                "date": date,
                "original_date": "2027-02-07",
                "start_time": "2026-12-02T18:00:00Z",
                "status": "scheduled",
                "home_team": {"team_id": "soccer-real-sociedad", "name": "Real Sociedad"},
                "away_team": {"team_id": "soccer-real-madrid", "name": "Real Madrid"},
            }]

    monkeypatch.setattr(qualify_api_trials, "APINinjasClient", FakeClient)
    result = qualify_api_trials._api_ninjas_probe(["2026-12-02"])

    assert result["qualification_checks"]["date_mismatches"] == 0
    assert result["original_date_difference_count"] == 1
    assert result["original_date_differences"][0]["original_date"] == "2027-02-07"
    assert result["fixture_id_date_tokens"] == [{
        "game_id": "laliga-20270207-rma-rso",
        "game_id_date_token": "2027-02-07",
        "provider_date": "2026-12-02",
        "queried_date": "2026-12-02",
        "original_date": "2027-02-07",
        "token_matches_provider_date": False,
        "token_matches_queried_date": False,
        "token_matches_original_date": True,
    }]
