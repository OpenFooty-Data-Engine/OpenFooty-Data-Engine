import json
from pathlib import Path


def test_datasportsapi_serie_b_standings_match_official_full_table():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_serie_b_standings_official_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_FULL_OFFICIAL_TABLE_SNAPSHOT_ONLY"
    assert audit["summary"]["rows_compared"] == 20
    assert audit["summary"]["exact_rows"] == 20
    assert audit["summary"]["conflicts"] == 0
    assert audit["summary"]["field_values_compared"] == 180
    assert audit["summary"]["exact_field_values"] == 180
    assert len(audit["rows"]) == 20
    assert [row["position"] for row in audit["rows"]] == list(range(1, 21))
    assert all(row["comparison"] == "EXACT" and row["provider_values"] == row["official_values"] for row in audit["rows"])
    assert audit["source_artifact"]["sha256"] == "1758a4f5debf99ee5065d309c21c8e186908cd3c515fcedf4058f7eece350fd9"
    assert audit["summary"]["official_timestamp_exposed"] is False
