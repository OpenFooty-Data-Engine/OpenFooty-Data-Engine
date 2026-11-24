import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
OVERLAY_PATH = ROOT / "data" / "corrections" / "openfootball_serie_a_matchday13_2026-11-24.json"
SCHEMA_PATH = ROOT / "schemas" / "openfootball_serie_a_schedule_overlay.v1.schema.json"

EXPECTED = {
    120: ("US Sassuolo Calcio", "SSC Napoli", "2026-11-29", "15:00", "2026-11-29T14:00:00Z"),
    121: ("Cagliari Calcio", "AC Milan", "2026-11-30", "20:45", "2026-11-30T19:45:00Z"),
    122: ("Como 1907", "Juventus FC", "2026-11-29", "20:45", "2026-11-29T19:45:00Z"),
    123: ("AS Roma", "AC Monza", "2026-11-29", "18:00", "2026-11-29T17:00:00Z"),
    124: ("Frosinone Calcio", "Parma Calcio 1913", "2026-11-28", "15:00", "2026-11-28T14:00:00Z"),
    125: ("Torino FC", "SS Lazio", "2026-11-28", "18:00", "2026-11-28T17:00:00Z"),
    126: ("Venezia FC", "Bologna FC 1909", "2026-11-27", "20:45", "2026-11-27T19:45:00Z"),
    127: ("US Lecce", "Atalanta BC", "2026-11-30", "18:30", "2026-11-30T17:30:00Z"),
    128: ("Udinese Calcio", "ACF Fiorentina", "2026-11-29", "12:30", "2026-11-29T11:30:00Z"),
    129: ("FC Internazionale Milano", "Genoa CFC", "2026-11-28", "20:45", "2026-11-28T19:45:00Z"),
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_serie_a_matchday13_overlay_matches_all_ten_openfootball_rows():
    overlay = load_json(OVERLAY_PATH)
    assert len(overlay["rows"]) == 10
    assert [row["source_row_index"] for row in overlay["rows"]] == list(range(120, 130))
    for row in overlay["rows"]:
        home, away, date, time, utc = EXPECTED[row["source_row_index"]]
        assert (row["source_home_team"], row["source_away_team"]) == (home, away)
        assert row["source_date"] == "2026-11-29"
        assert row["source_time"] is None
        assert row["official_date"] == date
        assert row["official_local_time"] == time
        assert row["official_kickoff_utc"] == utc


def test_serie_a_local_times_convert_with_europe_rome_timezone():
    overlay = load_json(OVERLAY_PATH)
    for row in overlay["rows"]:
        local = datetime.fromisoformat(row["official_local_datetime"])
        assert local.tzinfo is not None
        assert local.tzinfo.utcoffset(local).total_seconds() == 3600
        converted = local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        assert converted == row["official_kickoff_utc"]
        assert local.astimezone(ZoneInfo("Europe/Rome")).utcoffset().total_seconds() == 3600


def test_serie_a_overlay_is_separate_and_does_not_mutate_openfootball_source():
    overlay = load_json(OVERLAY_PATH)
    assert overlay["source_artifact"]["repository"] == "openfootball/football.json"
    assert overlay["source_artifact"]["path"] == "2026-27/it.1.json"
    assert overlay["source_artifact"]["commit_sha"] == "e6744429ee395bc86f247348c6184bb08d4eb361"
    assert overlay["source_artifact"]["blob_sha"] == "6b8e10596db7df51f98cd81bb4ea03304e784a1f"
    assert overlay["source_artifact"]["license"] == "CC0-1.0"
    assert all(row["model_feature_overlay_only"] is True for row in overlay["rows"])
    assert all(row["raw_source_mutated"] is False for row in overlay["rows"])
    assert overlay["totals"]["rows_still_unverified"] == 0


def test_every_serie_a_overlay_row_has_first_party_liga_serie_a_evidence():
    overlay = load_json(OVERLAY_PATH)
    for row in overlay["rows"]:
        assert row["official_schedule_url"].startswith("https://www.legaseriea.it/serie-a/news/")
        assert row["official_evidence"]
        assert row["verification_status"] == "OFFICIAL_SCHEDULE_VERIFIED"


def test_serie_a_overlay_validates_against_schema():
    schema = load_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(load_json(OVERLAY_PATH))


def test_eight_competition_diagnostic_reduces_unverified_count_to_championship_only():
    diagnostic = load_json(
        ROOT / "diagnostics" / "openfootball_eight_competition_official_reconciliation_2026-11-23.json"
    )
    assert diagnostic["totals"]["source_rows_examined"] == 90
    assert diagnostic["totals"]["officially_compared_rows"] == 79
    assert diagnostic["totals"]["officially_unverified_rows"] == 11
    assert diagnostic["totals"]["official_timezone_overlays"] == 10
    assert diagnostic["totals"]["official_efl_match_centre_verified_rows"] == 8
    assert diagnostic["by_competition"]["it-serie-a"]["officially_compared"] == 12
    assert diagnostic["by_competition"]["it-serie-a"]["unverified"] == 0
    assert diagnostic["by_competition"]["eng-championship"]["unverified"] == 11
