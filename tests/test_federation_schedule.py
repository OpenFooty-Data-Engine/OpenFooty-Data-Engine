import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from openfooty.adapters.official.base import RawPayload
from openfooty.adapters.official.federation import (
    COLLECTION_ENABLED,
    IDENTITY_QUALIFIED,
    ConditionalHttpClient,
    FederationScheduleAdapter,
    load_profiles,
    qualify_federation_profiles,
)

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)


class StaticClient:
    def __init__(self, body: str, content_type: str = "application/json"):
        self.body = body.encode("utf-8")
        self.content_type = content_type

    def fetch(self, url: str) -> RawPayload:
        return RawPayload(url=url, body=self.body, content_type=self.content_type)


def _profile(parser: str, *, page_config=None, field_map=None, enabled=True):
    return {
        "source_id": "test-federation",
        "publisher": "Test Federation",
        "competition_id": "test-league",
        "season_id": "test-league:2026-27",
        "timezone": "Europe/London",
        "pages": [{
            "url": "https://example.test/schedule",
            "parser": parser,
            "parser_config": page_config or {},
        }],
        "field_map": field_map or {},
        "collection_enabled": enabled,
        "request_budget": {"max_requests": 5},
    }


def test_json_auto_detection_normalizes_nested_teams_and_utc_kickoff():
    body = json.dumps({"payload": {"matches": [{
        "id": "m1",
        "home": {"name": "Brentford"},
        "away": {"name": "Newcastle United"},
        "kickoff": "2026-12-19T15:00:00Z",
        "status": "scheduled",
        "venue": "Gtech Community Stadium",
        "round": "17",
    }]}})
    adapter = FederationScheduleAdapter(
        _profile("json"), now_utc=NOW, client=StaticClient(body)
    )

    result = adapter.collect()

    assert result.source_status == "OFFICIAL_SOURCE_AVAILABLE"
    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.source_record_id == "m1"
    assert fixture.home_team == "Brentford"
    assert fixture.away_team == "Newcastle United"
    assert fixture.kickoff_utc == "2026-12-19T15:00:00Z"
    assert fixture.venue == "Gtech Community Stadium"
    assert adapter.health["state"] == COLLECTION_ENABLED


