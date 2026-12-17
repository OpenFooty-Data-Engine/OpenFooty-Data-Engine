from __future__ import annotations

import json
import tomllib
from io import BytesIO
from pathlib import Path

import pytest

from openfooty.evidence_discovery import EvidenceDiscovery, _discovered_order, discover_queue_paths
from openfooty.evidence_sources import EvidenceSource, EvidenceSourceError, load_evidence_sources


class _Response:
    def __init__(self, url: str, body: bytes, content_type: str = "text/html"):
        self.status = 200
        self._url = url
        self._body = BytesIO(body)
        self.headers = {"Content-Type": content_type}

    def read(self, size: int = -1) -> bytes:
        return self._body.read(size)

    def geturl(self) -> str:
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def _opener(pages: dict[str, str]):
    def open_request(request, timeout=20):
        url = request.full_url
        if url not in pages:
            raise OSError(f"not found: {url}")
        content_type = "application/xml" if url.endswith(".xml") else "text/html"
        return _Response(url, pages[url].encode("utf-8"), content_type)
    return open_request


def _source() -> EvidenceSource:
    return EvidenceSource(
        source_id="premierleague",
        name="Premier League",
        category="competition",
        hosts=("www.premierleague.com",),
        base_url="https://www.premierleague.com",
        trusted_fields=("fixtures", "results", "kickoff", "venue", "round", "status"),
        authority=1.0,
        independence_group="premierleague",
        sitemap_urls=("https://www.premierleague.com/sitemap.xml",),
        robots_url="https://www.premierleague.com/robots.txt",
        request_budget=5,
    )


def _item() -> dict:
    return {
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue",
        "state": "MISSING",
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "kickoff_date": "2026-12-20",
        "observations": [],
    }


def test_discovered_queue_keeps_critical_fields_ahead_of_optional_evidence():
    today = "2026-12-13"
    optional_with_evidence = {
        "dataset": "fixtures", "entity_key": "f1", "field_name": "round",
        "state": "CONFLICTING", "kickoff_date": "2026-12-20",
        "evidence": [{"quote": "Matchday 14"}],
    }
    critical_without_evidence = {
        "dataset": "fixtures", "entity_key": "f2", "field_name": "kickoff_time_local",
        "state": "MISSING", "kickoff_date": "2026-12-20", "evidence": [],
    }
    ordered = sorted(
        [optional_with_evidence, critical_without_evidence],
        key=lambda item: _discovered_order(item, today),
    )
    assert ordered[0] is critical_without_evidence

    critical_with_evidence = {
        "dataset": "fixtures", "entity_key": "f3", "field_name": "kickoff_time_local",
        "state": "MISSING", "kickoff_date": "2026-12-20",
        "evidence": [{"quote": "Kick-off: 15:00"}],
    }
    ordered = sorted(
        [critical_without_evidence, critical_with_evidence],
        key=lambda item: _discovered_order(item, today),
    )
    assert ordered[0] is critical_with_evidence


def test_discovery_finds_a_registered_page_and_extracts_quotable_evidence(tmp_path):
    match_url = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    pages = {
        "https://www.premierleague.com/sitemap.xml": (
            f"<urlset><url><loc>{match_url}</loc></url></urlset>"
        ),
        match_url: (
            "<html><body><h1>Arsenal v Chelsea</h1>"
            "<p>Kick-off: 17:30 UTC</p><p>Venue: Emirates Stadium</p>"
            "</body></html>"
        ),
    }
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener(pages), robots_checker=lambda _url, _agent: True,
    )
    item = discovery.discover_item(_item())
    assert item["evidence_status"] == "FOUND"
    assert item["evidence"]
    assert any("Emirates Stadium" in row["quote"] for row in item["evidence"])
    row = item["evidence"][0]
    assert row["url"] == match_url
    assert row["source_id"] == "premierleague"
    assert row["content_sha256"]
    assert row["raw_evidence_path"]


