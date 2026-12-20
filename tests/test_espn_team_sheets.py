"""Tests for the ESPN team-sheet parser."""
import json
from pathlib import Path

import pytest

from openfooty.espn_team_sheets import (
    TeamSheetError,
    extract_starting_xis,
    merge_availability,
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


def _starter_ids():
    return [
        str((athlete.get("athlete") or {}).get("id"))
        for roster in _summary()["rosters"]
        for athlete in roster["roster"]
        if athlete.get("starter") is True
    ]


def test_uses_canonical_player_ids_when_registry_is_supplied():
    mapping = {athlete_id: f"canonical-{athlete_id}" for athlete_id in _starter_ids()}

    rows = extract_starting_xis(
        _summary(),
        REGISTRY,
        fixture_id="canonical-fixture",
        retrieved_at_utc="2025-11-01T13:00:00Z",
        source_url="https://example.test/summary",
        player_registry=mapping,
    )

    assert {row["player_id"] for row in rows} == set(mapping.values())
    assert all(row["source_record_id"].startswith("canonical-fixture:") for row in rows)


def test_rejects_a_starter_without_a_canonical_player_link():
    mapping = {athlete_id: f"canonical-{athlete_id}" for athlete_id in _starter_ids()[:-1]}

    with pytest.raises(TeamSheetError, match="no canonical player link"):
        extract_starting_xis(
            _summary(),
            REGISTRY,
            fixture_id="canonical-fixture",
            retrieved_at_utc="2025-11-01T13:00:00Z",
            source_url="https://example.test/summary",
            player_registry=mapping,
        )


def test_cli_writes_availability_with_canonical_player_ids(tmp_path, monkeypatch, capsys):
    import sys

    from openfooty.cli import main
    from openfooty.csv_store import CsvStore

    data_dir = tmp_path / "data"
    player_rows = [
        {
            "player_id": f"canonical-{athlete_id}",
            "player_name": f"Player {athlete_id}",
            "source_id": "espn",
            "source_record_id": athlete_id,
        }
        for athlete_id in _starter_ids()
    ]
    CsvStore(data_dir).write("players", player_rows)

    summary_path = tmp_path / "summary.json"
    summary_path.write_text(json.dumps(_summary()), encoding="utf-8")
    registry_path = tmp_path / "registry.json"
    registry_path.write_text(json.dumps(REGISTRY), encoding="utf-8")

    monkeypatch.setattr(sys, "argv", [
        "openfooty", "espn-availability",
        "--summary", str(summary_path),
        "--team-registry", str(registry_path),
        "--fixture-id", "canonical-fixture",
        "--source-url", "https://example.test/summary",
        "--retrieved-at-utc", "2025-11-01T13:00:00Z",
        "--data-dir", str(data_dir),
        "--output", str(tmp_path / "out"),
    ])
    main()
    result = json.loads(capsys.readouterr().out)

    assert result["status"] == "AVAILABILITY_WRITTEN"
    assert result["parsed"] == 22
    assert result["written"] == 22
    availability = (tmp_path / "out" / "availability.csv").read_text(encoding="utf-8")
    assert "canonical-291609" in availability
    assert "canonical-fixture:291609" in availability

    main()
    again = json.loads(capsys.readouterr().out)
    assert again["parsed"] == 22
    assert again["written"] == 22
    assert (tmp_path / "out" / "availability.csv").read_text(encoding="utf-8").count("\n") == 23


def test_merge_availability_replaces_same_fixture_and_keeps_other_fixtures():
    existing = [
        {"fixture_id": "f1", "player_id": "p1", "source_id": "espn", "availability": "available"},
        {"fixture_id": "f2", "player_id": "p1", "source_id": "espn", "availability": "available"},
    ]
    incoming = [
        {"fixture_id": "f1", "player_id": "p1", "source_id": "espn", "availability": "injured"},
        {"fixture_id": "f3", "player_id": "p1", "source_id": "espn", "availability": "available"},
    ]

    merged = merge_availability(existing, incoming)

    assert len(merged) == 3
    by_fixture = {row["fixture_id"]: row for row in merged}
    assert by_fixture["f1"]["availability"] == "injured"
    assert by_fixture["f2"]["availability"] == "available"
    assert by_fixture["f3"]["availability"] == "available"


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
