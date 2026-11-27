import json
from pathlib import Path


def test_official_statistics_expansion_preserves_exact_matches_and_conflicts():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_official_match_statistics_expansion_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["source_artifact"]["artifact_sha256"] == "sha256:ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba"
    assert audit["decision"] == "PASS_WITH_RECORDED_PROVIDER_CONFLICTS"
    assert audit["combined_summary"] == {
        "new_fixtures": 2,
        "new_competitions": 2,
        "metric_families": 13,
        "scalar_values": 26,
        "matched_scalar_values": 20,
        "conflicting_scalar_values": 6,
    }
    laliga, serie_a = audit["fixtures"]
    assert laliga["summary"]["matched_scalar_values"] == 12
    assert laliga["summary"]["conflicting_scalar_values"] == 0
    assert laliga["comparisons"][0]["comparison"] == "MATCH_AFTER_OFFICIAL_PERCENT_ROUNDED_TO_INTEGER"
    assert serie_a["summary"]["matched_scalar_values"] == 8
    assert serie_a["summary"]["conflicting_scalar_values"] == 6
    assert {x["metric"] for x in serie_a["comparisons"] if x["comparison"] == "CONFLICT"} == {
        "ballPossession", "expectedGoals", "totalShots"
    }
    assert all(len(x["raw_sha256"]) == 64 for x in audit["fixtures"])
    assert audit["model_readiness"] == {
        "canonical_ingestion": False,
        "analytics_feature_ready": False,
        "training": False,
        "prediction": False,
    }
