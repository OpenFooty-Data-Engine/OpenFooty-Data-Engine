import json
from pathlib import Path


def test_bundesliga_xg_comparison_remains_unresolved_without_model_definition():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_bundesliga_xg_definition_comparison_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["source_artifact"]["artifact_sha256"] == "sha256:ab82c084cabbb1930b29e19f0c7481c6223fe60c7b3c0f2ab885357d0b3b7eba"
    assert audit["decision"] == "NOT_COMPARABLE_WITHOUT_MODEL_DEFINITION"
    assert audit["official_source"]["values"] == {"home": 1.45, "away": 1.42}
    assert audit["provider_source"]["values"] == {"home": 1.83, "away": 2.46}
    assert audit["differences"]["provider_minus_official"] == {"home": 0.38, "away": 1.04}
    assert audit["model_readiness"] == {
        "expected_goals_cross_provider_comparable": False,
        "feature_activation": False,
        "training": False,
        "prediction": False,
    }
