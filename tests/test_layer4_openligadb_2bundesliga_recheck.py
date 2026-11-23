import json
from pathlib import Path


def test_openligadb_2bundesliga_matchdays_12_to_18_recheck():
    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "diagnostics/layer4_openligadb_2bundesliga_recheck_2026-11-23.json").read_text()
    )
    observed = report["observed"]
    assert observed["fixture_rows"] == 63
    assert observed["ordered_team_pairings_matched"] == 63
    assert observed["official_matchday_date_ranges_matched"] == 63
    assert observed["date_range_mismatches"] == 0
    assert observed["exact_kickoff_times_verified"] == 0
    assert observed["status_semantics"]["false"] == "unknown"
    assert report["collection_change"]["shortcut"] == "bl2"
    assert report["collection_change"]["canonical_ingestion"] is False
    assert report["layer4_complete"] is False