def test_embedded_json_uses_script_id():
    body = json.dumps({"props": {"matches": [{
        "id": "m2",
        "home_team": {"name": "Home"},
        "away_team": {"name": "Away"},
        "date": "2026-12-20T14:00:00Z",
        "status": "PreMatch",
    }]}})
    html = f'<html><script id="__NEXT_DATA__" type="application/json">{body}</script></html>'
    adapter = FederationScheduleAdapter(
        _profile("embedded_json", page_config={"script_id": "__NEXT_DATA__"}),
        now_utc=NOW,
        client=StaticClient(html, "text/html"),
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    assert result.fixtures[0].home_team == "Home"
    assert result.fixtures[0].kickoff_time_local == "14:00"


def test_html_table_combines_date_and_time_and_keeps_date_only_when_time_missing():
    html = """
    <table>
      <tr><th>Home</th><th>Away</th><th>Date</th><th>Time</th><th>Venue</th></tr>
      <tr><td>Alpha</td><td>Beta</td><td>2026-12-21</td><td>19:45</td><td>Alpha Park</td></tr>
      <tr><td>Gamma</td><td>Delta</td><td>2026-12-22</td><td></td><td>Gamma Park</td></tr>
    </table>
    """
    adapter = FederationScheduleAdapter(
        _profile("html_table"), now_utc=NOW, client=StaticClient(html, "text/html")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 2
    assert result.fixtures[0].kickoff_time_local == "19:45"
    assert result.fixtures[0].publication_state == "OFFICIAL_KICKOFF_PUBLISHED"
    assert result.fixtures[1].publication_state == "OFFICIAL_DATE_ONLY"
    assert result.fixtures[1].to_record()["kickoff_utc"] == ""


def test_ics_keeps_midnight_utc_as_date_only():
    ics = "\r\n".join([
        "BEGIN:VCALENDAR",
        "BEGIN:VEVENT",
        "UID:event-1",
        "DTSTART:20270321T000000Z",
        "SUMMARY:U. Leiria - SCU Torreense",
        "LOCATION:Estádio U. Leiria",
        "URL:https://example.test/match/1",
        "DESCRIPTION:Liga Portugal Betclic\\\\, jornada 27",
        "STATUS:CONFIRMED",
        "END:VEVENT",
        "END:VCALENDAR",
    ])
    adapter = FederationScheduleAdapter(
        _profile("ics"), now_utc=NOW, client=StaticClient(ics, "text/calendar")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.home_team == "U. Leiria"
    assert fixture.away_team == "SCU Torreense"
    assert fixture.round == "27"
    assert fixture.publication_state == "OFFICIAL_DATE_ONLY"


def test_xml_parser_maps_attributes():
    xml = """
    <schedule>
      <match id="x1" home="Alpha" away="Beta" kickoff="2026-12-23T18:00:00Z"
             status="scheduled" venue="Alpha Park" />
    </schedule>
    """
    adapter = FederationScheduleAdapter(
        _profile("xml", page_config={"items_path": ".//match"}),
        now_utc=NOW,
        client=StaticClient(xml, "application/xml"),
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    assert result.fixtures[0].source_record_id == "x1"
    assert result.fixtures[0].home_team == "Alpha"


def test_unqualified_profile_is_not_collected():
    adapter = FederationScheduleAdapter(
        _profile("json", enabled=False), now_utc=NOW, client=StaticClient("{}")
    )

    result = adapter.collect()

    assert result.source_status == "PROFILE_NOT_QUALIFIED"
    assert result.fixtures == []


def test_profile_registry_contains_all_fifteen_unadapted_sources():
    profiles = load_profiles("config/federation_source_profiles.json")

    assert len(profiles) == 15
    assert {profile.source_id for profile in profiles} == {
        "premierleague-official",
        "laliga-hypermotion-official",
        "bundesliga-official",
        "bundesliga-2-official",
        "lega-b-official",
        "ligue2-official-candidate",
        "uefa-champions-official",
        "uefa-europa-official",
        "uefa-conference-official",
        "eredivisie-official",
        "spfl-official",
        "tff-official",
        "spl-official",
        "fifa-world-cup-official",
        "caf-official",
    }
    enabled = {profile.source_id for profile in profiles if profile.collection_enabled}
    assert enabled == {
        "premierleague-official",
        "bundesliga-official",
        "bundesliga-2-official",
        "lega-b-official",
        "uefa-champions-official",
        "uefa-europa-official",
        "uefa-conference-official",
        "spfl-official",
        "tff-official",
    }


def test_bundesliga_profile_covers_future_matchdays_within_budget():
    profiles = load_profiles("config/federation_source_profiles.json")
    profile = next(p for p in profiles if p.source_id == "bundesliga-official")
    urls = [page["url"] for page in profile.pages]

    assert len(urls) == len(set(urls))
    assert "https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/15" in urls
    assert "https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/34" in urls
    assert profile.request_budget["max_requests"] >= len(urls)


def test_qualification_records_identity_state_without_canonical_writes(tmp_path):
    body = json.dumps([{
        "id": "m1",
        "home": {"name": "Alpha"},
        "away": {"name": "Beta"},
        "kickoff": "2026-12-19T15:00:00Z",
    }])
    profile = _profile("json", enabled=False)
    adapter = FederationScheduleAdapter(
        profile, now_utc=NOW, client=StaticClient(body), qualification_mode=True
    )

    report = qualify_federation_profiles(
        [adapter.profile],
        raw_dir=tmp_path / "raw",
        output_dir=tmp_path / "out",
        now_utc=NOW,
        client_factory=lambda _: StaticClient(body),
    )

    assert report["summary"]["canonical_writes"] is False
    assert report["profiles"][0]["state"] == IDENTITY_QUALIFIED
    assert (tmp_path / "out" / "federation_source_qualification.json").is_file()


class _ConditionalHandler(BaseHTTPRequestHandler):
    etag = '"fixture-v1"'
    body = b'{"matches": []}'
    requests = 0

    def do_GET(self):  # noqa: N802 - stdlib handler API
        type(self).requests += 1
        if self.headers.get("If-None-Match") == self.etag:
            self.send_response(304)
            self.send_header("ETag", self.etag)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("ETag", self.etag)
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, *_args):
        return


def test_conditional_http_client_uses_etag_and_reuses_cached_body(tmp_path):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _ConditionalHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/fixtures"
    try:
        client = ConditionalHttpClient(
            state_path=tmp_path / "state.json",
            cache_dir=tmp_path / "cache",
            timeout=5,
            retries=0,
        )
        first = client.fetch(url)
        second = client.fetch(url)
    finally:
        server.shutdown()
        thread.join(timeout=5)

    assert first.status == 200
    assert second.status == 304
    assert second.not_modified is True
    assert second.body == first.body
    assert _ConditionalHandler.requests == 2


def test_one_adapter_exception_does_not_stop_the_source_loop(tmp_path, monkeypatch):
    import openfooty.official_schedule_collection as collection
    from openfooty.csv_store import CsvStore

    class Broken:
        def __init__(self, config, *, now_utc=None):
            pass

        def collect(self):
            raise RuntimeError("provider parser exploded")

    class Good:
        def __init__(self, config, *, now_utc=None):
            self.config = config

        def collect(self):
            fixture = FederationScheduleAdapter(
                _profile("json"), now_utc=NOW, client=StaticClient(json.dumps([{
                    "id": "m1",
                    "home": {"name": "Alpha"},
                    "away": {"name": "Beta"},
                    "kickoff": "2026-12-19T15:00:00Z",
                }]))
            ).collect().fixtures[0]
            return collection.OfficialScheduleResult(
                source_id=self.config["source_id"],
                source_status="OFFICIAL_SOURCE_AVAILABLE",
                fixtures=[fixture],
            )

    monkeypatch.setitem(collection.ADAPTERS, "broken", Broken)
    monkeypatch.setitem(collection.ADAPTERS, "good", Good)
    config_path = tmp_path / "sources.json"
    config_path.write_text(json.dumps({
        "schema_version": "official-competition-sources-v1",
        "sources": [
            {"source_id": "broken-source", "adapter": "broken", "competition_id": "c", "season_id": "c:1"},
            {"source_id": "good-source", "adapter": "good", "competition_id": "c", "season_id": "c:1"},
        ],
    }), encoding="utf-8")

    report = collection.collect_official_schedules(
        config_path,
        CsvStore(tmp_path / "data"),
        raw_dir=tmp_path / "raw",
        output_dir=tmp_path / "out",
        now_utc=NOW,
    )

    assert report["summary"]["sources"] == 2
    assert report["summary"]["fixtures_seen"] == 1
    assert report["sources"][0]["source_status"] == "ADAPTER_FAILED"
    assert report["sources"][1]["source_status"] == "OFFICIAL_SOURCE_AVAILABLE"


def test_linked_pages_are_fetched_and_normalized_with_child_provenance():
    class MappingClient:
        def __init__(self):
            self.parent = '<a href="/fixtures/one">One</a><a href="/fixtures/two">Two</a>'
            self.child = """
            <table>
              <tr><th>Home</th><th>Away</th><th>Date</th><th>Time</th></tr>
              <tr><td>Alpha</td><td>Beta</td><td>2026-12-21</td><td>19:45</td></tr>
            </table>
            """

        def fetch(self, url):
            if url.endswith("/index"):
                return RawPayload(url=url, body=self.parent.encode(), content_type="text/html")
            return RawPayload(url=url, body=self.child.encode(), content_type="text/html")

    profile = _profile("linked_pages", page_config={
        "link_pattern": r"/fixtures/",
        "page_parser": "html_table",
        "max_pages": 2,
    })
    profile["pages"][0]["url"] = "https://example.test/index"
    adapter = FederationScheduleAdapter(profile, now_utc=NOW, client=MappingClient())

    result = adapter.collect()

    assert len(result.fixtures) == 2
    assert {fixture.source_url for fixture in result.fixtures} == {
        "https://example.test/fixtures/one",
        "https://example.test/fixtures/two",
    }
    assert all(fixture.payload_sha256 for fixture in result.fixtures)


def test_json_ld_sports_events_are_normalized():
    body = json.dumps({
        "@context": "https://schema.org",
        "@type": "SportsEvent",
        "@id": "https://example.test/event/1",
        "name": "Alpha vs Beta",
        "startDate": "2026-12-21T19:45:00+00:00",
        "eventStatus": "https://schema.org/EventScheduled",
        "location": {"@type": "Place", "name": "Alpha Park"},
        "homeTeam": {"@type": "SportsTeam", "name": "Alpha"},
        "awayTeam": {"@type": "SportsTeam", "name": "Beta"},
    })
    html = f'<script type="application/ld+json">{body}</script>'
    adapter = FederationScheduleAdapter(
        _profile("json_ld"), now_utc=NOW, client=StaticClient(html, "text/html")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.home_team == "Alpha"
    assert fixture.away_team == "Beta"
    assert fixture.kickoff_utc == "2026-12-21T19:45:00Z"
    assert fixture.venue == "Alpha Park"


def test_non_fixture_table_is_reported_as_unusable_not_successful():
    html = """
    <table>
      <tr><th>Pos</th><th>Club</th><th>Pld</th><th>Pts</th></tr>
      <tr><td>1</td><td>Alpha</td><td>17</td><td>42</td></tr>
    </table>
    """
    adapter = FederationScheduleAdapter(
        _profile("html_table"), now_utc=NOW, client=StaticClient(html, "text/html")
    )

    result = adapter.collect()

    assert result.source_status == "PARSER_OUTPUT_UNUSABLE"
    assert result.fixtures == []
    assert adapter.health["items_extracted"] >= 1
    assert adapter.health["failures"]


def test_implausible_or_opaque_fixtures_are_rejected():
    body = json.dumps({
        "matches": [
            {
                "id": "m1",
                "home": "DFL-CLU-00000G",
                "away": "DFL-CLU-00000E",
                "kickoff": "1970-01-01T00:00:01Z",
            }
        ]
    })
    adapter = FederationScheduleAdapter(
        _profile("json"), now_utc=NOW, client=StaticClient(body, "application/json")
    )

    result = adapter.collect()

    assert result.fixtures == []
    assert result.source_status == "PARSER_OUTPUT_UNUSABLE"
    assert adapter.health["failures"]


def test_html_cards_parses_spfl_fixture_cards():
    html = """
    <div class="fixtures-list__group" data-fixture="g2643873" data-state="PreMatch">
      <p class="fixtures-list__group__title">William Hill Premiership</p>
      <p class="fixtures-list__group__day">Saturday 19th December 2026</p>
      <dl class="fixtures-list__group__fixtures">
        <dt>15:00</dt>
        <dd><span><a href="/clubs/dundee-united/fixtures">Dundee United</a> v
        <a href="/clubs/kilmarnock/fixtures">Kilmarnock</a></span></dd>
      </dl>
    </div>
    """
    adapter = FederationScheduleAdapter(
        _profile("html_cards"), now_utc=NOW, client=StaticClient(html, "text/html")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.source_record_id == "g2643873"
    assert fixture.home_team == "Dundee United"
    assert fixture.away_team == "Kilmarnock"
    assert fixture.kickoff_time_local == "15:00"
    assert fixture.status == "scheduled"


def test_html_cards_parses_tff_match_rows_and_round():
    html = """
    <div>16.Hafta</div>
    <table>
      <tr class="haftaninMaclariTr">
        <td class="haftaninMaclariTarih"><b>
          <span id="ctl00_MPane_lblTarih">18.12.2026</span>
          <span id="ctl00_MPane_lblSaat">20:00</span>
        </b></td>
        <td class="haftaninMaclariEv"><a href="Default.aspx?pageId=28&kulupID=39">
          <span>KASIMPAŞA A.Ş.</span></a></td>
        <td class="haftaninMaclariSkor"><b>
          <a href="Default.aspx?pageId=29&macId=317920">-</a></b></td>
        <td class="haftaninMaclariDeplasman"><a href="Default.aspx?pageId=28&kulupID=3592">
          <span>FENERBAHÇE A.Ş.</span></a></td>
      </tr>
    </table>
    """
    profile = _profile("html_cards")
    profile["timezone"] = "Europe/Istanbul"
    adapter = FederationScheduleAdapter(
        profile, now_utc=NOW, client=StaticClient(html, "text/html")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.source_record_id == "317920"
    assert fixture.home_team == "KASIMPAŞA A.Ş."
    assert fixture.away_team == "FENERBAHÇE A.Ş."
    assert fixture.kickoff_utc == "2026-12-18T17:00:00Z"
    assert fixture.kickoff_time_local == "20:00"
    assert fixture.round == "16"


def test_raw_payload_honors_declared_charset():
    body = "<html><body>FENERBAHÇE A.Ş.</body></html>".encode("windows-1254")
    payload = RawPayload(
        url="https://example.test/tff",
        body=body,
        content_type="text/html; charset=windows-1254",
    )

    assert "FENERBAHÇE A.Ş." in payload.text()


def test_json_field_map_supports_list_indexes_and_zero_scores():
    body = json.dumps({"content": [{
        "altIds": {"opta": "g2645195"},
        "teams": [
            {"team": {"name": "Arsenal"}, "score": 3.0},
            {"team": {"name": "Coventry City"}, "score": 0.0},
        ],
        "kickoff": {"millis": 1787338800000},
        "status": "C",
        "ground": {"name": "Emirates Stadium"},
        "gameweek": {"gameweek": 1},
    }]})
    field_map = {
        "source_record_id": "altIds.opta",
        "home_team": "teams[0].team.name",
        "away_team": "teams[1].team.name",
        "kickoff": "kickoff.millis",
        "status": "status",
        "venue": "ground.name",
        "round": "gameweek.gameweek",
        "home_score": "teams[0].score",
        "away_score": "teams[1].score",
    }
    adapter = FederationScheduleAdapter(
        _profile("json", page_config={"items_path": "content"}, field_map=field_map),
        now_utc=NOW,
        client=StaticClient(body),
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.source_record_id == "g2645195"
    assert fixture.home_team == "Arsenal"
    assert fixture.away_team == "Coventry City"
    assert fixture.home_score == "3"
    assert fixture.away_score == "0"
    assert fixture.venue == "Emirates Stadium"
    assert fixture.status == "completed"


def test_html_match_cards_parses_lega_b_cards():
    html = """
    <div class="card matchday matchday-list mb-4">
      <div class="club club-home">
        <div class="club-label">
          <span class="d-none d-xl-flex text-end">Hellas Verona</span>
          <span class="d-xl-none">VER</span>
        </div>
      </div>
      <div class="stato">
        <div class="stato-label">Ore</div>
        <span class="visually-hidden">
          venerdì, 18 dicembre 2026, Hellas Verona - Cremonese, ore: 20:30
        </span>
        <div class="risultato"><div class="gol"> 20:30</div></div>
      </div>
      <div class="club club-away">
        <div class="club-label">
          <span class="d-none d-xl-flex">Cremonese</span>
          <span class="d-xl-none">CRE</span>
        </div>
      </div>
      <a href="/seriebkt/partita/2026-2027/stagione-regolare/hellas-verona-vs-cremonese"
         class="overlay-link" data-match-id="en5nurfkfbjojnebis0d60xzo"></a>
    </div>
    """
    profile = _profile(
        "html_match_cards",
        page_config={
            "card_class": "card matchday matchday-list",
            "home_class": "club club-home",
            "away_class": "club club-away",
            "team_class": "d-none d-xl-flex",
            "datetime_class": "visually-hidden",
            "score_class": "gol",
            "record_id_attr": "data-match-id",
            "month_locale": "it",
            "round": "Regular season",
        },
    )
    profile["timezone"] = "Europe/Rome"
    adapter = FederationScheduleAdapter(
        profile, now_utc=NOW, client=StaticClient(html, "text/html")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.source_record_id == "en5nurfkfbjojnebis0d60xzo"
    assert fixture.home_team == "Hellas Verona"
    assert fixture.away_team == "Cremonese"
    assert fixture.kickoff_utc == "2026-12-18T19:30:00Z"
    assert fixture.kickoff_time_local == "20:30"
    assert fixture.status == "scheduled"
    assert fixture.round == "Regular season"


def test_json_field_map_parses_uefa_match_api_shape():
    body = json.dumps([{
        "id": "2049696",
        "homeTeam": {"id": 123, "translations": {"displayName": {"EN": "LASK"}}},
        "awayTeam": {"id": 456, "translations": {"displayName": {"EN": "Porto"}}},
        "kickOffTime": {"dateTime": "2027-01-27T20:00:00Z"},
        "status": "UPCOMING",
        "score": {"total": {"home": None, "away": None}},
        "stadium": {"translations": {"mediaName": {"EN": "Oberösterreich Arena"}}},
        "round": {"translations": {"name": {"EN": "League phase"}}},
    }])
    profile = _profile(
        "json",
        field_map={
            "source_record_id": "id",
            "home_team": "homeTeam.translations.displayName.EN",
            "away_team": "awayTeam.translations.displayName.EN",
            "home_team_id": "homeTeam.id",
            "away_team_id": "awayTeam.id",
            "kickoff": "kickOffTime.dateTime",
            "status": "status",
            "home_score": "score.total.home",
            "away_score": "score.total.away",
            "venue": "stadium.translations.mediaName.EN",
            "round": "round.translations.name.EN",
        },
    )
    profile["timezone"] = "Europe/Zurich"
    adapter = FederationScheduleAdapter(
        profile, now_utc=NOW, client=StaticClient(body, "application/json")
    )

    result = adapter.collect()

    assert len(result.fixtures) == 1
    fixture = result.fixtures[0]
    assert fixture.source_record_id == "2049696"
    assert fixture.home_team == "LASK"
    assert fixture.away_team == "Porto"
    assert fixture.home_team_id == "123"
    assert fixture.away_team_id == "456"
    assert fixture.kickoff_utc == "2027-01-27T20:00:00Z"
    assert fixture.kickoff_time_local == "21:00"
    assert fixture.status == "scheduled"
    assert fixture.venue == "Oberösterreich Arena"
    assert fixture.round == "League phase"
