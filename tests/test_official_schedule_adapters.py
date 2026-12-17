import json
from datetime import datetime, timezone
from pathlib import Path

from openfooty.adapters.official.base import (
    NOT_YET_EXPECTED_TO_BE_PUBLISHED,
    OFFICIAL_DATE_ONLY,
    OFFICIAL_KICKOFF_PUBLISHED,
    RawPayload,
    OfficialScheduleResult,
    classify_publication,
)
from openfooty.adapters.official.efl import EFLScheduleAdapter
from openfooty.adapters.official.laliga import LaLigaScheduleAdapter
from openfooty.adapters.official.liga_portugal import (
    LigaPortugalScheduleAdapter,
    _events,
)
from openfooty.adapters.official.ligue1 import Ligue1ScheduleAdapter
from openfooty.adapters.official.serie_a import SerieAScheduleAdapter
import openfooty.official_schedule_collection as collection
from openfooty.csv_store import CsvStore

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
CONFIG = {"source_id": "test-official", "competition_id": "eng-championship", "season_id": "eng-championship:2026-27"}


def test_efl_normalizes_published_kickoff_and_zero_score():
    adapter = EFLScheduleAdapter(CONFIG, now_utc=NOW)
    fixture = adapter._normalize({
        "id": "g1",
        "attributes": {
            "kickOffDateUTC": "2026-12-18 20:00:00",
            "TBC": None,
            "matchPeriod": "FullTime",
            "homeTeam": {"name": "Home", "score": 0},
            "awayTeam": {"name": "Away", "score": 2},
        },
        "links": {"self": "https://example.test/match/g1"},
    }, "abc")

    assert fixture.kickoff_utc == "2026-12-18T20:00:00Z"
    assert fixture.status == "completed"
    assert fixture.home_score == "0"
    assert fixture.publication_state == OFFICIAL_KICKOFF_PUBLISHED


def test_laliga_reads_next_data_and_match_fields():
    body = {"props": {"pageProps": {"gameweek": {"name": "Matchday 17"}, "matches": [{
        "id": 1,
        "date": "2026-12-19T13:00:00+00:00",
        "status": "PreMatch",
        "home_team": {"boundname": "Sevilla FC"},
        "away_team": {"boundname": "Racing"},
        "venue": {"name": "Ramón Sánchez-Pizjuán"},
    }]}}}
    html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(body)}</script>'
    page = LaLigaScheduleAdapter._next_data(html)
    adapter = LaLigaScheduleAdapter(CONFIG, now_utc=NOW)
    fixture = adapter._normalize(
        page["props"]["pageProps"]["matches"][0],
        "https://www.laliga.com/en-GB/laliga-easports/results?week=17",
        "abc",
        "Matchday 17",
    )

    assert fixture.home_team == "Sevilla FC"
    assert fixture.venue == "Ramón Sánchez-Pizjuán"
    assert fixture.round == "Matchday 17"
    assert fixture.kickoff_utc == "2026-12-19T13:00:00Z"


def test_ligue1_normalizes_match_period():
    adapter = Ligue1ScheduleAdapter(CONFIG, now_utc=NOW)
    fixture = adapter._normalize({
        "matchId": "m1",
        "date": "2027-01-02T16:00:00.000Z",
        "period": "preMatch",
        "gameWeekNumber": 15,
        "home": {"clubIdentity": {"displayName": "Brest"}},
        "away": {"clubIdentity": {"displayName": "Marseille"}},
    }, "https://ma-api.ligue1.fr/match", "abc")

    assert fixture.status == "scheduled"
    assert fixture.round == "15"
    assert fixture.kickoff_utc == "2027-01-02T16:00:00Z"


def test_serie_a_marks_unknown_time_as_date_only():
    adapter = SerieAScheduleAdapter(CONFIG, now_utc=NOW)
    fixture = adapter._normalize({
        "matchId": "m1",
        "status": "SCHEDULED",
        "matchDateUtc": "2027-02-01T00:00:00Z",
        "isUnknownKickOffTime": True,
        "home": {"officialName": "Inter"},
        "away": {"officialName": "Monza"},
        "stadiumName": "San Siro",
        "roundName": "Matchday 20",
        "homeScorePush": 0,
        "awayScorePush": 0,
    }, "https://api-sdp.legaseriea.it/match", "abc")

    assert fixture.publication_state == OFFICIAL_DATE_ONLY
    assert fixture.home_score == "0"
    assert fixture.venue == "San Siro"


