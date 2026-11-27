import json
from pathlib import Path

REPORT = (
    Path(__file__).resolve().parents[1]
    / "data/verification/datasportsapi_official_statistics_consolidated_2026-11-27.json"
)


def test_consolidated_fixture_and_competition_counts_are_unique():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    fixtures = report["fixtures"]
    identities = {
        (row["competition"], row["provider_event_id"], row["kickoff_utc"])
        for row in fixtures
    }
    assert len(fixtures) == 6
    assert len(identities) == len(fixtures)
    assert len({row["competition"] for row in fixtures}) == 6


def test_comparison_and_scalar_denominators_reconcile():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    summary = report["summary"]
    assert sum(row["comparison_records"] for row in report["fixtures"]) == 33
    assert sum(row["matched_records"] for row in report["fixtures"]) == 27
    assert sum(row["exact_records"] for row in report["fixtures"]) == 26
    assert sum(row["rounded_match_records"] for row in report["fixtures"]) == 1
    assert sum(row["conflicting_records"] for row in report["fixtures"]) == 6
    assert sum(row["scalar_values"] for row in report["fixtures"]) == 61
    assert sum(row["exact_scalar_values"] for row in report["fixtures"]) == 50
    assert sum(row["rounded_match_scalar_values"] for row in report["fixtures"]) == 2
    assert sum(row["conflicting_scalar_values"] for row in report["fixtures"]) == 9
    assert summary["comparison_records"] == 33
    assert summary["scalar_values_compared"] == 61
    assert (
        summary["exact_scalar_values"]
        + summary["rounded_match_scalar_values"]
        + summary["conflicting_scalar_values"]
        == summary["scalar_values_compared"]
    )


def test_raw_evidence_hashes_and_official_sources_are_present():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    for fixture in report["fixtures"]:
        assert fixture["provider_event_id"]
        assert fixture["kickoff_utc"].endswith("Z")
        assert len(fixture["raw_sha256"]) == 64
        assert fixture["source_reports"]
        assert fixture["official_sources"]
    assert report["model_readiness"] == {
        "canonical_ingestion": False,
        "analytics_feature_ready": False,
        "training": False,
        "scoring": False,
        "prediction": False,
    }
