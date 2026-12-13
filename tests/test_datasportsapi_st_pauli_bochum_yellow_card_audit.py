import json
from pathlib import Path


def test_st_pauli_bochum_yellow_card_audit_preserves_team_split_conflict():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/datasportsapi_st_pauli_bochum_yellow_card_audit_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )

    assert audit["fixture"]["provider_event_id"] == "1059328"
    assert audit["provider"]["raw_sha256"] == (
        "77633ad606a171b4a8fa37ad9b57359dab035b198201e32ef2c738e47fb16b2b"
    )
    assert audit["summary"]["official_card_events"] == 5
    assert audit["summary"]["scalar_values_compared"] == 3
    assert audit["summary"]["exact_scalar_matches"] == 1
    assert audit["summary"]["conflicting_scalar_values"] == 2
    assert audit["comparisons"] == [
        {
            "metric": "yellowCards",
            "scope": "home_team",
            "provider": 3,
            "official": 4,
            "result": "CONFLICT",
            "delta_provider_minus_official": -1,
        },
        {
            "metric": "yellowCards",
            "scope": "away_team",
            "provider": 2,
            "official": 1,
            "result": "CONFLICT",
            "delta_provider_minus_official": 1,
        },
        {
            "metric": "yellowCards",
            "scope": "match_total",
            "provider": 5,
            "official": 5,
            "result": "EXACT",
            "delta_provider_minus_official": 0,
        },
    ]
    assert len(audit["official_card_events"]) == 5
    assert audit["model_readiness"] == {
        "canonical_ingestion": False,
        "analytics_feature_ready": False,
        "training": False,
        "prediction": False,
    }
