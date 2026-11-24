import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "diagnostics" / "openfootball_efl_matchday17_tuesday_verification_2026-11-24.json"
SCHEMA_PATH = ROOT / "schemas" / "openfootball_efl_schedule_verification.v1.schema.json"
AUDIT_PATH = ROOT / "diagnostics" / "openfootball_eight_competition_official_reconciliation_2026-11-23.json"

EXPECTED = {
    192: ("Cardiff City FC", "Preston North End FC", "19:45", True),
    193: ("Middlesbrough FC", "Swansea City AFC", "19:45", True),
    194: ("Portsmouth FC", "West Ham United FC", "19:45", True),
    195: ("Sheffield United FC", "Southampton FC", "19:45", True),
    196: ("Charlton Athletic FC", "Lincoln City FC", "19:45", True),
    197: ("Bristol City FC", "Wrexham AFC", "19:45", True),
    198: ("Norwich City FC", "Queens Park Rangers FC", "19:45", True),
    199: ("Wolverhampton Wanderers FC", "Derby County FC", "20:00", False),
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_efl_matchday17_tuesday_verifies_all_eight_ordered_fixtures():
    report = load_json(REPORT_PATH)
    assert len(report["rows"]) == 8
    assert [row["source_row_index"] for row in report["rows"]] == list(range(192, 200))
    for row in report["rows"]:
        home, away, time, previously_unverified = EXPECTED[row["source_row_index"]]
        assert (row["source_home_team"], row["source_away_team"]) == (home, away)
        assert row["source_date"] == "2026-11-24"
        assert row["source_time"] == time
        assert row["official_date"] == "2026-11-24"
        assert row["official_time"] == time
        assert row["previously_unverified"] is previously_unverified
        assert row["correction_required"] is False
        assert row["raw_source_mutated"] is False


def test_efl_local_kickoffs_convert_with_europe_london_timezone():
    report = load_json(REPORT_PATH)
    for row in report["rows"]:
        local = datetime.fromisoformat(f"{row['official_date']}T{row['official_time']}:00").replace(
            tzinfo=ZoneInfo("Europe/London")
        )
        assert local.utcoffset().total_seconds() == 0
        converted = local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        assert converted == row["official_kickoff_utc"]


def test_efl_verification_uses_only_first_party_match_centre():
    report = load_json(REPORT_PATH)
    assert report["official_match_centre_url"] == "https://www.efl.com/match-centre/g2647351"
    assert all(
        row["official_match_centre_url"] == report["official_match_centre_url"]
        and row["verification_status"] == "OFFICIAL_EFL_MATCH_CENTRE_VERIFIED"
        for row in report["rows"]
    )


def test_efl_report_validates_and_reduces_unverified_championship_rows():
    report = load_json(REPORT_PATH)
    schema = load_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(report)
    audit = load_json(AUDIT_PATH)
    assert audit["totals"]["officially_compared_rows"] == 79
    assert audit["totals"]["officially_unverified_rows"] == 11
    assert audit["by_competition"]["eng-championship"]["officially_compared"] == 13
    assert audit["by_competition"]["eng-championship"]["unverified"] == 11