def test_discovery_records_failures_instead_of_silently_dropping_a_source(tmp_path):
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener({}), robots_checker=lambda _url, _agent: True,
    )
    item = discovery.discover_item(_item())
    assert item["evidence_status"] == "NONE"
    assert item["evidence_failures"]


def test_discovered_queue_is_content_addressed(tmp_path):
    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [_item()],
    }
    queue_path = tmp_path / "queue.json"
    queue_path.write_text(json.dumps(queue), encoding="utf-8")
    sources_path = tmp_path / "sources.json"
    sources_path.write_text(json.dumps({
        "schema_version": "evidence-sources-v1",
        "sources": [{
            "source_id": "premierleague",
            "name": "Premier League",
            "category": "competition",
            "hosts": ["www.premierleague.com"],
            "base_url": "https://www.premierleague.com",
            "trusted_fields": ["fixtures", "venue", "kickoff"],
            "authority": 1.0,
            "independence_group": "premierleague",
        }],
    }), encoding="utf-8")
    result = discover_queue_paths(
        queue_path,
        sources_path=sources_path,
        output_dir=tmp_path / "out",
        opener=_opener({}),
        robots_checker=lambda _url, _agent: True,
    )
    path = tmp_path / "out" / f"completion_queue_evidence_{result['queue_sha256'][:16]}.json"
    assert path.exists()
    assert result["discovery"]["summary"]["items"] == 1


def test_registry_rejects_unregistered_url_hosts(tmp_path):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps({
        "schema_version": "evidence-sources-v1",
        "sources": [{
            "source_id": "bad",
            "name": "Bad",
            "category": "competition",
            "hosts": ["www.example.com"],
            "base_url": "https://www.example.com",
            "sitemap_urls": ["https://evil.example/sitemap.xml"],
            "trusted_fields": ["fixtures"],
            "authority": 1.0,
            "independence_group": "bad",
        }],
    }), encoding="utf-8")
    with pytest.raises(EvidenceSourceError):
        load_evidence_sources(path)


def test_discovered_evidence_can_back_an_engine_candidate(tmp_path):
    from openfooty.completion_evidence import validate_candidate

    match_url = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    pages = {
        "https://www.premierleague.com/sitemap.xml": (
            f"<urlset><url><loc>{match_url}</loc></url></urlset>"
        ),
        match_url: "<html><body><p>Venue: Emirates Stadium is the home ground for this fixture.</p></body></html>",
    }
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener(pages), robots_checker=lambda _url, _agent: True,
    )
    item = discovery.discover_item(_item())
    evidence = next(row for row in item["evidence"] if "Emirates Stadium" in row["quote"])
    candidate = {
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue",
        "proposed_value": "Emirates Stadium",
        "source_url": evidence["url"],
        "retrieved_at_utc": evidence["retrieved_at_utc"],
        "quoted_evidence": evidence["quote"],
        "confidence": 0.9,
        "model_id": "gemini-3.5-flash-lite",
        "prompt_sha256": "a" * 64,
        "response_sha256": "b" * 64,
    }
    result = validate_candidate(candidate)
    assert result.outcome == "ACCEPT", result.reasons


def test_discovery_reads_nested_fixture_context(tmp_path):
    match_url = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    pages = {
        "https://www.premierleague.com/sitemap.xml": (
            f"<urlset><url><loc>{match_url}</loc></url></urlset>"
        ),
        match_url: (
            "<html><body><p>Arsenal host Chelsea on 2026-12-20. "
            "Kick-off is 15:00 local time.</p></body></html>"
        ),
    }
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener(pages), robots_checker=lambda _url, _agent: True,
    )
    item = _item()
    item["entity"] = {
        "home_team": "Arsenal", "away_team": "Chelsea",
        "kickoff_date": "2026-12-20",
    }
    enriched = discovery.discover_item(item)
    assert enriched["evidence"]
    assert any("Arsenal" in row["quote"] for row in enriched["evidence"])


