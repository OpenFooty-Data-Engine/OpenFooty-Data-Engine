import json

from openfooty.federation_discovery import (
    EMBEDDED_SCHEDULE_DATA_FOUND,
    HTML_SCHEDULE_CANDIDATE,
    PUBLIC_ENDPOINT_DISCOVERED,
    discover_profile,
    discover_profiles,
    write_discovery_report,
)

FIXTURES = [
    {
        "id": "m1",
        "homeTeam": {"name": "Home"},
        "awayTeam": {"name": "Away"},
        "kickoff": "2026-12-20T15:00:00Z",
        "status": "scheduled",
    },
    {
        "id": "m2",
        "homeTeam": {"name": "Other"},
        "awayTeam": {"name": "Club"},
        "kickoff": "2026-12-21T15:00:00Z",
        "status": "scheduled",
    },
]


class _Response:
    def __init__(self, url, body, content_type="text/html"):
        self._url = url
        self._body = body.encode("utf-8")
        self.status = 200
        self.headers = {"Content-Type": content_type}

    def read(self, size=-1):
        return self._body[:size] if size >= 0 else self._body

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _opener(pages):
    calls = []

    def open_url(request, timeout=0):
        url = request.full_url
        calls.append(url)
        if url not in pages:
            raise AssertionError(f"unexpected URL fetched: {url}")
        body, content_type = pages[url]
        return _Response(url, body, content_type)

    open_url.calls = calls
    return open_url


def _profile(url="https://federation.example/fixtures"):
    return {
        "source_id": "federation-example",
        "competition_id": "example-league",
        "season_id": "example-league:2026-27",
        "collection_enabled": False,
        "pages": [{"url": url}],
        "request_budget": {"max_requests": 4, "max_bytes": 100000},
    }


def test_discovers_embedded_next_data():
    html = (
        "<html><body><script id='__NEXT_DATA__' type='application/json'>"
        + json.dumps({"props": {"fixtures": FIXTURES}})
        + "</script></body></html>"
    )
    opener = _opener({"https://federation.example/fixtures": (html, "text/html")})

    report = discover_profile(_profile(), opener=opener)

    assert report["state"] == EMBEDDED_SCHEDULE_DATA_FOUND
    assert report["initial_page"]["fixture_records"] == 2
    assert report["embedded"][0]["fixture_records"] == 2
    assert report["auto_enable_performed"] is False
    assert report["collection_enabled"] is False


def test_discovers_same_site_public_endpoint():
    html = "<html><body><a href='/api/fixtures'>Fixtures</a></body></html>"
    opener = _opener(
        {
            "https://federation.example/fixtures": (html, "text/html"),
            "https://federation.example/api/fixtures": (
                json.dumps(FIXTURES),
                "application/json",
            ),
        }
    )

    report = discover_profile(_profile(), opener=opener)

    assert report["state"] == PUBLIC_ENDPOINT_DISCOVERED
    assert report["requests_attempted"] == 2
    assert report["endpoints"][0]["fixture_records"] == 2
    assert report["endpoints"][0]["sha256"]


def test_does_not_fetch_external_site_links():
    html = "<html><body><a href='https://other.example/api/fixtures'>Fixtures</a></body></html>"
    opener = _opener({"https://federation.example/fixtures": (html, "text/html")})

    report = discover_profile(_profile(), opener=opener)

    assert report["candidate_urls"] == []
    assert report["requests_attempted"] == 1
    assert report["state"] == HTML_SCHEDULE_CANDIDATE


def test_respects_request_budget():
    html = (
        "<html><body>"
        "<a href='/api/fixtures'>Fixtures</a>"
        "<a href='/api/results'>Results</a>"
        "</body></html>"
    )
    opener = _opener({"https://federation.example/fixtures": (html, "text/html")})

    report = discover_profile(_profile(), opener=opener, max_requests=1)

    assert report["requests_attempted"] == 1
    assert report["endpoints"] == []


def test_discovery_summary_never_enables_sources():
    html = "<html><body><a href='/api/fixtures'>Fixtures</a></body></html>"
    opener = _opener(
        {
            "https://federation.example/fixtures": (html, "text/html"),
            "https://federation.example/api/fixtures": (
                json.dumps(FIXTURES),
                "application/json",
            ),
        }
    )

    report = discover_profiles([_profile()], opener=opener)

    assert report["summary"]["profiles"] == 1
    assert report["summary"]["with_fixture_records"] == 1
    assert report["summary"]["collection_enabled"] == 0
    assert report["summary"]["auto_enable_performed"] is False


def test_writes_discovery_report(tmp_path):
    report = discover_profiles([], opener=None)
    path = write_discovery_report(report, tmp_path / "out")

    assert path.name == "federation_discovery.json"
    assert json.loads(path.read_text())["schema_version"] == "federation-discovery-v1"


def test_mines_javascript_bundle_for_public_endpoint():
    html = "<html><body><script src='/static/calendar.js'></script></body></html>"
    javascript = 'const endpoint = "/api/v1/fixtures";'
    opener = _opener(
        {
            "https://federation.example/fixtures": (html, "text/html"),
            "https://federation.example/static/calendar.js": (
                javascript,
                "application/javascript",
            ),
            "https://federation.example/api/v1/fixtures": (
                json.dumps(FIXTURES),
                "application/json",
            ),
        }
    )

    report = discover_profile(_profile(), opener=opener)

    assert report["state"] == PUBLIC_ENDPOINT_DISCOVERED
    assert any(
        endpoint["url"] == "https://federation.example/api/v1/fixtures"
        and endpoint["fixture_records"] == 2
        for endpoint in report["endpoints"]
    )


def test_json_ld_organisation_is_not_fixture_evidence():
    organisation = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SportsOrganization",
                "name": "Wedstrijden",
                "description": "Lokale speelschema en uitslagen",
                "url": "https://federation.example/fixtures",
            }
        ],
    }
    html = (
        "<html><body><script type='application/ld+json'>"
        + json.dumps(organisation)
        + "</script></body></html>"
    )
    opener = _opener({"https://federation.example/fixtures": (html, "text/html")})

    report = discover_profile(_profile(), opener=opener)

    assert report["initial_page"]["fixture_records"] == 0
    assert report["state"] != EMBEDDED_SCHEDULE_DATA_FOUND


def test_json_ld_sports_event_is_fixture_evidence():
    event = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SportsEvent",
                "homeTeam": {"name": "Home"},
                "awayTeam": {"name": "Away"},
                "startDate": "2026-12-20T15:00:00Z",
            }
        ],
    }
    html = (
        "<html><body><script type='application/ld+json'>"
        + json.dumps(event)
        + "</script></body></html>"
    )
    opener = _opener({"https://federation.example/fixtures": (html, "text/html")})

    report = discover_profile(_profile(), opener=opener)

    assert report["initial_page"]["fixture_records"] == 1
    assert report["state"] == EMBEDDED_SCHEDULE_DATA_FOUND


def test_skips_profiles_that_are_already_qualified_and_enabled():
    profile = _profile()
    profile["qualification_status"] = "IDENTITY_QUALIFIED"
    profile["collection_enabled"] = True
    opener = _opener({})

    report = discover_profile(profile, opener=opener)

    assert report["state"] == "ALREADY_QUALIFIED"
    assert report["requests_attempted"] == 0
    assert opener.calls == []
