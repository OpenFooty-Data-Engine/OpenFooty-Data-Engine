import json
from pathlib import Path


def test_source_activity_matrix_keeps_rights_and_lineage_separate():
    root = Path(__file__).parents[1]
    matrix = json.loads(
        (root / "data/source_activity_decisions_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert matrix["decision_summary"]["providers_reviewed"] == 4
    assert matrix["decision_summary"]["providers_with_upstream_lineage_established"] == 0
    assert matrix["decision_summary"]["providers_approved_for_new_collection"] == 0
    assert matrix["decision_summary"]["providers_approved_for_canonical_ingestion"] == 0
    assert matrix["decision_summary"]["providers_approved_for_model_training_or_prediction"] == 0
    assert matrix["decision_summary"]["provider_api_calls_made_during_review"] == 0
    assert matrix["decision_summary"]["sources_approved_for_bounded_quarantine_collection"] == 4
    assert matrix["global_decisions"]["additional_manual_provider_api_calls_now"] is False
    assert matrix["global_decisions"]["scheduled_provider_workflow"].startswith("UNCHANGED")
    assert len(matrix["policy_basis"]["unresolved_text_ambiguities"]) >= 5

    sources = {source["source_id"]: source for source in matrix["sources"]}
    assert set(sources) == {
        "datasportsapi",
        "highlightly",
        "football_data",
        "football-charts-free-api",
    }
    for source in sources.values():
        assert source["existing_observations"].startswith("QUARANTINE_ONLY")
        assert source["upstream_lineage"] == "NOT_ESTABLISHED"
        assert source["canonical_ingestion"] == "HELD"
        assert source["model_training_and_prediction"] == "HELD"

    for source_id in ("datasportsapi", "highlightly"):
        assert sources[source_id]["new_collection_and_retention"] == "ASSESSMENT_REQUIRED"
    assert sources["football_data"]["new_collection_and_retention"].startswith(
        "QUARANTINE_ONLY"
    )
    assert sources["football-charts-free-api"]["new_collection_and_retention"].startswith(
        "QUARANTINE_ONLY"
    )