def test_liga_portugal_parses_ical_event_and_date_only_placeholder():
    ics = "\r\n".join([
        "BEGIN:VCALENDAR",
        "X-WR-CALNAME:Liga Portugal 2026-2027: Liga Portugal Betclic",
        "BEGIN:VEVENT",
        "UID:uid-1",
        "DTSTART:20270321T000000Z",
        "SUMMARY:U. Leiria - SCU Torreense",
        "LOCATION:Estádio U. Leiria",
        "URL:https://www.ligaportugal.pt/match/1",
        "DESCRIPTION:Liga Portugal Betclic\\\\, jornada 27",
        "STATUS:CONFIRMED",
        "END:VEVENT",
        "END:VCALENDAR",
    ])
    event = _events(ics)[0]
    adapter = LigaPortugalScheduleAdapter(CONFIG, now_utc=NOW)
    fixture = adapter._normalize(event, "https://calendar.example/basic.ics", "abc")

    assert fixture.home_team == "U. Leiria"
    assert fixture.away_team == "SCU Torreense"
    assert fixture.round == "27"
    assert fixture.venue == "Estádio U. Leiria"
    assert fixture.publication_state == OFFICIAL_DATE_ONLY


def test_publication_calendar_waits_before_expected_date():
    state = classify_publication(
        kickoff_utc="2027-03-21T00:00:00Z",
        date_only=True,
        now_utc=NOW,
        expected_publication_after_days=30,
    )
    assert state == NOT_YET_EXPECTED_TO_BE_PUBLISHED


def test_collection_writes_ledger_only_and_reports_publication_states(tmp_path, monkeypatch):
    class FakeAdapter:
        def __init__(self, config, *, now_utc=None):
            self.config = config

        def collect(self):
            fixture = EFLScheduleAdapter(CONFIG, now_utc=NOW)._normalize({
                "id": "g1",
                "attributes": {
                    "kickOffDateUTC": "2026-12-18 20:00:00",
                    "TBC": None,
                    "matchPeriod": "PreMatch",
                    "homeTeam": {"name": "Home", "score": None},
                    "awayTeam": {"name": "Away", "score": None},
                },
                "links": {"self": "https://example.test/match/g1"},
            }, "abc")
            return OfficialScheduleResult(
                source_id="test-official",
                source_status="OFFICIAL_SOURCE_AVAILABLE",
                fixtures=[fixture],
                payloads=[RawPayload(url="https://example.test", body=b"{}")],
            )

    monkeypatch.setitem(collection.ADAPTERS, "fake", FakeAdapter)
    config_path = tmp_path / "sources.json"
    config_path.write_text(json.dumps({
        "schema_version": "official-competition-sources-v1",
        "sources": [{**CONFIG, "adapter": "fake", "publisher": "Test"}],
    }), encoding="utf-8")
    store = CsvStore(tmp_path / "data")

    report = collection.collect_official_schedules(
        config_path,
        store,
        raw_dir=tmp_path / "raw",
        output_dir=tmp_path / "out",
        now_utc=NOW,
    )

    assert report["summary"]["fixtures_seen"] == 1
    assert report["summary"]["canonical_writes"] is False
    assert store.read("fixtures") == []
    assert len(store.read("source_observations")) > 0
    assert report["sources"][0]["publication_states"] == {OFFICIAL_KICKOFF_PUBLISHED: 1}
    assert (tmp_path / "out" / "official_schedule_collection.json").is_file()


def test_registry_has_all_five_qualified_sources():
    config = json.loads(Path("config/official_competition_sources.json").read_text(encoding="utf-8"))
    sources = {source["source_id"]: source for source in config["sources"]}

    assert set(sources) == {
        "efl-official", "laliga-official", "lfp-official",
        "lega-serie-a-official", "liga-portugal-official",
    }
    assert all(source["qualification_status"] == "QUALIFIED" for source in sources.values())
