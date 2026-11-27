from __future__ import annotations

import json
from datetime import datetime, timezone
from email.message import Message
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

from openfooty.football_charts_fixture_probe import (
    _derive_kickoff_utc,
    probe_fixtures,
    render_markdown,
)

PERMISSIONS = {
    "discovery": True,
    "technical_evaluation": True,
    "quarantine_retention": True,
    "collection_retention": False,
    "canonical_ingestion": False,
    "analytics": False,
    "training": False,
    "evaluation": False,
    "prediction": False,
    "redistribution": False,
    "commercial_use": False,
}


def _controls(path: Path, *, enabled: bool) -> Path:
    payload = {
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "football-charts-free-api": {
                "enabled": enabled,
                "status": "QUARANTINE_ONLY",
                "rights_status": "PUBLIC_ACCESS_PROJECT_RULE_PRIVATE_RESEARCH_ONLY",
                "approved_use_scope": "Private research and quarantine only.",
                "activity_permissions": PERMISSIONS,
                "model_readiness": {"training": False, "prediction": False},
                "source_register": {
                    "public_access_evidence": ["https://www.football-charts.com/developers"]
                },
            }
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class FakeResponse:
    def __init__(self, payload: dict, *, status: int = 200, headers: dict | None = None):
        self.status = status
        self.headers = headers or {"Content-Type": "application/json", "ETag": '"test"'}
        self._body = json.dumps(payload).encode()

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


class FakeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def open(self, request, timeout=30):
        self.calls.append(request.full_url)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def _match(slug: str, *, match_date: str = "2026-11-27") -> dict:
    return {
        "slug": slug,
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "match_date": match_date,
        "time": "20:00",
        "status": "scheduled",
        "league": "Premier League",
        "country": "England",
        "model_predictions": {"home_win": 0.5, "draw": 0.25, "away_win": 0.25},
    }


def test_probe_counts_fixtures_but_never_uses_provider_probabilities(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    opener = FakeOpener(
        [
            FakeResponse({"count": 2, "matches": [_match("arsenal-chelsea"), _match("arsenal-chelsea")]}),
            FakeResponse({"count": 1, "matches": [_match("liverpool-everton")]}),
        ]
    )
    sleeps = []
    report = probe_fixtures(
        tmp_path / "out",
        run_id="test-run",
        leagues=(
            {"code": "premier", "target": "Premier League", "country": "England"},
            {"code": "cha", "target": "Championship", "country": "England"},
        ),
        now=datetime(2026, 11, 26, 6, 15, tzinfo=timezone.utc),
        opener=opener,
        sleep_fn=sleeps.append,
        source_controls_path=config,
    )
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    assert report["summary"]["total_fixtures"] == 3
    assert report["summary"]["fixtures_within_7_calendar_days"] == 3
    assert report["summary"]["duplicate_fixture_rows"] == 1
    assert report["summary"]["kickoff_utc_present_count"] == 0
    assert report["summary"]["kickoff_utc_missing_count"] == 3
    assert report["summary"]["model_predictions_present_count"] == 3
    assert report["qualification"]["provider_model_predictions_used"] is False
    assert report["qualification"]["timezone_verified"] is False
    assert len(opener.calls) == 2
    assert sleeps == [4]
    assert "home_win" not in json.dumps(report)
    assert (tmp_path / "out" / "raw" / "premier.json").exists()
    headers_path = tmp_path / "out" / "raw" / "premier.headers.json"
    assert headers_path.exists()
    headers = json.loads(headers_path.read_text(encoding="utf-8"))
    assert headers["http_status"] == 200
    assert "documented utc contract" in render_markdown(report).lower()


def test_rate_limit_stops_without_retry_or_further_requests(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    headers = Message()
    headers["Retry-After"] = "60"
    rate_limited = HTTPError(
        "https://api.football-charts.com/api/v1/leagues/cha/fixtures/",
        429,
        "Too Many Requests",
        headers,
        BytesIO(b'{"detail":"rate limited"}'),
    )
    opener = FakeOpener(
        [
            FakeResponse({"count": 1, "matches": [_match("arsenal-chelsea")]}),
            rate_limited,
            FakeResponse({"count": 1, "matches": [_match("not-requested")]}),
        ]
    )
    sleeps = []
    report = probe_fixtures(
        tmp_path / "out",
        leagues=(
            {"code": "premier", "target": "Premier League", "country": "England"},
            {"code": "cha", "target": "Championship", "country": "England"},
            {"code": "spain1", "target": "La Liga", "country": "Spain"},
        ),
        now=datetime(2026, 11, 26, 6, 15, tzinfo=timezone.utc),
        opener=opener,
        sleep_fn=sleeps.append,
        source_controls_path=config,
    )
    assert report["qualification"]["status"] == "RATE_LIMITED"
    assert report["source"]["requests_attempted"] == 2
    assert report["source"]["requests_succeeded"] == 1
    assert report["source"]["retry_count"] == 0
    assert report["summary"]["league_count_failed"] == 1
    assert report["summary"]["league_count_not_attempted"] == 1
    assert len(opener.calls) == 2
    assert sleeps == [4]
    assert report["source"]["stop_reason"] == "RATE_LIMITED"


def test_disabled_source_switch_prevents_all_network_requests(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=False)

    class NeverCalled:
        def open(self, request, timeout=30):
            raise AssertionError("network must not be called when source switch is off")

    report = probe_fixtures(
        tmp_path / "out",
        leagues=({"code": "premier", "target": "Premier League", "country": "England"},),
        opener=NeverCalled(),
        source_controls_path=config,
    )
    assert report["qualification"]["status"] == "SKIPPED_SOURCE_SWITCH_OFF"
    assert report["source"]["requests_attempted"] == 0
    assert report["summary"]["league_count_not_attempted"] == 1
    assert "SKIPPED_SOURCE_SWITCH_OFF" in render_markdown(report)


def test_invalid_json_stops_and_preserves_raw_response(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)

    class InvalidJsonResponse(FakeResponse):
        def __init__(self):
            super().__init__({})
            self._body = b"not-json"

    opener = FakeOpener([InvalidJsonResponse()])
    report = probe_fixtures(
        tmp_path / "out",
        leagues=({"code": "premier", "target": "Premier League", "country": "England"},),
        opener=opener,
        source_controls_path=config,
    )
    assert report["qualification"]["status"] == "PARTIAL"
    assert report["source"]["stop_reason"] == "INVALID_JSON"
    assert (tmp_path / "out" / "raw" / "premier.json").read_bytes() == b"not-json"


def test_fixture_volume_is_reported_without_a_minimum_threshold(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    opener = FakeOpener(
        [FakeResponse({"count": 1, "matches": [_match("arsenal-chelsea", match_date="2026-11-28")]})]
    )
    report = probe_fixtures(
        tmp_path / "out",
        leagues=({"code": "premier", "target": "Premier League", "country": "England"},),
        now=datetime(2026, 11, 26, 6, 15, tzinfo=timezone.utc),
        opener=opener,
        sleep_fn=lambda _: None,
        source_controls_path=config,
    )
    summary = report["summary"]
    assert summary["fixtures_within_7_calendar_days"] == 1
    assert summary["per_day_counts_next_7"]["2026-11-28"] == 1
    assert summary["peak_single_day_count"] == 1
    assert "fixture_volume_reference" not in summary
    markdown = render_markdown(report)
    assert "no minimum daily or weekly fixture count is required" in markdown
    assert "90-fixture" not in markdown



def test_documented_utc_contract_derives_kickoff_and_preserves_invalid_values() -> None:
    assert _derive_kickoff_utc("2026-11-28", "00:30") == "2026-11-28T00:30:00Z"
    assert _derive_kickoff_utc("2026-11-28", "23:59:45") == "2026-11-28T23:59:45Z"
    assert _derive_kickoff_utc("2026-11-28", "25:99") is None
    assert _derive_kickoff_utc("not-a-date", "12:00") is None
    assert _derive_kickoff_utc("2026-11-28", None) is None


def test_probe_reports_documented_utc_derivation_separately_from_native_field(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    valid = _match("utc-contract-valid", match_date="2026-11-28")
    invalid = _match("utc-contract-invalid", match_date="2026-11-28")
    invalid["time"] = "25:99"
    opener = FakeOpener([FakeResponse({"count": 2, "matches": [valid, invalid]})])
    report = probe_fixtures(
        tmp_path / "out",
        leagues=({"code": "premier", "target": "Premier League", "country": "England"},),
        now=datetime(2026, 11, 27, 6, 15, tzinfo=timezone.utc),
        opener=opener,
        sleep_fn=lambda _: None,
        source_controls_path=config,
    )
    assert report["summary"]["kickoff_utc_present_count"] == 0
    assert report["summary"]["kickoff_utc_derived_from_documented_contract_count"] == 1
    assert report["summary"]["kickoff_utc_derived_unavailable_count"] == 1
    league = report["league_results"]["premier"]
    assert league["timezone_contract"] == "DOCUMENTED_UTC"
    assert league["timezone_empirical_validation"] == "PENDING_CROSS_COMPETITION_CHECKS"
    assert report["qualification"]["timezone_contract_documented"] is True
    assert report["qualification"]["timezone_empirically_verified_for_all_rows"] is False
