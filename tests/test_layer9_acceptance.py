from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_layer9_acceptance",
    ROOT / "scripts" / "validate_layer9_acceptance.py",
)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
validate_layer9_acceptance = MODULE.validate_layer9_acceptance


def _inputs():
    register = {
        "entities": [{
            "resolution_status": "evidence_supported",
            "evidence_refs": [{"source_id": "official-league"}],
            "original_observation_sha256": "a" * 64,
        }]
    }
    queue = {
        "items": [
            {
                "resolution_status": "held_conflict",
                "canonical_id": None,
                "evidence_refs": [{"source_id": "source-a"}],
                "original_observation_sha256": "b" * 64,
            },
            {
                "resolution_status": "unresolved",
                "canonical_id": None,
                "evidence_refs": [],
                "original_observation_sha256": "c" * 64,
            },
        ]
    }
    fields = {
        name: {"outcome": "not_checked", "evidence": []}
        for name in (
            "home_team",
            "away_team",
            "competition",
            "country",
            "kickoff_utc",
            "status",
        )
    }
    records = [{"event_id": "fixture-1", "field_results": fields}]
    crosscheck = {
        "pairs": [{
            "independence_status": "unknown",
            "review_required": True,
            "promotion_permitted": False,
            "field_comparison_count": 1,
        }],
        "source_family_pair_count": 1,
        "eligible_event_context_observations": 2,
        "verified_independent_pair_count": 0,
        "automatic_identity_promotions": 0,
        "canonical_ingestion": False,
        "prediction_ready": False,
    }
    return register, queue, records, crosscheck


def test_acceptance_allows_held_unresolved_queue_and_unknown_source_lineage():
    inputs = _inputs()
    report = validate_layer9_acceptance(*inputs)
    assert report["status"] == "complete"
    assert all(report["checks"].values())
    assert report["counts"]["verified_identity_mappings"] == 1
    assert report["counts"]["held_conflicts"] == 1
    assert report["counts"]["unresolved_queue_items"] == 2
    assert report["counts"]["verified_independent_source_pairs"] == 0
    assert report["open_data_quality_work"]["source_lineage_review_required"] is True
    assert report["safety"]["canonical_ingestion"] is False
    assert report["safety"]["prediction_ready"] is False
    assert report["safety"]["model_use_authorized"] is True
    assert report["safety"]["training_use_authorized"] is True
    assert report["safety"]["prediction_use_authorized"] is True


def test_acceptance_fails_if_cross_source_verification_has_no_real_pairs():
    register, queue, records, crosscheck = _inputs()
    crosscheck["pairs"] = []
    crosscheck["source_family_pair_count"] = 0
    report = validate_layer9_acceptance(register, queue, records, crosscheck)
    assert report["status"] == "incomplete"
    assert report["checks"]["cross_source_verification_has_real_evidence"] is False


def test_acceptance_fails_if_a_verified_mapping_has_no_evidence():
    register, queue, records, crosscheck = _inputs()
    register["entities"][0]["evidence_refs"] = []
    report = validate_layer9_acceptance(register, queue, records, crosscheck)
    assert report["status"] == "incomplete"
    assert report["checks"]["verified_mappings_have_evidence_and_hashes"] is False


def test_acceptance_fails_if_held_conflict_has_canonical_link():
    register, queue, records, crosscheck = _inputs()
    queue["items"][0]["canonical_id"] = "canonical-team-1"
    report = validate_layer9_acceptance(register, queue, records, crosscheck)
    assert report["status"] == "incomplete"
    assert report["checks"]["ambiguous_items_are_held_with_evidence"] is False
    assert report["checks"]["unresolved_items_have_no_canonical_links"] is False


def test_acceptance_fails_if_cross_source_candidate_is_promoted():
    register, queue, records, crosscheck = _inputs()
    crosscheck["automatic_identity_promotions"] = 1
    report = validate_layer9_acceptance(register, queue, records, crosscheck)
    assert report["status"] == "incomplete"
    assert (
        report["checks"]["canonical_ingestion_and_prediction_remain_disabled"] is False
    )


def test_acceptance_fails_if_a_six_field_record_is_incomplete():
    register, queue, records, crosscheck = _inputs()
    del records[0]["field_results"]["status"]
    report = validate_layer9_acceptance(register, queue, records, crosscheck)
    assert report["status"] == "incomplete"
    assert report["checks"]["six_field_verification_records_exist"] is False
