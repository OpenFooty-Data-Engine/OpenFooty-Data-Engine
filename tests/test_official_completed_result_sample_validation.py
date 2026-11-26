import json
from pathlib import Path


def test_official_completed_result_sample_validation_is_complete_and_score_clean():
    report_path = (
        Path(__file__).resolve().parents[1]
        / "diagnostics"
        / "official_completed_result_sample_validation_2026-11-26.json"
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["report_type"] == "official_completed_result_sample_validation"
    assert report["summary"] == {
        "competition_count": 5,
        "official_rows_checked": 35,
        "exact_pairing_matches": 35,
        "score_agreements": 35,
        "score_mismatches": 0,
        "missing_rows": 0,
    }
    assert sum(item["official_rows_checked"] for item in report["competitions"].values()) == 35
    assert {item["competition_name"] for item in report["competitions"].values()} == {
        "Premier League", "Bundesliga", "Ligue 1", "Primeira Liga", "La Liga"
    }
    assert len(report["rows"]) == 35
    for row in report["rows"]:
        assert row["official_full_time"] == row["open_matchday_full_time"]
        assert row["open_matchday_row_source"] in {"fixturedl", "openligadb"}
        assert row["official_source_url"].startswith("https://")
    assert "102 unmatched completed rows" in " ".join(report["limitations"])
