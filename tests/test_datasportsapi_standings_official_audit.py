import json
from pathlib import Path


def test_datasportsapi_official_standings_audit_denominators_and_hashes():
    root = Path(__file__).parents[1]
    path = root / "data/verification/datasportsapi_standings_official_audit_2026-11-27.json"
    audit = json.loads(path.read_text(encoding="utf-8"))

    assert audit["summary"]["same_day_team_rows_compared"] == 42
    assert audit["summary"]["same_day_exact_rows"] == 42
    assert audit["summary"]["same_day_conflicts"] == 0
    assert audit["summary"]["complete_same_day_tables"] == 2
    comparisons = {row["competition"]: row for row in audit["same_day_official_comparisons"]}
    assert comparisons["Bundesliga"]["official_rows_compared"] == 18
    assert comparisons["Bundesliga"]["exact_rows"] == 18
    assert comparisons["Serie A"]["official_rows_compared"] == 20
    assert comparisons["Serie A"]["exact_rows"] == 20
    assert comparisons["La Liga"]["official_rows_compared"] == 4
    assert comparisons["La Liga"]["exact_rows"] == 4
    assert all(len(row["provider_raw_sha256"]) == 64 for row in comparisons.values())
    assert audit["decision"]["standings_feature_activated"] is False
