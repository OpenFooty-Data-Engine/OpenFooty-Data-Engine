import json
from pathlib import Path


def test_recent_result_window_audit_keeps_lifecycle_and_pagination_denominators():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/recent_result_window_audit_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "QUARANTINE_ONLY_RECENT_WINDOW_DIAGNOSTICS"
    assert audit["recent_target_observations"]["datasportsapi"]["records"] == 75
    assert audit["recent_target_observations"]["datasportsapi"]["explicit_final_with_score"] == 66
    assert audit["recent_target_observations"]["datasportsapi"]["postponed_without_score"] == 9
    assert audit["recent_target_observations"]["highlightly"]["explicit_final_with_score"] == 105
    assert audit["recent_target_observations"]["football_data"]["explicit_final_with_score"] == 99
    assert audit["cross_provider_candidate_reconciliation"]["normalized_event_groups"] == 198
    assert audit["cross_provider_candidate_reconciliation"]["groups_with_two_or_more_providers"] == 62
    assert audit["cross_provider_candidate_reconciliation"]["score_disagreement_groups"] == 0
    assert audit["coverage_gaps"]["datasportsapi_recent_unqueried_dates"] == [
        "2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26"
    ]
    assert audit["coverage_gaps"]["highlightly_recent_unqueried_dates"] == [
        "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26"
    ]
    assert audit["official_validation"]["datasportsapi_official_score_sample"] == "not yet completed"
    assert audit["official_validation"]["highlightly_official_score_sample"] == "not yet completed"
    assert audit["decision_boundaries"] == {
        "canonical_ingestion": False,
        "source_promotion": False,
        "training": False,
        "prediction": False,
        "model_changes": False,
    }
