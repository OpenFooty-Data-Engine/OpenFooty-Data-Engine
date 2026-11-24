import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "diagnostics" / "openfootball_efl_matchday17_wednesday_club_verification_2026-11-24.json"
SCHEMA_PATH = ROOT / "schemas" / "openfootball_efl_club_schedule_verification.v1.schema.json"
AUDIT_PATH = ROOT / "diagnostics" / "openfootball_eight_competition_official_reconciliation_2026-11-23.json"

EXPECTED = {
    201: ("Bolton Wanderers FC", "West Bromwich Albion FC"),
    202: ("Burnley FC", "Birmingham City FC"),
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_two_efl_wednesday_club_pages_verify_matchday17_rows():
    report = load_json(REPORT_PATH)
    assert len(report["rows"]) == 2
    assert [row["source_row_index"] for row in report["rows"]] == [201, 202]
    for row in report["rows"]:
        assert (row["source_home_team"], row["source_away_team"]) == EXPECTED[row["source_row_index"]]
        assert row["source_date"] == row["official_date"] == "2026-11-25"
        assert row["source_time"] == row["official_time"] == "19:45"
        assert row["official_kickoff_utc"] == "2026-11-25T19:45:00Z"
        assert row["official_timezone"] == "Europe/London"
        assert row["previously_unverified"] is True
        assert row["correction_required"] is False
        assert row["raw_source_mutated"] is False
        assert row["official_source_urls"]
        assert all(url.startswith("https://www.bwfc.co.uk/") or url.startswith("https://www.burnleyfootballclub.com/") for url in row["official_source_urls"])


def test_efl_wednesday_local_time_converts_to_utc():
    report = load_json(REPORT_PATH)
    for row in report["rows"]:
        local = datetime.fromisoformat(f"{row['official_date']}T{row['official_time']}:00").replace(
            tzinfo=ZoneInfo("Europe/London")
        )
        assert local.utcoffset().total_seconds() == 0
        assert local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") == row["official_kickoff_utc"]


def test_efl_wednesday_report_schema_and_remaining_count():
    report = load_json(REPORT_PATH)
    schema = load_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(report)
    audit = load_json(AUDIT_PATH)
    assert audit["totals"]["officially_compared_rows"] == 81
    assert audit["totals"]["officially_unverified_rows"] == 9
    assert audit["by_competition"]["eng-championship"]["officially_compared"] == 15
    assert audit["by_competition"]["eng-championship"]["unverified"] == 9
