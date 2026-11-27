import json
from pathlib import Path


def test_datasportsapi_official_match_statistics_audit_is_exact_and_bounded():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_SINGLE_MATCH_TWO_METRIC_FAMILIES_ONLY"
    summary = audit["summary"]
    assert summary == {
        "fixtures_checked": 1,
        "competitions": 1,
        "metric_families_checked": 2,
        "periods_checked": 3,
        "metric_period_rows": 6,
        "scalar_values_compared": 12,
        "exact_scalar_matches": 12,
        "conflicts": 0,
    }
    assert audit["fixture"]["provider_event_id"] == "201329"
    assert audit["fixture"]["final_score"] == [2, 2]
    assert len(audit["official_sources"]) == 1
    assert len(audit["raw_response_manifest"]) == 1
    manifest = audit["raw_response_manifest"][0]
    assert manifest[0] == "datasportsapi"
    assert len(manifest[5]) == 64
    assert {x["metric_key"] for x in audit["comparisons"]} == {"totalShots", "shotsOnGoal"}
    assert all(x["match"] == "EXACT" for x in audit["comparisons"])
    assert all(
        x["official_home"] == x["provider_home"]
        and x["official_away"] == x["provider_away"]
        for x in audit["comparisons"]
    )
    assert "Full-match official comparison values are arithmetic sums" in audit["official_evidence"]["full_match"]
    assert any("One match and two metric families only" in x for x in audit["limitations"])
