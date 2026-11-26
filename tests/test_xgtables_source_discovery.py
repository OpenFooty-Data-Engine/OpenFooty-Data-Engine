from __future__ import annotations

import json
from datetime import datetime, timezone
from email.message import Message
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

from openfooty.xgtables_source_discovery import (
    EXPECTED_HISTORICAL_FILES,
    HISTORICAL_LEAGUES,
    discover,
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
            "xgtables-public-data": {
                "enabled": enabled,
                "status": "QUARANTINE_ONLY",
                "rights_status": "PUBLIC_ACCESS_PROJECT_RULE_PRIVATE_RESEARCH_ONLY_LICENSE_UNSPECIFIED",
                "approved_use_scope": "Private research and quarantine only.",
                "activity_permissions": PERMISSIONS,
                "model_readiness": {"training": False, "prediction": False},
                "source_register": {
                    "public_access_evidence": ["https://www.xgtables.io/understat-data/"]
                },
            }
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class FakeResponse:
    def __init__(self, body: bytes, *, status: int = 200, url: str = "https://www.xgtables.io/test", headers=None):
        self.status = status
        self.headers = headers or {"Content-Type": "application/json", "ETag": '"fixture"'}
        self._body = body
        self._url = url

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def geturl(self) -> str:
        return self._url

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


def _pages():
    from openfooty.xgtables_source_discovery import BASE_URL

    return (
        {"id": "understat_data", "url": f"{BASE_URL}/understat-data/", "kind": "html"},
        {"id": "history_index", "url": f"{BASE_URL}/history/index.json", "kind": "json"},
        {"id": "data_index", "url": f"{BASE_URL}/data/", "kind": "html"},
        {"id": "sources", "url": f"{BASE_URL}/sources/", "kind": "html"},
    )


def test_discovery_finds_historical_files_and_current_season_pages(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    understat_html = b"""
    <html><body>
      <p>45 seasons, 16,111 matches, 16,110 shot maps and 405,363 shots.</p>
      <p>No scraper, account or API key needed.</p>
      <a href="/history/epl/2025-26/">Premier League 2025/26</a>
    </body></html>
    """
    index = {
        slug: {
            "2025": [
                f"/history/{slug}/2025/{filename}"
                for filename in EXPECTED_HISTORICAL_FILES
            ]
        }
        for slug in HISTORICAL_LEAGUES
    }
    data_html = b"""
    <html><body>
      <a href="/data/epl/2026/">Premier League</a>
      <a href="/data/ucl/2026/">Champions League</a>
      <a href="/downloads/epl-fixtures.csv">Fixtures CSV</a>
      <a href="/current/index.json">Current season JSON directory</a>
      <a href="/dictionary/">Data dictionary</a>
      <p>Fixtures include results and scheduled matches.</p>
    </body></html>
    """
    sources_html = b"""
    <html><body>
      <p>2026/27 Data provided by Sportmonks.</p>
      <p>Shot locations from FotMob. Opta is the upstream data provider. Every xG figure is a Sportmonks total.</p>
      <p>Match odds from SteamWatch.</p>
      <p>Historical xG and shot locations from Understat. The archive uses a different xG model from the current season.</p>
      <p>Last dataset update 24 November 2026 at 23:18 GMT</p>
    </body></html>
    """
    opener = FakeOpener(
        [
            FakeResponse(understat_html, url="https://www.xgtables.io/understat-data/"),
            FakeResponse(json.dumps(index).encode(), url="https://www.xgtables.io/history/index.json"),
            FakeResponse(data_html, url="https://www.xgtables.io/data/"),
            FakeResponse(sources_html, url="https://www.xgtables.io/sources/"),
        ]
    )
    sleeps = []
    report = discover(
        tmp_path / "out",
        run_id="test-run",
        now=datetime(2026, 11, 26, 5, 0, tzinfo=timezone.utc),
        opener=opener,
        sleep_fn=sleeps.append,
        source_controls_path=config,
        pages=_pages(),
    )
    assert report["qualification"]["status"] == "DISCOVERY_COMPLETE"
    assert report["source"]["requests_attempted"] == 4
    assert report["source"]["requests_succeeded"] == 4
    assert len(opener.calls) == 4
    assert sleeps == [2, 2, 2]
    assert report["historical_archive"]["historical_file_path_count"] == 25
    assert report["historical_archive"]["five_file_sets_complete"] is True
    assert len(report["historical_archive"]["target_2025_26_files"]) == 25
    assert set(report["current_season"]["current_data_pages"][i]["league_slug"] for i in range(2)) == {"epl", "ucl"}
    assert report["current_season"]["current_json_directory_url"] == "https://www.xgtables.io/current/index.json"
    assert report["current_season"]["data_dictionary_url"] == "https://www.xgtables.io/dictionary/"
    assert report["current_season"]["source_claims"]["xg_source"] == "Sportmonks"
    assert report["current_season"]["source_claims"]["odds_source"] == "SteamWatch (excluded)"
    assert report["qualification"]["data_downloaded"] is False
    assert (tmp_path / "out" / "raw" / "history_index.json").exists()
    assert "DISCOVERY_COMPLETE" in render_markdown(report)


def test_nested_filename_only_index_entries_are_resolved(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    pages = _pages()
    index = {
        "epl": {"2025": ["fixtures.csv", "shots.csv"]},
        "la-liga": {"2025": ["fixtures.csv"]},
    }
    responses = [
        FakeResponse(b"<p>Understat archive</p>", url=pages[0]["url"]),
        FakeResponse(json.dumps(index).encode(), url=pages[1]["url"]),
    ]
    # The probe stops after these two custom pages; it still records the partial index inventory.
    report = discover(
        tmp_path / "out",
        leagues if False else None,
        now=datetime(2026, 11, 26, tzinfo=timezone.utc),
        opener=FakeOpener(responses),
        source_controls_path=config,
        pages=pages[:2],
    )
    assert report["historical_archive"]["historical_file_path_count"] == 3
    assert report["historical_archive"]["files_by_league_2025_26"]["Premier League"] == ["fixtures.csv", "shots.csv"]


def test_source_switch_off_prevents_all_network_requests(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=False)

    class NeverCalled:
        def open(self, request, timeout=30):
            raise AssertionError("network must not be called while source switch is off")

    report = discover(
        tmp_path / "out",
        opener=NeverCalled(),
        source_controls_path=config,
        pages=_pages(),
    )
    assert report["qualification"]["status"] == "SKIPPED_SOURCE_SWITCH_OFF"
    assert report["source"]["requests_attempted"] == 0
    assert "SKIPPED_SOURCE_SWITCH_OFF" in render_markdown(report)


def test_access_denial_stops_without_retry_or_bypass(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    headers = Message()
    denied = HTTPError(
        "https://www.xgtables.io/understat-data/",
        403,
        "Forbidden",
        headers,
        BytesIO(b"forbidden"),
    )
    opener = FakeOpener([denied, FakeResponse(b"should-not-fetch")])
    report = discover(
        tmp_path / "out",
        opener=opener,
        source_controls_path=config,
        pages=_pages(),
    )
    assert report["qualification"]["status"] == "PARTIAL"
    assert report["source"]["requests_attempted"] == 1
    assert report["source"]["retry_count"] == 0
    assert report["source"]["stop_reason"] == "ACCESS_RESTRICTED"
    assert len(opener.calls) == 1


def test_invalid_history_index_is_reported_and_stops(tmp_path: Path) -> None:
    config = _controls(tmp_path / "source_controls.json", enabled=True)
    pages = _pages()
    opener = FakeOpener(
        [
            FakeResponse(b"<p>Understat archive</p>", url=pages[0]["url"]),
            FakeResponse(b"not-json", url=pages[1]["url"]),
        ]
    )
    report = discover(
        tmp_path / "out",
        opener=opener,
        source_controls_path=config,
        pages=pages,
    )
    assert report["qualification"]["status"] == "PARTIAL"
    assert report["source"]["stop_reason"] == "INVALID_JSON"
    assert report["source"]["retry_count"] == 0
