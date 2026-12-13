import json
from pathlib import Path


def test_layer6_consolidation_keeps_temporal_and_scope_denominators_separate():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/layer6_standings_validation_consolidated_2026-11-28.json"
        ).read_text(encoding="utf-8")
    )

    sets = {item["audit_file"]: item for item in audit["comparison_sets"]}
    assert len(sets) == 6
    assert audit["cross_set_aggregation"]["performed"] is False
    assert audit["cross_set_aggregation"]["same_date_rows"] == 42
    assert audit["cross_set_aggregation"]["same_date_exact_rows"] == 42
    assert audit["cross_set_aggregation"]["same_date_conflicts"] == 0

    expansion = sets[
        "data/verification/datasportsapi_standings_official_expansion_2026-11-27.json"
    ]
    assert expansion["rows_compared"] == 52
    assert expansion["exact_rows"] == 49
    assert expansion["conflicts"] == 3
    assert {item["team"] for item in expansion["unresolved_conflicts"]} == {
        "Albacete BP",
        "R. Sociedad B",
        "AD Ceuta FC",
    }

    europa = sets[
        "data/verification/datasportsapi_uefa_europa_standings_official_2026-11-27.json"
    ]
    assert europa["field_values_compared"] == 180
    assert europa["exact_field_values"] == 180
    assert "middle 16 positions were not compared" in " ".join(europa["limitations"]).lower()

    assert audit["decision"]["layer6_status"] == "PARTIAL"
    assert audit["decision"]["standings_feature_activated"] is False
    assert audit["decision"]["canonical_ingestion"] is False
    assert audit["decision"]["prediction_enabled"] is False



def test_layer6_superseding_update_preserves_separate_evidence_sets_and_partial_status():
    root = Path(__file__).parents[1]
    update = json.loads(
        (
            root
            / "data/verification/layer6_standings_validation_update_2026-11-29.json"
        ).read_text(encoding="utf-8")
    )

    assert update["season_scope"] == "2026/27"
    assert update["provider_snapshot"]["upstream_per_record_lineage"] == "UNRESOLVED"

    sets = {item["id"]: item for item in update["comparison_sets"]}
    assert sets["same_date_official"]["rows"] == 42
    assert sets["same_date_official"]["exact"] == 42
    assert sets["official_expansion"]["rows"] == 52
    assert sets["official_expansion"]["direct_exact"] == 49
    assert sets["official_expansion"]["adjudicated_rows"] == 3
    assert sets["spfl_spl_expansion"]["rows"] == 18
    assert sets["uefa_europa"]["field_values"] == 180
    assert sets["premier_league_full_table"]["field_values"] == 80
    assert sets["older_laliga_context"]["counted_in_same_date_denominator"] is False

    assert update["cross_set_aggregation"]["performed"] is False
    assert {
        item["team"] for item in update["adjudications"]
    } == {"Albacete BP", "AD Ceuta FC", "Real Sociedad B"}
    assert all(
        item["status"] in {"RESOLVED_EXACT", "RESOLVED_ROW_AND_RULE_CONSISTENT"}
        for item in update["adjudications"]
    )

    decision = update["decision"]
    assert decision["layer6_status"] == "PARTIAL"
    assert decision["three_laliga_hypermotion_discrepancies_resolved"] is True
    assert decision["source_promoted"] is False
    assert decision["canonical_ingestion"] is False
    assert decision["training_enabled"] is False
    assert decision["prediction_enabled"] is False
    assert decision["model_weights_changed"] is False
    assert decision["raw_provider_observations_modified"] is False
