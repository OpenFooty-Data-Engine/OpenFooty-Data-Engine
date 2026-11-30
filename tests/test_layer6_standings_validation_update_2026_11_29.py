import json
from pathlib import Path

REPORT = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "verification"
    / "layer6_standings_validation_update_2026-11-29.json"
)


def test_layer6_comparison_sets_keep_distinct_temporal_and_field_denominators():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    sets = {row["id"]: row for row in report["comparison_sets"]}

    assert sets["same_date_official"]["rows"] == 42
    assert sets["same_date_official"]["exact"] == 42
    assert sets["same_date_official"]["conflicts"] == 0

    expansion = sets["official_expansion"]
    assert expansion["rows"] == 52
    assert expansion["direct_exact"] == 49
    assert expansion["adjudicated_rows"] == 3
    assert expansion["unresolved_rows_after_adjudication"] == 0

    assert sets["spfl_spl_expansion"]["rows"] == 18
    assert sets["spfl_spl_expansion"]["exact"] == 18
    assert sets["uefa_europa"]["exact_rows"] == 20
    assert sets["uefa_europa"]["exact_field_values"] == 180
    assert sets["premier_league_full_table"]["exact_rows"] == 20
    assert sets["premier_league_full_table"]["exact_field_values"] == 80
    assert sets["older_laliga_context"]["counted_in_same_date_denominator"] is False

    assert report["cross_set_aggregation"]["performed"] is False


def test_layer6_adjudications_are_explicit_and_layer_remains_partial():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    adjudications = report["adjudications"]

    assert len(adjudications) == 3
    assert {row["status"] for row in adjudications} == {
        "RESOLVED_EXACT",
        "RESOLVED_ROW_AND_RULE_CONSISTENT",
    }
    assert report["provider_snapshot"]["upstream_per_record_lineage"] == "UNRESOLVED"
    assert report["decision"]["layer6_status"] == "PARTIAL"
    assert report["decision"]["three_laliga_hypermotion_discrepancies_resolved"] is True
    assert report["decision"]["source_promoted"] is False
    assert report["decision"]["canonical_ingestion"] is False
    assert report["decision"]["training_enabled"] is False
    assert report["decision"]["prediction_enabled"] is False
    assert report["decision"]["model_weights_changed"] is False
    assert report["decision"]["raw_provider_observations_modified"] is False
