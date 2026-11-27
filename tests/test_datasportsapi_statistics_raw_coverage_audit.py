import json
from pathlib import Path


def test_datasportsapi_raw_statistics_coverage_audit_is_provenance_complete():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_statistics_raw_coverage_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["source_artifact"]["artifact_sha256"] == "sha256:ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba"
    assert audit["decision"] == "PASS_RAW_SCHEMA_AND_COVERAGE_ACCOUNTING_ONLY"
    assert audit["summary"] == {
        "fixtures": 11,
        "competitions": 11,
        "http_200_responses": 11,
        "raw_payload_hashes_verified": 11,
        "periods_per_fixture": ["all", "period1", "period2"],
        "groups_per_fixture": 21,
        "metric_items": 1433,
        "unique_metric_keys": 50,
        "home_values_present": 1433,
        "away_values_present": 1433,
        "fixtures_with_metric_entries": 11,
    }
    assert len(audit["fixture_rows"]) == 11
    assert len({row["provider_event_id"] for row in audit["fixture_rows"]}) == 11
    assert all(row["raw_hash_verified"] and len(row["sha256"]) == 64 for row in audit["fixture_rows"])
    assert len(audit["field_coverage"]) == 50
    assert all(row["fixtures_total"] == 11 for row in audit["field_coverage"])
    assert audit["report_reconciliation"]["legacy_report_summary"]["statistic_entries"] == 0
    assert audit["model_readiness"] == {
        "canonical_ingestion": False,
        "analytics_feature_ready": False,
        "training": False,
        "prediction": False,
    }