def test_discovery_skips_sitemap_pages_with_a_different_fixture_date(tmp_path):
    old_url = "https://www.premierleague.com/match/arsenal-chelsea-2019-09-30"
    match_url = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    pages = {
        "https://www.premierleague.com/sitemap.xml": (
            "<urlset>"
            f"<url><loc>{old_url}</loc></url>"
            f"<url><loc>{match_url}</loc></url>"
            "</urlset>"
        ),
        old_url: "<html><body><p>Arsenal host Chelsea at Old Trafford on 30 September 2019.</p></body></html>",
        match_url: "<html><body><p>Arsenal host Chelsea at Emirates Stadium on 20 December 2026.</p></body></html>",
    }
    requested: list[str] = []

    def opener(request, timeout=20):
        requested.append(request.full_url)
        return _opener(pages)(request, timeout=timeout)

    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=opener, robots_checker=lambda _url, _agent: True,
    )
    item = _item()
    item["entity"] = {
        "home_team": "Arsenal", "away_team": "Chelsea",
        "kickoff_date": "2026-12-20",
    }
    enriched = discovery.discover_item(item)
    assert old_url not in requested
    assert match_url in requested
    assert enriched["evidence"]
    assert all("Old Trafford" not in row["quote"] for row in enriched["evidence"])


def test_discovery_reads_registered_json_feed(tmp_path):
    feed = "https://api.openligadb.de/getmatchdata/bl1/2026/"
    payload = json.dumps([{
        "matchID": 1,
        "matchDateTime": "2027-03-20T15:30:00",
        "matchDateTimeUTC": "2027-03-20T14:30:00Z",
        "team1": {"teamName": "SC Freiburg"},
        "team2": {"teamName": "SV 07 Elversberg"},
        "group": {"groupName": "27. Spieltag"},
        "matchIsFinished": False,
        "matchResults": [],
    }])

    def opener(request, timeout=20):
        if request.full_url.endswith("/robots.txt"):
            raise OSError("no robots.txt in this fixture")
        assert request.full_url == feed
        return _Response(feed, payload.encode("utf-8"), "application/json")

    source = EvidenceSource(
        source_id="openligadb",
        name="OpenLigaDB",
        category="public_dataset",
        hosts=("api.openligadb.de",),
        base_url="https://api.openligadb.de",
        trusted_fields=("fixtures", "kickoff", "results", "round", "status"),
        authority=0.8,
        independence_group="openligadb",
        feed_urls=(feed,),
        feed_competitions=("de-bundesliga",),
        robots_url="https://api.openligadb.de/robots.txt",
    )
    item = {
        "dataset": "fixtures", "entity_key": "f1", "field_name": "kickoff_time_local",
        "state": "MISSING", "competition_id": "de-bundesliga",
        "entity": {
            "home_team": "SC Freiburg", "away_team": "SV 07 Elversberg",
            "kickoff_date": "2027-03-20",
        },
        "observations": [],
    }
    discovery = EvidenceDiscovery(
        [source], tmp_path / "evidence", opener=opener,
        robots_checker=lambda _url, _agent: True,
    )
    enriched = discovery.discover_item(item)
    assert enriched["evidence_status"] == "FOUND"
    assert enriched["evidence"][0]["source_id"] == "openligadb"
    assert "15:30" in enriched["evidence"][0]["quote"]
    assert enriched["evidence"][0]["quote"] in payload
    from openfooty.evidence_retrieval import retrieve_evidence

    verification = retrieve_evidence(
        feed, enriched["evidence"][0]["quote"], tmp_path / "verification",
        opener=opener,
    )
    assert verification.status == "VERIFIED"


def test_discovery_investigates_future_fixtures_before_past_ones(tmp_path):
    from datetime import datetime, timezone

    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [
            {**_item(), "entity_key": "past", "kickoff_date": "2026-11-01"},
            {**_item(), "entity_key": "future", "kickoff_date": "2027-01-01"},
        ],
    }
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener({}), robots_checker=lambda _url, _agent: True,
        now=datetime(2026, 12, 16, tzinfo=timezone.utc),
    )
    result = discovery.discover_queue(queue, max_items=1)
    assert result["items"][0]["entity_key"] == "future"


