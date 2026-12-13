import json
from pathlib import Path


def test_datasportsapi_premier_league_full_official_standings_comparison_is_undated():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/datasportsapi_premier_league_standings_official_full_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )

    assert audit["decision"] == "PASS_FULL_TABLE_COMPARISON_UNDATED"
    assert audit["provider"]["workflow_run_id"] == 45955383797
    assert audit["provider"]["artifact_id"] == 15179070900
    assert audit["provider"]["raw_sha256"] == (
        "6b12d663d39fd52a0c2109b65c44e885a1e743d8bb453f398ffaaee7221f8b48"
    )
    assert audit["official_source"]["official_as_of_utc"] is None
    assert audit["comparison"]["official_full_table_verified"] is True
    assert audit["comparison"]["rows_compared"] == 20
    assert audit["comparison"]["scalar_values"] == 80
    assert audit["comparison"]["matched_scalar_values"] == 80
    assert audit["comparison"]["conflicting_scalar_values"] == 0
    assert len(audit["rows"]) == 20
    assert [row["provider_values"]["position"] for row in audit["rows"]] == list(range(1, 21))
    assert all(row["matched_scalar_values"] == 4 for row in audit["rows"])
    assert all(row["conflicting_scalar_values"] == 0 for row in audit["rows"])
    assert all(
        comparison["result"] == "EXACT"
        for row in audit["rows"]
        for comparison in row["comparisons"]
    )
    assert audit["model_readiness"] == {
        "canonical_ingestion": False,
        "analytics_feature_ready": False,
        "training": False,
        "prediction": False,
    }
