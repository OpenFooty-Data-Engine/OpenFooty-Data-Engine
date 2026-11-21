from openfooty.source_lineage import validate_source_lineage_registry
import pytest


def packet():
    return {
        "cases": [
            {
                "fixture": {"home_team_name": "Home", "away_team_name": "Away"},
                "field_results": {
                    "status": {
                        "outcome": "match",
                        "evidence": [
                            {
                                "source_id": "secondary",
                                "source_family_id": "family-secondary",
                                "url": "https://secondary.example/event",
                            },
                            {
                                "source_id": "primary",
                                "source_family_id": "family-primary",
                                "url": "https://primary.example/event",
                            },
                        ],
                    }
                },
            }
        ]
    }


def registry():
    return {
        "source_family_splits": [],
        "source_relationships": [
            {
                "relationship_id": "secondary-primary",
                "child_source_id": "secondary",
                "child_source_family_id": "family-secondary",
                "parent_source_id": "primary",
                "parent_source_family_id": "family-primary",
                "relationship": "secondary_republication",
                "review_status": "verified",
                "scope_fields": ["status"],
                "evidence_urls": [
                    "https://secondary.example/event",
                    "https://primary.example/event",
                ],
                "basis": "The secondary source explicitly reproduces the primary source.",
            }
        ],
        "provider_independence": [
            {"source_family_id": "family-secondary", "status": "unknown"},
            {"source_family_id": "family-primary", "status": "unknown"},
        ],
        "scope": {
            "matched_case_count": 1,
            "evidence_observation_count": 2,
            "source_family_count": 2,
            "source_id_count": 2,
            "multi_source_case_count": 1,
        },
    }


def test_validates_field_scoped_secondary_republication_without_provider_promotion():
    result = validate_source_lineage_registry(packet(), registry())
    assert result["valid"] is True
    assert result["verified_public_source_relationship_count"] == 1
    assert result["verified_independent_from_provider_count"] == 0
    assert result["provider_independence_status"] == "unknown_for_all_observed_families"


def test_rejects_verified_relationship_without_parent_evidence_url():
    invalid = registry()
    invalid["source_relationships"][0]["evidence_urls"] = [
        "https://secondary.example/event"
    ]
    with pytest.raises(ValueError, match="parent-source URL"):
        validate_source_lineage_registry(packet(), invalid)


def test_rejects_provider_independence_promotion_without_provider_evidence():
    invalid = registry()
    invalid["provider_independence"][0]["status"] = "verified_independent"
    with pytest.raises(ValueError, match="cannot be promoted"):
        validate_source_lineage_registry(packet(), invalid)


def test_rejects_source_id_split_across_families():
    invalid_packet = packet()
    invalid_packet["cases"][0]["field_results"]["status"]["evidence"][1]["source_id"] = "secondary"
    with pytest.raises(ValueError, match="multiple source families"):
        validate_source_lineage_registry(invalid_packet, registry())


def test_rejects_scope_that_is_not_present_on_parent_source():
    invalid = registry()
    invalid["source_relationships"][0]["scope_fields"] = ["kickoff_utc"]
    with pytest.raises(ValueError, match="scope_fields"):
        validate_source_lineage_registry(packet(), invalid)


def test_multiple_source_ids_in_one_family_do_not_count_as_independent_families():
    current = packet()
    current["cases"][0]["field_results"]["status"]["evidence"][1]["source_family_id"] = (
        "family-secondary"
    )
    current["cases"][0]["field_results"]["status"]["evidence"][1]["source_id"] = (
        "secondary-alias"
    )
    current_registry = registry()
    current_registry["source_relationships"] = []
    current_registry["provider_independence"] = [
        {"source_family_id": "family-secondary", "status": "unknown"}
    ]
    current_registry["scope"]["source_family_count"] = 1
    current_registry["scope"]["source_id_count"] = 2
    current_registry["scope"]["multi_source_case_count"] = 0
    result = validate_source_lineage_registry(current, current_registry)
    assert result["multi_source_case_count"] == 0