def test_discovery_investigates_conflicts_before_missing_fields(tmp_path):
    from datetime import datetime, timezone

    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [
            {
                **_item(), "entity_key": "missing",
                "field_name": "kickoff_time_local", "kickoff_date": "2026-12-19",
                "state": "MISSING",
            },
            {
                **_item(), "entity_key": "conflict",
                "field_name": "kickoff_utc", "kickoff_date": "2027-01-01",
                "state": "CONFLICTING", "observations": [{"source_id": "a"}],
                "observed_values": ["2027-01-01T15:00:00Z", "2027-01-02T15:00:00Z"],
            },
        ],
    }
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener({}), robots_checker=lambda _url, _agent: True,
        now=datetime(2026, 12, 16, tzinfo=timezone.utc),
    )
    result = discovery.discover_queue(queue, max_items=1)
    assert result["items"][0]["entity_key"] == "conflict"


def test_discovery_reads_openfootball_feed_by_competition(tmp_path):
    feed = "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/es.1.json"
    payload = json.dumps({
        "name": "Spain Primera División 2026/27",
        "matches": [
            {
                "round": "Matchday 35",
                "date": "2027-05-09",
                "time": "21:00",
                "team1": "Valencia CF",
                "team2": "Club Atlético de Madrid",
            }
        ],
    }, indent=1)

    def opener(request, timeout=20):
        if request.full_url.endswith("/robots.txt"):
            raise OSError("no robots.txt in this fixture")
        assert request.full_url == feed
        return _Response(feed, payload.encode("utf-8"), "application/json")

    source = EvidenceSource(
        source_id="openfootball",
        name="OpenFootball",
        category="public_dataset",
        hosts=("raw.githubusercontent.com",),
        base_url="https://raw.githubusercontent.com",
        trusted_fields=("fixtures", "kickoff", "round", "status"),
        authority=0.85,
        independence_group="openfootball",
        feed_competition_urls={"es-laliga": (feed,)},
        robots_url="https://raw.githubusercontent.com/robots.txt",
    )
    item = {
        "dataset": "fixtures", "entity_key": "f1", "field_name": "kickoff_time_local",
        "state": "MISSING", "competition_id": "es-laliga",
        "entity": {
            "home_team": "Valencia CF", "away_team": "Club Atlético de Madrid",
            "kickoff_date": "2027-05-09",
        },
        "observations": [],
    }
    discovery = EvidenceDiscovery(
        [source], tmp_path / "evidence", opener=opener,
        robots_checker=lambda _url, _agent: True,
    )
    enriched = discovery.discover_item(item)
    assert enriched["evidence_status"] == "FOUND"
    assert enriched["evidence"][0]["source_id"] == "openfootball"
    assert "21:00" in enriched["evidence"][0]["quote"]
    assert enriched["evidence"][0]["quote"] in payload


