import json
from pathlib import Path

REPORT = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "verification"
    / "datasportsapi_fixture_statistics_raw_structure_audit_2026-11-29.json"
)


def test_fixture_statistics_structure_and_raw_provenance_are_consistent():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    structure = report["structure"]
    assert report["decision"] == "ONE_FIXTURE_STRUCTURAL_OBSERVATION_ONLY; LAYER_7_REMAINS_IN_PROGRESS"
    assert report["source"]["workflow_run_id"] == 46268854071
    assert report["source"]["artifact_id"] == 15313540665
    assert report["fixture"]["provider_event_id"] == "1221779"
    assert report["fixture"]["kickoff_utc"].endswith("Z")
    assert structure["statistic_entries"] == 130
    assert structure["unique_statistic_fields"] == 46
    assert len(structure["fields"]) == 46
    assert structure["periods"] == {"all": 50, "period1": 40, "period2": 40}
    assert sum(structure["groups"].values()) == 130
    assert structure["kinds"] == {"value": 111, "ratio": 19}
    assert sum(structure["higher_is"].values()) == 130
    assert structure["home_away_missing_values"] == 0
    assert structure["ratio_entries_with_both_denominators"] == 19
    assert structure["duplicate_period_group_metric_keys"] == 0
    assert report["request_budget"]["requests_attempted"] == 2
    assert report["request_budget"]["statistics_responses_observed"] == 1
    assert report["request_budget"]["stop_reason"] == "STOPPED_HTTP_429_NO_RETRY"
    assert report["validation"]["official_match_statistics_comparison_performed"] is False
    assert report["validation"]["canonical_ingestion"] is False
    assert report["validation"]["training_use"] is False
    assert report["validation"]["prediction_use"] is False


def test_injuries_and_provider_period_labels_are_not_promoted_to_feature_semantics():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    structure = report["structure"]
    assert "injuries" in structure["fields"]
    assert structure["higher_is"]["missing"] == 1
    assert any("Layer 8" in note for note in structure["notes"])
    assert report["fixture"]["provider_season_id"] is None
    assert report["limitations"]
