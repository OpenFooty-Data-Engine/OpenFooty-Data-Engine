import json
from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.field_provenance import AUTHORITY_OFFICIAL
from openfooty.venue_backfill import backfill_official_venues


def _store(tmp_path: Path) -> CsvStore:
    store = CsvStore(tmp_path)
    store.write_many_atomic(
        {
            "teams": [
                {"team_id": "t1", "name": "FC Barcelona", "country": "Spain"},
                {"team_id": "t2", "name": "Real Sociedad", "country": "Spain"},
            ],
            "fixtures": [
                {
                    "fixture_id": "f1",
                    "competition_id": "es-laliga",
                    "season_id": "es-laliga:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t2",
                    "kickoff_date": "2026-12-20",
                    "kickoff_time_local": "20:00",
                    "kickoff_timezone": "Europe/Madrid",
                    "venue": "",
                    "status": "scheduled",
                }
            ],
        }
    )
    return store


def _observation(
    store: CsvStore,
    *,
    source_id: str = "laliga-official",
    venue: str = "Camp Nou",
) -> None:
    base = {
        "dataset": "fixtures",
        "entity_key": "esp-la-liga|2026-12-20|barcelona|real sociedad",
        "source_id": source_id,
        "source_url": "https://www.laliga.com/en-GB/match/laliga-easports/2026-27/barcelona-real-sociedad",
        "source_record_id": f"{source_id}-record-1",
        "retrieved_at_utc": "2026-12-16T00:00:00Z",
    }
    rows = [
        {**base, "field_name": "competition_id", "observed_value": "esp-la-liga"},
        {**base, "field_name": "home_team", "observed_value": "Barcelona"},
        {**base, "field_name": "away_team", "observed_value": "Real Sociedad"},
        {**base, "field_name": "kickoff_date", "observed_value": "2026-12-20"},
        {**base, "field_name": "venue", "observed_value": venue},
    ]
    existing = store.read("source_observations")
    store.write("source_observations", [*existing, *rows])


def _aliases(tmp_path: Path) -> Path:
    path = tmp_path / "aliases.json"
    path.write_text(
        json.dumps(
            {
                "aliases": [
                    {"provider_name": "Barcelona", "canonical_display_name": "FC Barcelona"},
                    {"provider_name": "Real Sociedad", "canonical_display_name": "Real Sociedad"},
                ]
            }
        ),
        encoding="utf-8",
    )
    return path


def test_backfill_fills_empty_venue_from_official_observation(tmp_path):
    store = _store(tmp_path)
    _observation(store)

    report = backfill_official_venues(
        store, aliases_path=_aliases(tmp_path), generated_at_utc="2026-12-16T00:00:00Z"
    )

    assert report["summary"]["filled"] == 1
    assert store.read("fixtures")[0]["venue"] == "Camp Nou"
    provenance = store.read("fixture_field_provenance")
    assert provenance[-1]["field_name"] == "venue"
    assert provenance[-1]["authority_class"] == AUTHORITY_OFFICIAL


def test_backfill_skips_conflicting_venue_values(tmp_path):
    store = _store(tmp_path)
    _observation(store, source_id="laliga-official", venue="Camp Nou")
    _observation(store, source_id="other-official", venue="Estadi Olimpic")

    report = backfill_official_venues(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_conflicting_venue"] == 1
    assert store.read("fixtures")[0]["venue"] == ""


def test_backfill_requires_an_official_source(tmp_path):
    store = _store(tmp_path)
    _observation(store, source_id="football-charts-free-api")

    report = backfill_official_venues(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_no_official_source"] == 1
    assert store.read("fixtures")[0]["venue"] == ""
