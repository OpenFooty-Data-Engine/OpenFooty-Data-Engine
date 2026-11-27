import json
from collections import Counter
from pathlib import Path


def test_datasportsapi_limited_official_standings_comparison_is_exact_and_scoped():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_standings_official_expansion_2_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_FOR_LIMITED_OFFICIAL_FIELD_SAMPLES_ONLY"
    assert audit["summary"]["rows_compared"] == 18
    assert audit["summary"]["exact_rows"] == 18
    assert audit["summary"]["conflicts"] == 0
    assert len(audit["official_sources"]) == 2
    assert len(audit["raw_response_manifest"]) == 2
    assert all(item["http_status"] == 200 and len(item["sha256"]) == 64 for item in audit["raw_response_manifest"])
    rows = audit["rows"]
    assert len(rows) == 18
    assert Counter(row[0] for row in rows) == {"Premiership": 12, "Saudi Pro League": 6}
    assert all(row[-1] == "EXACT" and row[5] == row[6] for row in rows)
    assert all(row[4] for row in rows)
    assert audit["official_sources"][0]["publisher_updated_at"] == "2026-11-25T21:51:00Z"
    assert audit["official_sources"][1]["publisher_updated_at"] == "NOT_EXPOSED"
    assert any("remaining 12 teams" in item for item in audit["limitations"])
