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