def test_discovery_reads_official_premier_league_fixture_feed(tmp_path):
    feed = "https://footballapi.pulselive.com/football/fixtures?compSeasons=841&page=0&pageSize=400"
    payload = json.dumps({
        "pageInfo": {"page": 0, "numPages": 1, "pageSize": 400, "numEntries": 1},
        "content": [{
            "gameweek": {
                "id": 19776.0,
                "compSeason": {"label": "English Premier League Season 2026/2027", "id": 841.0},
                "gameweek": 16.0,
            },
            "kickoff": {"millis": 1797775200000.0, "label": "Sun 20 Dec 2026, 14:00 GMT"},
            "teams": [
                {"team": {"name": "Brighton & Hove Albion", "id": 131.0}},
                {"team": {"name": "Ipswich Town", "id": 8.0}},
            ],
            "ground": {"name": "American Express Stadium", "city": "Brighton"},
            "status": "U",
            "id": 129076.0,
        }],
    })

    calls = []

    def opener(request, timeout=20):
        if request.full_url.endswith("/robots.txt"):
            raise OSError("no robots.txt in this fixture")
        calls.append(request.full_url)
        return _Response(feed, payload.encode("utf-8"), "application/json")

    source = EvidenceSource(
        source_id="premierleague-official",
        name="Premier League official fixture API",
        category="competition",
        hosts=("footballapi.pulselive.com",),
        base_url="https://footballapi.pulselive.com",
        trusted_fields=("fixtures", "kickoff", "venue", "round", "status"),
        authority=1.0,
        independence_group="premierleague-official",
        feed_competition_urls={"eng-pl": (feed,)},
        robots_url="https://footballapi.pulselive.com/robots.txt",
        request_budget=1,
    )
    item = {
        "dataset": "fixtures", "entity_key": "f1", "field_name": "kickoff_utc",
        "state": "CONFLICTING", "competition_id": "eng-pl",
        "entity": {
            "home_team": "Brighton & Hove Albion FC", "away_team": "Ipswich Town FC",
            "kickoff_date": "2026-12-19",
        },
        "observations": [],
    }
    discovery = EvidenceDiscovery(
        [source], tmp_path / "evidence", opener=opener,
        robots_checker=lambda _url, _agent: True,
    )
    enriched = discovery.discover_item(item)
    assert enriched["evidence_status"] == "FOUND"
    evidence = enriched["evidence"][0]
    assert evidence["source_id"] == "premierleague-official"
    assert "Sun 20 Dec 2026, 14:00 GMT" in evidence["quote"]
    assert evidence["quote"] in payload
    assert calls == [feed]


def test_discovery_investigates_the_nearest_future_fixture_first(tmp_path):
    from datetime import datetime, timezone

    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [
            {**_item(), "entity_key": "far", "kickoff_date": "2027-05-09"},
            {**_item(), "entity_key": "near", "kickoff_date": "2026-12-19"},
        ],
    }
    discovery = EvidenceDiscovery(
        [_source()], tmp_path / "evidence",
        opener=_opener({}), robots_checker=lambda _url, _agent: True,
        now=datetime(2026, 12, 16, tzinfo=timezone.utc),
    )
    result = discovery.discover_queue(queue, max_items=1)
    assert result["items"][0]["entity_key"] == "near"


def test_configured_feed_competition_keys_match_canonical_ids():
    root = Path(__file__).resolve().parents[1]
    sources = json.loads((root / "config/evidence_sources.json").read_text(encoding="utf-8"))
    configured = {
        competition
        for source in sources["sources"]
        for competition in (source.get("feed_competition_urls") or {})
    }
    canonical = {
        row["competition_id"]
        for row in tomllib.loads(
            (root / "config/openfootball_competitions.toml").read_text(encoding="utf-8")
        )["competitions"]
    }
    assert configured <= canonical


def _feed_source(feed: str, *, budget: int = 1) -> EvidenceSource:
    return EvidenceSource(
        source_id="openligadb",
        name="OpenLigaDB",
        category="public_dataset",
        hosts=("api.openligadb.de",),
        base_url="https://api.openligadb.de",
        trusted_fields=("fixtures", "kickoff", "results", "round", "status"),
        authority=0.8,
        independence_group="openligadb",
        feed_urls=(feed,),
        feed_competitions=("de-bundesliga",),
        robots_url="",
        request_budget=budget,
    )


def _feed_item(home: str, away: str, date: str, key: str) -> dict:
    return {
        "dataset": "fixtures", "entity_key": key, "field_name": "kickoff_time_local",
        "state": "MISSING", "competition_id": "de-bundesliga",
        "entity": {"home_team": home, "away_team": away, "kickoff_date": date},
        "observations": [],
    }


