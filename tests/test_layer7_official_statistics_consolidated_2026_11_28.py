import json
import re
from pathlib import Path

BASELINE_REPORT = (\n    Path(__file__).resolve().parents[1]\n    / "data"\n    / "verification"\n    / "datasportsapi_official_statistics_consolidated_2026-11-27.json"\n)\n\nREPORT = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "verification"
    / "datasportsapi_official_statistics_consolidated_2026-11-28.json"
)


def test_official_statistics_sample_reaches_fixture_and_competition_target():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    scope = report["scope"]

    assert scope["total_fixtures"] >= scope["target_completed_fixtures"]
    baseline = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    baseline_competitions = {row["competition"] for row in baseline["fixtures"]}
    added_competitions = {row["competition"] for row in report["fixtures"]}
    assert scope["unique_competitions"] == len(baseline_competitions | added_competitions)
    assert scope["unique_competitions"] == 9
    assert scope["total_fixtures"] >= scope["target_completed_fixtures"]
    assert scope["unique_competitions"] >= scope["target_competitions"]
    assert scope["added_fixtures"] == 5
    assert len(report["fixtures"]) == scope["added_fixtures"]


def test_added_fixture_metrics_and_denominators_reconcile():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    fixture_totals = report["added_fixture_totals"]

    sums = {
        "comparison_records": 0,
        "exact_records": 0,
        "rounded_records": 0,
        "conflicting_records": 0,
        "scalar_values": 0,
        "exact_scalar_values": 0,
        "rounded_scalar_values": 0,
        "conflicting_scalar_values": 0,
    }

    event_ids = set()
    for fixture in report["fixtures"]:
        event_id = fixture["provider_event_id"]
        assert event_id not in event_ids
        event_ids.add(event_id)

        assert re.fullmatch(r"[0-9a-f]{64}", fixture["raw_sha256"])
        assert fixture["official_match_statistics_url"].startswith("https://")
        assert fixture["official_schedule_url"].startswith("https://")
        assert fixture["score"]
        assert fixture["kickoff_utc"].endswith("Z")
        assert fixture["comparison_records"] == len(fixture["metrics"])

        status_counts = {
            "EXACT": 0,
            "ROUNDED": 0,
            "CONFLICT": 0,
        }
        for metric in fixture["metrics"]:
            assert len(metric["provider"]) == 2
            assert len(metric["official"]) == 2
            assert metric["metric_key"] != "expectedGoals"
            status_counts[metric["status"]] += 1

        assert fixture["exact_records"] == status_counts["EXACT"]
        assert fixture["rounded_records"] == status_counts["ROUNDED"]
        assert fixture["conflicting_records"] == status_counts["CONFLICT"]
        assert fixture["scalar_values"] == 2 * fixture["comparison_records"]
        assert fixture["exact_scalar_values"] == 2 * fixture["exact_records"]
        assert fixture["rounded_scalar_values"] == 2 * fixture["rounded_records"]
        assert fixture["conflicting_scalar_values"] == 2 * fixture["conflicting_records"]

        for key in sums:
            sums[key] += fixture[key]

    assert sums == fixture_totals


def test_consolidated_totals_include_previous_baseline():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    baseline = report["scope"]["previous_consolidated_baseline"]
    added = report["added_fixture_totals"]
    totals = report["totals"]

    mapping = {
        "comparison_records": "comparison_records",
        "exact_records": "exact_records",
        "rounded_records": "rounded_records",
        "conflicting_records": "conflict_records",
        "scalar_values": "scalar_values",
        "exact_scalar_values": "exact_scalar_values",
        "rounded_scalar_values": "rounded_scalar_values",
        "conflicting_scalar_values": "conflicting_scalar_values",
    }
    for total_key, baseline_key in mapping.items():
        assert totals[total_key] == baseline[baseline_key] + added[total_key]

    assert (
        totals["exact_records"]
        + totals["rounded_records"]
        + totals["conflicting_records"]
        == totals["comparison_records"]
    )
    assert (
        totals["exact_scalar_values"]
        + totals["rounded_scalar_values"]
        + totals["conflicting_scalar_values"]
        == totals["scalar_values"]
    )


def test_conflicts_and_model_readiness_are_fail_closed():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    controls = report["controls"]

    assert report["totals"]["conflicting_records"] == 8
    assert report["totals"]["conflicting_scalar_values"] == 13
    assert controls["raw_provider_values_changed"] is False
    assert controls["conflicts_auto_corrected"] is False
    assert controls["missing_values_imputed"] is False
    assert controls["canonical_ingestion"] is False
    assert controls["provider_promotion"] is False
    assert controls["training_use"] is False
    assert controls["prediction_use"] is False
    assert controls["model_weights_changed"] is False
    assert controls["xg_metric_qualified"] is False
