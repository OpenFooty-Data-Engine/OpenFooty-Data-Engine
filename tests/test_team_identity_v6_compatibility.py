from __future__ import annotations

import csv

import pytest

from openfooty.adapters.openfootball import OpenFootballAdapter
from openfooty.csv_store import CsvStore
from openfooty.schemas import SCHEMA_VERSION, SCHEMAS


# These tuples freeze the public schema-v6 identity boundary. Any change must
# be introduced as an explicit schema migration, not an incidental registry edit.
V6_IDENTITY_COLUMNS = {
    "teams": (
        "team_id", "name", "country", "gender", "age_group",
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    ),
    "team_aliases": (
        "team_id", "source_team_id", "alias", "competition_id", "season_id",
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    ),
    "fixtures": (
        "fixture_id", "competition_id", "season_id", "home_team_id",
        "away_team_id", "kickoff_date", "kickoff_time_local",
        "kickoff_timezone", "status", "venue", "round",
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    ),
    "standings": (
        "competition_id", "season_id", "team_id", "position", "played",
        "won", "drawn", "lost", "goals_for", "goals_against",
        "goal_difference", "points", "ranking_method", "is_official",
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    ),
    "team_performance": (
        "competition_id", "season_id", "team_id", "matches_played", "wins",
        "draws", "losses", "goals_for", "goals_against", "goal_difference",
        "points", "home_matches_played", "home_wins", "home_draws",
        "home_losses", "home_goals_for", "home_goals_against",
        "away_matches_played", "away_wins", "away_draws", "away_losses",
        "away_goals_for", "away_goals_against", "clean_sheets",
        "failed_to_score", "average_goals_for", "average_goals_against",
        "form_last_5", "form_last_10", "source_id", "source_url",
        "retrieved_at_utc", "parser_version", "source_record_id",
        "record_hash",
    ),
    "match_statistics": (
        "fixture_id", "team_id", "statistic", "value", "unit",
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    ),
}


def _openfootball_payload(team_name: str = "North City FC") -> dict[str, object]:
    return {
        "name": "Test League",
        "matches": [{
            "date": "2026-12-01",
            "time": "15:00",
            "team1": team_name,
            "team2": "South United FC",
        }],
    }


def _parse(team_name: str = "North City FC") -> dict[str, list[dict[str, str]]]:
    return OpenFootballAdapter().parse_season(
        _openfootball_payload(team_name),
        competition_id="test-league",
        season_id="test-league:2026-27",
        country="Testland",
        source_url="https://example.org/test-league.json",
        retrieved_at_utc="2026-11-29T10:00:00Z",
    )


def test_current_schema_preserves_every_v6_identity_column():
    # v9 inserts a venue block into fixtures and adds team_home_venues. Every
    # v6 column must still exist in its original relative order.
    assert SCHEMA_VERSION == "13"
    for dataset, expected in V6_IDENTITY_COLUMNS.items():
        actual = SCHEMAS[dataset]
        assert [column for column in actual if column in expected] == list(expected)
    assert "completion_candidates" in SCHEMAS
    assert "team_home_venues" in SCHEMAS


def test_openfootball_legacy_team_ids_remain_name_scoped_and_fixture_linked():
    first = _parse()
    repeated = _parse()
    renamed = _parse("North City")

    first_home_id = first["fixtures"][0]["home_team_id"]
    assert first == repeated
    assert first_home_id.startswith("openfootball:team:")
    assert first_home_id != renamed["fixtures"][0]["home_team_id"]
    team_ids = {row["team_id"] for row in first["teams"]}
    fixture = first["fixtures"][0]
    assert fixture["home_team_id"] in team_ids
    assert fixture["away_team_id"] in team_ids
    assert "canonical_team_id" not in first["teams"][0]


def test_schema_v6_reader_rejects_an_unversioned_canonical_id_column(tmp_path):
    store = CsvStore(tmp_path)
    path = store.path_for("teams")
    columns = (*SCHEMAS["teams"], "canonical_team_id")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow({column: "" for column in columns})

    with pytest.raises(ValueError, match="Invalid header"):
        store.read("teams")
