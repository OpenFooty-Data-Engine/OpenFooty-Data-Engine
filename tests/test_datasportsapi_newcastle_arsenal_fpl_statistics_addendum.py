import json
from pathlib import Path


def test_newcastle_arsenal_fpl_statistics_addendum_is_total_only_and_quarantined():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/datasportsapi_newcastle_arsenal_fpl_statistics_addendum_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )

    assert audit["fixture"]["provider_event_id"] == "201329"
    assert audit["provider"]["raw_sha256"] == (
        "01add73f6c99aee97f677259b77d7a012da9ad8e7d921e58cd77145709dd05e9"
    )
    assert audit["summary"]["additional_metric_families"] == 2
    assert audit["summary"]["scalar_values_compared"] == 2
    assert audit["summary"]["exact_scalar_matches"] == 2
    assert audit["summary"]["conflicts"] == 0
    assert [item["metric"] for item in audit["comparisons"]] == [
        "yellowCards",
        "saves",
    ]
    assert all(item["comparison_scope"] == "MATCH_TOTAL_ONLY" for item in audit["comparisons"])
    assert all(item["match"] == "EXACT" for item in audit["comparisons"])
    assert all("home/away allocation is not inferred" in item["note"] for item in audit["comparisons"])
    assert audit["official_source"]["official_as_of_utc"] is None
    assert audit["model_readiness"] == {
        "canonical_ingestion": False,
        "analytics_feature_ready": False,
        "training": False,
        "prediction": False,
    }