def test_queue_index_fetches_a_feed_once_for_all_matching_items(tmp_path):
    feed = "https://api.openligadb.de/getmatchdata/bl1/2026/"
    payload = json.dumps([
        {
            "matchID": 1,
            "matchDateTime": "2027-03-20T15:30:00",
            "matchDateTimeUTC": "2027-03-20T14:30:00Z",
            "team1": {"teamName": "SC Freiburg"},
            "team2": {"teamName": "SV 07 Elversberg"},
        },
        {
            "matchID": 2,
            "matchDateTime": "2027-03-21T17:30:00",
            "matchDateTimeUTC": "2027-03-21T16:30:00Z",
            "team1": {"teamName": "VfB Stuttgart"},
            "team2": {"teamName": "FC Bayern München"},
        },
    ])
    calls: list[str] = []

    def opener(request, timeout=20):
        if request.full_url.endswith("/robots.txt"):
            raise OSError("no robots.txt in this fixture")
        calls.append(request.full_url)
        return _Response(feed, payload.encode("utf-8"), "application/json")

    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [
            _feed_item("SC Freiburg", "SV 07 Elversberg", "2027-03-20", "f1"),
            _feed_item("VfB Stuttgart", "FC Bayern München", "2027-03-21", "f2"),
        ],
    }
    discovery = EvidenceDiscovery(
        [_feed_source(feed)], tmp_path / "evidence",
        opener=opener, robots_checker=lambda _url, _agent: True,
    )
    result = discovery.discover_queue(queue)

    assert calls == [feed]
    assert [item["evidence_status"] for item in result["items"]] == ["FOUND", "FOUND"]
    summary = result["discovery"]["summary"]
    assert summary["queue_items_available"] == 2
    assert summary["items_examined"] == 2
    assert summary["items_with_evidence"] == 2
    assert summary["items_unmatched_by_identity"] == 0
    assert summary["items_with_no_published_evidence"] == 0
    assert summary["items_eligible_for_gemini"] == 2
    assert summary["source_requests_used"] == 1
    assert result["discovery"]["source_index"]["events_indexed"] == 2


def test_queue_index_fetches_each_shared_page_once(tmp_path):
    sitemap = "https://www.premierleague.com/sitemap.xml"
    arsenal_url = "https://www.premierleague.com/match/arsenal-chelsea-2026-12-20"
    liverpool_url = "https://www.premierleague.com/match/liverpool-everton-2026-12-21"
    pages = {
        sitemap: (
            "<urlset>"
            f"<url><loc>{arsenal_url}</loc></url>"
            f"<url><loc>{liverpool_url}</loc></url>"
            "</urlset>"
        ),
        arsenal_url: "<html><body><p>Arsenal host Chelsea at Emirates Stadium on 2026-12-20.</p></body></html>",
        liverpool_url: "<html><body><p>Liverpool host Everton at Anfield on 2026-12-21.</p></body></html>",
    }
    calls: list[str] = []

    def opener(request, timeout=20):
        calls.append(request.full_url)
        return _opener(pages)(request, timeout=timeout)

    source = EvidenceSource(
        source_id="premierleague",
        name="Premier League",
        category="competition",
        hosts=("www.premierleague.com",),
        base_url="https://www.premierleague.com",
        trusted_fields=("fixtures", "kickoff", "venue", "round", "status"),
        authority=1.0,
        independence_group="premierleague",
        sitemap_urls=(sitemap,),
        robots_url="",
        request_budget=3,
    )
    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [
            {
                **_item(), "entity_key": "f1",
                "entity": {
                    "home_team": "Arsenal", "away_team": "Chelsea",
                    "kickoff_date": "2026-12-20",
                },
            },
            {
                **_item(), "entity_key": "f2",
                "entity": {
                    "home_team": "Liverpool", "away_team": "Everton",
                    "kickoff_date": "2026-12-21",
                },
            },
        ],
    }
    discovery = EvidenceDiscovery(
        [source], tmp_path / "evidence",
        opener=opener, robots_checker=lambda _url, _agent: True,
    )
    result = discovery.discover_queue(queue)

    assert calls.count(sitemap) == 1
    assert calls.count(arsenal_url) == 1
    assert calls.count(liverpool_url) == 1
    assert [item["evidence_status"] for item in result["items"]] == ["FOUND", "FOUND"]
    summary = result["discovery"]["summary"]
    assert summary["source_requests_used"] == 3
    assert summary["items_with_evidence"] == 2
    assert summary["items_unmatched_by_identity"] == 0
    assert summary["items_eligible_for_gemini"] == 2
    assert result["discovery"]["source_index"]["pages_indexed"] == 2


