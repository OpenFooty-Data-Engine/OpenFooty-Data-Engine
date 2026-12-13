import json
from pathlib import Path


def test_uefa_europa_league_standings_official_sample_is_exact_and_scoped():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_uefa_europa_standings_official_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_FOR_SAMPLED_OFFICIAL_ROWS_ONLY"
    assert audit["summary"]["rows_compared"] == 20
    assert audit["summary"]["exact_rows"] == 20
    assert audit["summary"]["conflicts"] == 0
    assert audit["summary"]["field_values_compared"] == 180
    assert audit["summary"]["exact_field_values"] == 180
    assert audit["summary"]["sample_scope"].startswith("Top eight and bottom twelve")
    assert len(audit["rows"]) == 20
    assert {row["official_position"] for row in audit["rows"]} == set(range(1, 9)) | set(range(25, 37))
    assert all(row["comparison"] == "EXACT" and row["official_values"] == row["provider_values"] for row in audit["rows"])
    assert len(audit["official_sources"]) == 2
    assert audit["source_artifact"]["workflow_run_id"] == 45955383797
