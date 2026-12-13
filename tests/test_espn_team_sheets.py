"""Tests for the ESPN team-sheet parser."""
import json
from pathlib import Path

import pytest

from openfooty.espn_team_sheets import (
    TeamSheetError,
    extract_starting_xis,
    write_availability_csv,
)

FIXTURE = Path(__file__).parent / "fixtures" / "espn_rosters_740686.json"
REGISTRY = {
    "source_links": [
        {
            "source_id": "espn",
            "source_team_id": "331",
            "canonical_team_id": "canonical-home",
            "link_status": "approved",
        },
        {
            "source_id": "espn",
            "source_team_id": "357",
            "canonical_team_id": "canonical-away",
            "link_status": "approved",
        },
    ]
}


def _summary():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_extracts_eleven_starters_and_one_goalkeeper_per_side(tmp_path):
    rows = extract_starting_xis(
        _summary(),
        REGISTRY,
        fixture_id="canonical-fixture",
        retrieved_at_utc="2025-11-01T13:00:00Z",
        source_url="https://example.test/summary",
    )

    assert len(rows) == 22
    for team in ("canonical-home", "canonical-away"):
        team_rows = [row for row in rows if row["team_id"] == team]
        assert len(team_rows) == 11
        assert sum(row["goalkeeper"] == "true" for row in team_rows) == 1
        assert all(row["starting_xi"] == "true" for row in team_rows)
        assert all(row["fixture_id"] == "canonical-fixture" for row in team_rows)
    assert all(len(row["record_hash"]) == 64 for row in rows)

    path = write_availability_csv(rows, tmp_path / "availability.csv")
    assert path.read_text(encoding="utf-8").count("\n") == 23


def test_rejects_a_partial_roster():
    summary = _summary()
    summary["rosters"][0]["roster"] = [
        row for row in summary["rosters"][0]["roster"] if not row.get("starter")
    ]
    with pytest.raises(TeamSheetError):
        extract_starting_xis(
            summary,
            REGISTRY,
            fixture_id="canonical-fixture",
            retrieved_at_utc="2025-11-01T13:00:00Z",
            source_url="https://example.test/summary",
        )


def test_rejects_a_team_without_an_approved_link():
    with pytest.raises(TeamSheetError):
        extract_starting_xis(
            _summary(),
            {"source_links": []},
            fixture_id="canonical-fixture",
            retrieved_at_utc="2025-11-01T13:00:00Z",
            source_url="https://example.test/summary",
        )
