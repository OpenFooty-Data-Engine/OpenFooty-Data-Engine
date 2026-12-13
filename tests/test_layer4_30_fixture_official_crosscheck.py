import json
from collections import Counter
from pathlib import Path


def test_layer4_official_30_fixture_report_has_consistent_denominators():
    report_path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "layer4_30_fixture_official_crosscheck_2026-11-29.json"
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    rows = report["fixtures"]
    summary = report["summary"]

    assert len(rows) == 30
    assert summary["official_fixture_identity_confirmed"] == len(rows)
    assert summary["official_kickoff_time_verified"] == 29
    assert summary["broadcaster_kickoff_time_only"] == 1
    assert summary["football_data_org_utc_time_matches_official"] == 29
    assert summary["football_data_org_utc_time_matches_official_or_broadcast"] == 30
    assert all(row[4] and row[5] and row[13] for row in rows)

    assert Counter(row[0] for row in rows) == {
        "eng-pl": 15,
        "de-bundesliga": 9,
        "eng-championship": 4,
        "fr-ligue-1": 1,
        "it-serie-a": 1,
    }
    assert Counter(row[11] for row in rows) == {
        "match": 9,
        "broadcaster_match": 1,
        "mismatch": 12,
        "missing": 8,
    }
    assert sum(row[9] is not None for row in rows) == 12
    assert sum(row[10] is not None for row in rows) == 22
    assert rows[0][6] is None
    assert rows[0][13] == "efl_2026-11-27"
    assert rows[0][14] == "sky_sports_2026-11-29"
    assert summary["openfootball_clock_matches"] == 9
    assert summary["openfootball_clock_broadcaster_only"] == 1
    assert summary["openfootball_clock_mismatches"] == 12
    assert summary["openfootball_clock_missing"] == 8
    assert summary["canonical_ingestion"] is False
    assert summary["provider_promotion"] is False
    assert summary["prediction_use_enabled"] is False
