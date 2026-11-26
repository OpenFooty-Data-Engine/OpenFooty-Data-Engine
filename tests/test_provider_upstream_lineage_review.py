import json
from pathlib import Path


def test_provider_lineage_review_keeps_all_sources_provisional():
    path = Path(__file__).parents[1] / "docs/provider_upstream_lineage_review.v1.json"
    review = json.loads(path.read_text(encoding="utf-8"))

    assert review["schema_version"] == 1
    assert review["review_id"] == "provider-upstream-lineage-review-2026-11-26"
    providers = {item["provider"]: item for item in review["providers"]}
    assert set(providers) == {"datasportsapi", "highlightly", "football_data"}

    expected = {
        "datasportsapi": "NOT_DISCLOSED_PER_RECORD",
        "highlightly": "MIXED_INPUTS_DISCLOSED_NO_PER_MATCH_LINEAGE",
        "football_data": "MULTIPLE_UPSTREAMS_DISCLOSED_NO_PER_MATCH_MAPPING",
    }
    for provider, status in expected.items():
        item = providers[provider]
        assert item["upstream_lineage_status"] == status
        assert item["evidence"]
        assert all(entry["url"].startswith("https://") for entry in item["evidence"])

    assessment = review["project_assessment"]
    assert assessment["provider_level_retrieval_provenance"] == "CAPTURED"
    assert assessment["per_record_upstream_lineage"] == "NOT_ESTABLISHED_FOR_ANY_REVIEWED_PROVIDER"
    assert assessment["provider_independence"] == "NOT_ESTABLISHED"
    assert assessment["promotion_authorized"] is False
    assert assessment["prediction_readiness_authorized"] is False
