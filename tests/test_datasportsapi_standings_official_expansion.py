import json
from collections import Counter
from pathlib import Path


def test_datasportsapi_official_standings_expansion_preserves_exact_rows_and_conflicts():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_standings_official_expansion_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PARTIAL_WITH_THREE_ROWS_REQUIRING_TIME_ADJUDICATION"
    assert audit["summary"]["rows_compared"] == 52
    assert audit["summary"]["exact_rows"] == 49
    assert audit["summary"]["conflicts"] == 3
    assert audit["summary"]["missing_official_rows"] == 0
    assert len(audit["official_sources"]) == 3
    assert len(audit["raw_response_manifest"]) == 3
    assert all(x["http_status"] == 200 and len(x["sha256"]) == 64 for x in audit["raw_response_manifest"])

    rows = audit["rows"]
    assert len(rows) == 52
    counts = Counter(row[0] for row in rows)
    assert counts == {"2. Bundesliga": 18, "LaLiga Hypermotion": 22, "UEFA Conference League": 12}
    conflicts = [row for row in rows if row[8] != "EXACT"]
    assert {(row[0], row[2]) for row in conflicts} == {
        ("LaLiga Hypermotion", "Albacete BP"),
        ("LaLiga Hypermotion", "R. Sociedad B"),
        ("LaLiga Hypermotion", "AD Ceuta FC"),
    }
    assert all(row[4] and len(row[5]) == 8 and len(row[6]) == 8 for row in rows)
    assert all(row[5] == row[6] and row[1] == row[7] for row in rows if row[8] == "EXACT")
    assert any("as-of timestamps" in x for x in audit["limitations"])
    assert any("not compared" in x for x in audit["limitations"])
