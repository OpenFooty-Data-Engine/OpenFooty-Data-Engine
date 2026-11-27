import json
from pathlib import Path


def test_datasportsapi_and_highlightly_official_result_sample_is_exact_and_provenanced():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_highlightly_official_result_audit_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_FOR_SAMPLED_OFFICIAL_SCORE_VALIDATION_ONLY"
    assert audit["summary"]["official_fixtures"] == 30
    assert audit["summary"]["competitions"] == 5
    assert audit["summary"]["provider_observations"] == 60
    assert audit["summary"]["datasportsapi_score_pairs_checked"] == 30
    assert audit["summary"]["datasportsapi_exact_score_matches"] == 30
    assert audit["summary"]["datasportsapi_conflicts"] == 0
    assert audit["summary"]["highlightly_score_pairs_checked"] == 30
    assert audit["summary"]["highlightly_exact_score_matches"] == 30
    assert audit["summary"]["highlightly_conflicts"] == 0
    assert audit["summary"]["official_score_values_checked"] == 120
    assert len(audit["rows"]) == 30
    assert len({row["datasportsapi"]["provider_event_id"] for row in audit["rows"]}) == 30
    assert len({row["highlightly"]["provider_event_id"] for row in audit["rows"]}) == 30
    assert all(row["datasportsapi_result"] == "EXACT_SCORE_MATCH" for row in audit["rows"])
    assert all(row["highlightly_result"] == "EXACT_SCORE_MATCH" for row in audit["rows"])
    assert all(len(row["datasportsapi"]["raw_sha256"]) == 64 for row in audit["rows"])
    assert all(len(row["highlightly"]["raw_sha256"]) == 64 for row in audit["rows"])
    assert audit["summary"]["official_kickoff_utc_verified"] is False
    assert audit["model_readiness"] == {
        "canonical_ingestion": False,
        "source_promotion": False,
        "training": False,
        "prediction": False,
        "model_changes": False,
    }
