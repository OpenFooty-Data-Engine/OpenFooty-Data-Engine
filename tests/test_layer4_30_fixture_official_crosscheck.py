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
    assert summary["football_data_org_utc_time_matches_official"] == len(rows)
    assert all(row[4] and row[5] and row[13] for row in rows)

    assert Counter(row[0] for row in rows) == {
        "eng-pl": 15,
        "de-bundesliga": 9,
        "eng-championship": 4,
        "fr-ligue-1": 1,
        "it-serie-a": 1,
    }
    assert Counter(row[11] for row in rows) == {
        "match": 10,
        "mismatch": 12,
        "missing": 8,
    }
    assert sum(row[9] is not None for row in rows) == 12
    assert sum(row[10] is not None for row in rows) == 22
    assert summary["openfootball_clock_matches"] == 10
    assert summary["openfootball_clock_mismatches"] == 12
    assert summary["openfootball_clock_missing"] == 8
    assert summary["canonical_ingestion"] is False
    assert summary["provider_promotion"] is False
    assert summary["prediction_use_enabled"] is False