def test_queue_index_examines_a_limited_batch_but_indexes_the_whole_queue(tmp_path):
    feed = "https://api.openligadb.de/getmatchdata/bl1/2026/"
    payload = json.dumps([
        {
            "matchID": 1,
            "matchDateTimeUTC": "2027-03-20T14:30:00Z",
            "team1": {"teamName": "SC Freiburg"},
            "team2": {"teamName": "SV 07 Elversberg"},
        },
        {
            "matchID": 2,
            "matchDateTimeUTC": "2027-03-21T16:30:00Z",
            "team1": {"teamName": "VfB Stuttgart"},
            "team2": {"teamName": "FC Bayern München"},
        },
    ])

    def opener(request, timeout=20):
        if request.full_url.endswith("/robots.txt"):
            raise OSError("no robots.txt in this fixture")
        return _Response(feed, payload.encode("utf-8"), "application/json")

    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": [
            _feed_item("SC Freiburg", "SV 07 Elversberg", "2027-03-20", "f1"),
            _feed_item("VfB Stuttgart", "FC Bayern München", "2027-03-21", "f2"),
        ],
    }
    discovery = EvidenceDiscovery(
        [_feed_source(feed)], tmp_path / "evidence",
        opener=opener, robots_checker=lambda _url, _agent: True,
    )
    result = discovery.discover_queue(queue, max_items=1)

    summary = result["discovery"]["summary"]
    assert summary["queue_items_available"] == 2
    assert summary["items_examined"] == 1
    assert summary["items_with_evidence"] == 1
    assert summary["source_requests_used"] == 1
    assert result["discovery"]["source_index"]["events_indexed"] == 2


def test_queue_index_matches_4953_items_without_source_starvation(tmp_path):
    from datetime import date, timedelta

    feed = "https://api.openligadb.de/getmatchdata/bl1/2026/"
    start = date(2027, 1, 1)
    matches = []
    items = []
    for index in range(4953):
        match_date = (start + timedelta(days=index)).isoformat()
        home = f"Home Club {index}"
        away = f"Away Club {index}"
        matches.append({
            "matchID": index + 1,
            "matchDateTimeUTC": f"{match_date}T14:30:00Z",
            "team1": {"teamName": home},
            "team2": {"teamName": away},
        })
        items.append(_feed_item(home, away, match_date, f"f{index}"))
    payload = json.dumps(matches)
    calls: list[str] = []

    def opener(request, timeout=20):
        if request.full_url.endswith("/robots.txt"):
            raise OSError("no robots.txt in this fixture")
        calls.append(request.full_url)
        return _Response(feed, payload.encode("utf-8"), "application/json")

    queue = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "items": items,
    }
    discovery = EvidenceDiscovery(
        [_feed_source(feed)], tmp_path / "evidence",
        opener=opener, robots_checker=lambda _url, _agent: True,
    )
    result = discovery.discover_queue(queue)

    assert calls == [feed]
    summary = result["discovery"]["summary"]
    assert summary["queue_items_available"] == 4953
    assert summary["items_examined"] == 4953
    assert summary["items_with_evidence"] == 4953
    assert summary["items_unmatched_by_identity"] == 0
    assert summary["source_requests_used"] == 1
    assert result["discovery"]["source_index"]["events_indexed"] == 4953
