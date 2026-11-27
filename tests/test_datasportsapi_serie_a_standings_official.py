import json
from pathlib import Path


def test_datasportsapi_serie_a_standings_match_official_italian_table_and_keep_locale_caveat():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_serie_a_standings_official_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_FULL_OFFICIAL_TABLE_SNAPSHOT_WITH_LOCALE_CAVEAT"
    assert audit["summary"]["rows_compared"] == 20
    assert audit["summary"]["exact_rows"] == 20
    assert audit["summary"]["conflicts"] == 0
    assert audit["summary"]["field_values_compared"] == 180
    assert audit["summary"]["exact_field_values"] == 180
    assert len(audit["rows"]) == 20
    assert all(row["comparison"] == "EXACT" and row["provider_values"] == row["official_values"] for row in audit["rows"])
    assert len(audit["locale_discrepancy"]["other_official_urls"]) == 2
    assert audit["locale_discrepancy"]["examples"][0]["team"] == "Inter"
    assert audit["source_artifact"]["sha256"] == "2e3dd683f2c010704f2f1a6bd4ce28724d15ff3f81a8825e8b3678939b9cb53a"
