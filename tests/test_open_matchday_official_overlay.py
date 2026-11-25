import json
from datetime import datetime, timedelta
from pathlib import Path

from openfooty.open_matchday_quarantine import SEASON, _fixture_id

ROOT = Path(__file__).resolve().parents[1]
OVERLAY_PATH = ROOT / "data" / "corrections" / "open_matchday_official_kickoff_overlay_2026-11-26.json"


def _minutes(value):
    hour, minute = map(int, value.split(":"))
    return hour * 60 + minute


def _iso_utc(date_value, minutes):
    day = datetime.strptime(date_value, "%Y-%m-%d")
    return (day + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_official_overlay_has_47_unique_fixture_records_across_five_competitions():
    payload = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    records = payload["records"]
    assert payload["summary"]["fixture_count"] == 47
    assert payload["summary"]["ordered_pairings_matched"] == 47
    assert payload["summary"]["official_kickoff_matches"] == 47
    assert len(records) == 47
    assert len({row["fixture_id"] for row in records}) == 47
    assert len({row["competition_id"] for row in records}) == 5
    assert all(row["raw_source_mutated"] is False for row in records)


def test_overlay_fixture_ids_match_the_quarantine_parser_identity_contract():
    payload = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    for row in payload["records"]:
        expected = _fixture_id(
            row["competition_id"],
            row["home_team"],
            row["away_team"],
        )
        assert row["fixture_id"] == expected
        assert row["season"] == SEASON


def test_official_timezone_and_fixed_source_clock_resolve_to_same_utc_instant():
    payload = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    for row in payload["records"]:
        official_local = row["official_kickoff_local"]
        local_date, local_time = official_local.split("T")
        local_minutes = _minutes(local_time[:5])
        official_utc = _iso_utc(
            local_date,
            local_minutes - row["official_timezone_offset_minutes"],
        )
        source_utc = _iso_utc(
            row["source_date"],
            _minutes(row["source_time"]) - 60,
        )
        assert row["kickoff_utc"] == official_utc
        assert row["kickoff_utc"] == source_utc
        assert row["source_time_minus_official_local_minutes"] == (
            _minutes(row["source_time"]) - local_minutes
        )


def test_overlay_preserves_provenance_and_does_not_authorize_model_or_external_use():
    payload = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
    assert payload["publisher_commit"] == "968bc4fdb0adfd2a412962793b59fda2c39bdfd9"
    assert payload["summary"]["source_clock_fixed_offset_minutes"] == 60
    assert "upstream lineage" in " ".join(payload["limitations"]).lower()
    assert all(row["official_source_url"].startswith("https://") for row in payload["records"])
    assert all(row["source_file_git_blob_sha"] for row in payload["records"])
