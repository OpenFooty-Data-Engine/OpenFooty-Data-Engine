"""Tests for the daily team-news archive (mocked API)."""
from __future__ import annotations

import hashlib
import json
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

import pytest

from openfooty.adapters.api_football import (
    APIFootballClient,
    APIFootballRateLimitError,
)

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from archive_team_news import (  # noqa: E402
    SCHEMA_VERSION,
    build_archive,
    load_leagues,
    run_archive,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "team_news_leagues.json"
QUOTA_HEADERS = {
    "x-ratelimit-requests-limit": "100",
    "x-ratelimit-requests-remaining": "88",
    "X-RateLimit-Limit": "10",
    "X-RateLimit-Remaining": "9",
}
STATUS_PAYLOAD = {
    "errors": [],
    "response": {
        "subscription": {"plan": "Free", "active": True},
        "requests": {"current": 0, "limit_day": 100},
    },
}


class FakeResponse:
    def __init__(self, payload, headers=None, status=200):
        self.status = status
        self.headers = headers or {}
        self.body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None


def enabled_source_controls(tmp_path: Path) -> Path:
    payload = json.loads((ROOT / "config" / "source_controls.json").read_text(encoding="utf-8"))
    payload["sources"]["api-football"]["enabled"] = True
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def make_client(tmp_path: Path, *, fail_fixtures: bool = False) -> APIFootballClient:
    def opener(request, **_):
        url = request.full_url
        if "/status" in url:
            return FakeResponse(STATUS_PAYLOAD, QUOTA_HEADERS)
        if "/fixtures" in url:
            if fail_fixtures:
                raise HTTPError(url, 429, "Too Many Requests", {}, BytesIO(b""))
            return FakeResponse({"response": [{"fixture": {"id": 11}}], "paging": {}})
        if "/injuries" in url:
            return FakeResponse({"response": [{"player": {"id": 9}}], "paging": {}})
        raise AssertionError(f"unexpected endpoint: {url}")

    return APIFootballClient(
        "test-secret",
        opener=opener,
        request_gap_seconds=6.2,
        sleep_fn=lambda _delay: None,
        source_controls_path=enabled_source_controls(tmp_path),
        max_requests_per_run=6,
    )


def test_config_lists_leagues():
    leagues = load_leagues(CONFIG)
    assert len(leagues) == 3
    assert all(row["provider_league_id"] > 0 for row in leagues)


def test_run_writes_an_immutable_hashed_snapshot(tmp_path):
    out = tmp_path / "out"
    target = run_archive(
        client=make_client(tmp_path),
        leagues=load_leagues(CONFIG),
        output_dir=out,
        archive_date="2026-12-14",
        window_days=7,
        max_requests=6,
        retrieved_at_utc="2026-12-14T00:00:00Z",
    )
    assert target == out / "2026-12-14.json"
    archive = json.loads(target.read_text(encoding="utf-8"))
    assert archive["schema_version"] == SCHEMA_VERSION
    assert archive["retrieved_at_utc"] == "2026-12-14T00:00:00Z"
    assert archive["window"] == {"from": "2026-12-14", "to": "2026-12-21"}
    assert len(archive["fixtures"]) == 3
    assert len(archive["injuries"]) == 3
    stored = archive["sha256"]
    body = {key: value for key, value in archive.items() if key != "sha256"}
    recomputed = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    assert stored == recomputed
    with pytest.raises(FileExistsError):
        run_archive(
            client=make_client(tmp_path),
            leagues=load_leagues(CONFIG),
            output_dir=out,
            archive_date="2026-12-14",
            max_requests=6,
            retrieved_at_utc="2026-12-14T00:00:00Z",
        )


def test_run_aborts_on_provider_error_without_writing(tmp_path):
    out = tmp_path / "out"
    with pytest.raises(APIFootballRateLimitError):
        run_archive(
            client=make_client(tmp_path, fail_fixtures=True),
            leagues=load_leagues(CONFIG),
            output_dir=out,
            archive_date="2026-12-14",
            max_requests=6,
        )
    assert not out.exists() or not any(out.iterdir())


def test_run_refuses_more_leagues_than_the_request_cap(tmp_path):
    with pytest.raises(ValueError, match="requests"):
        run_archive(
            client=make_client(tmp_path),
            leagues=load_leagues(CONFIG),
            output_dir=tmp_path / "out",
            archive_date="2026-12-14",
            max_requests=2,
        )


def test_build_archive_summarises_each_league():
    class FakeClient:
        def fixtures_for_league(self, league_id, season, from_date, to_date):
            return [{"fixture": {"id": league_id}}]

        def injuries_for_league(self, league_id, season):
            return [{"player": {"id": league_id}}, {"player": {"id": league_id}}]

    archive = build_archive(
        FakeClient(),
        [{"provider_league_id": 39, "season": 2026, "name": "Premier League"}],
        retrieved_at_utc="2026-12-14T00:00:00Z",
        window_from="2026-12-14",
        window_to="2026-12-21",
    )
    assert archive["leagues"][0]["fixture_count"] == 1
    assert archive["leagues"][0]["injury_count"] == 2
    assert archive["sha256"]
