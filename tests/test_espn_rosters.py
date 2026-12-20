from __future__ import annotations

import json
import sys

import pytest

from openfooty.csv_store import CsvStore
from openfooty.espn_rosters import (
    EspnRosterError,
    canonical_player_map,
    merge_players,
    parse_espn_roster,
    player_id_for,
)

TEAM = "11111111-1111-4111-8111-111111111111"
SEASON = "es-laliga:2026-27"
URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/teams/86/roster"
RETRIEVED = "2026-12-19T12:00:00Z"


def payload() -> dict:
    return {
        "team": {"id": "86", "displayName": "Real Madrid"},
        "athletes": [
            {
                "id": "1001",
                "fullName": "Player One",
                "jersey": "1",
                "position": {"abbreviation": "GK", "name": "Goalkeeper"},
                "citizenship": "Spain",
                "dateOfBirth": "1995-01-02T00:00:00Z",
                "status": {"type": "active"},
            },
            {
                "id": "1002",
                "displayName": "Player Two",
                "jersey": "9",
                "position": {"abbreviation": "F"},
                "birthPlace": {"country": "France"},
                "dateOfBirth": "1998-02-03",
                "status": {"type": "injured"},
            },
        ],
    }


def test_parses_roster_into_canonical_player_rows():
    rows = parse_espn_roster(
        payload(),
        canonical_team_id=TEAM,
        season_id=SEASON,
        source_url=URL,
        retrieved_at_utc=RETRIEVED,
    )

    assert len(rows) == 2
    first = rows[0]
    assert first["player_id"] == player_id_for("1001")
    assert first["team_id"] == TEAM
    assert first["season_id"] == SEASON
    assert first["player_name"] == "Player One"
    assert first["shirt_number"] == "1"
    assert first["position"] == "GK"
    assert first["nationality"] == "Spain"
    assert first["date_of_birth"] == "1995-01-02"
    assert first["roster_status"] == "active"
    assert first["source_id"] == "espn"
    assert first["source_record_id"] == "1001"
    assert len(first["record_hash"]) == 64

    second = rows[1]
    assert second["player_name"] == "Player Two"
    assert second["nationality"] == "France"
    assert second["roster_status"] == "active"
    assert second["status_detail"] == "injured"


def test_player_id_is_stable_and_source_scoped():
    assert player_id_for("1001") == player_id_for("1001")
    assert player_id_for("1001") != player_id_for("1002")


def test_skips_malformed_athletes_unless_strict():
    data = payload()
    data["athletes"].append({"fullName": "No ID"})

    assert len(parse_espn_roster(
        data,
        canonical_team_id=TEAM,
        season_id=SEASON,
        source_url=URL,
        retrieved_at_utc=RETRIEVED,
    )) == 2

    with pytest.raises(EspnRosterError, match="requires id and name"):
        parse_espn_roster(
            data,
            canonical_team_id=TEAM,
            season_id=SEASON,
            source_url=URL,
            retrieved_at_utc=RETRIEVED,
            strict=True,
        )


def test_rejects_missing_athletes_array_and_bad_provenance():
    with pytest.raises(EspnRosterError, match="athletes array"):
        parse_espn_roster(
            {"team": {"id": "86"}},
            canonical_team_id=TEAM,
            season_id=SEASON,
            source_url=URL,
            retrieved_at_utc=RETRIEVED,
        )

    with pytest.raises(EspnRosterError, match="HTTPS"):
        parse_espn_roster(
            payload(),
            canonical_team_id=TEAM,
            season_id=SEASON,
            source_url="not-a-url",
            retrieved_at_utc=RETRIEVED,
        )

    with pytest.raises(EspnRosterError, match="timezone"):
        parse_espn_roster(
            payload(),
            canonical_team_id=TEAM,
            season_id=SEASON,
            source_url=URL,
            retrieved_at_utc="2026-12-19T12:00:00",
        )


def test_cli_writes_and_merges_canonical_players(tmp_path, monkeypatch, capsys):
    payload_path = tmp_path / "roster.json"
    payload_path.write_text(json.dumps(payload()), encoding="utf-8")
    output = tmp_path / "out"

    import openfooty.cli as cli

    argv = [
        "openfooty", "espn-rosters",
        "--payload", str(payload_path),
        "--team-id", TEAM,
        "--season", SEASON,
        "--source-url", URL,
        "--retrieved-at-utc", RETRIEVED,
        "--output", str(output),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "PLAYERS_WRITTEN"
    assert first["parsed"] == 2
    assert first["written"] == 2

    cli.main()
    second = json.loads(capsys.readouterr().out)
    assert second["parsed"] == 2
    assert second["written"] == 2

    rows = CsvStore(output).read("players")
    assert len(rows) == 2
    assert {row["source_record_id"] for row in rows} == {"1001", "1002"}


def test_merge_players_prefers_new_rows_by_player_id():
    old = parse_espn_roster(
        payload(),
        canonical_team_id=TEAM,
        season_id=SEASON,
        source_url=URL,
        retrieved_at_utc=RETRIEVED,
    )
    new = [dict(old[0], roster_status="inactive", player_name="Player One Updated")]

    merged = merge_players(old, new)

    assert len(merged) == 2
    by_id = {row["player_id"]: row for row in merged}
    assert by_id[old[0]["player_id"]]["player_name"] == "Player One Updated"
    assert by_id[old[0]["player_id"]]["roster_status"] == "inactive"


def test_canonical_player_map_uses_source_record_id_and_rejects_conflicts():
    rows = [
        {"player_id": "canonical-a", "source_id": "espn", "source_record_id": "1001"},
        {"player_id": "canonical-b", "source_id": "other", "source_record_id": "2002"},
    ]

    assert canonical_player_map(rows) == {"1001": "canonical-a"}

    with pytest.raises(EspnRosterError, match="Conflicting canonical player mapping"):
        canonical_player_map(rows + [
            {"player_id": "canonical-c", "source_id": "espn", "source_record_id": "1001"},
        ])
