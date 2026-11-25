import pytest

from scripts.audit_openplay_event_payloads import (\n    asset_map, download_release_asset, inspect_match, normalize_date, parse_score,\n)


def test_asset_map_indexes_release_assets_by_name():
    result = asset_map({"assets": [{"name": "matches.parquet"}, {"name": "data_issues.csv"}]})
    assert sorted(result) == ["data_issues.csv", "matches.parquet"]


def test_download_release_asset_fails_when_asset_missing(tmp_path):
    with pytest.raises(RuntimeError, match="Missing release asset"):
        download_release_asset("events_eng_2425.parquet", {}, {}, {}, tmp_path)


def test_inspect_match_separates_regular_and_shootout_goals():
    class FakeConnection:
        def execute(self, _query, params):
            self.match_id = params[1]
            names = (
                "match_id", "event_id", "event_id_sub", "minute", "second",
                "expanded_minute", "period", "team_id", "team", "player_id",
                "player", "type", "outcome", "is_goal",
            )
            self.description = [(name,) for name in names]
            self.rows = [
                (7, 1, 0, 22, 5, 22, "FirstHalf", 10, "Home", 101, "A", "Goal", "Successful", True),
                (7, 2, 0, 91, 2, 91, "SecondHalf", 20, "Away", 202, "B", "Goal", "Successful", True),
                (7, 3, 0, 120, 0, 120, "PenaltyShootout", 10, "Home", 101, "A", "Goal", "Successful", True),
                (7, 4, 0, 50, 0, 50, "FirstHalf", 20, "Away", 202, "B", "Pass", "Successful", False),
            ]
            return self

        def fetchall(self):
            return [row for row in self.rows if row[0] == self.match_id]

    match = {
        "match_id": 7, "comp": "eng", "season": "2425", "date": "2025-01-01",
        "home_team": "Home", "away_team": "Away", "home_score": 1, "away_score": 1,
        "home_goals_in_events": 1, "away_goals_in_events": 1,
        "score_matches_events": True, "n_events": 4,
    }
    result = inspect_match(FakeConnection(), match, __import__("pathlib").Path("events.parquet"))
    assert result["parquet_event_rows"] == 4
    assert result["non_shootout_goal_event_count"] == 2
    assert result["shootout_goal_event_count"] == 1
    assert result["goal_event_count_matches_match_table"] is True
    assert len(result["goal_events"]) == 2

def test_normalize_date_handles_duckdb_datetime_values():
    from datetime import datetime

    assert normalize_date(datetime(2024, 1, 21, 0, 0)) == "2024-01-21"
    assert normalize_date("2024-01-21") == "2024-01-21"


def test_parse_score_requires_two_integer_scores():
    assert parse_score("official 1-1") is None
    assert parse_score("1-1") == (1, 1)
    assert parse_score(" 0 : 2 ") == (0, 2)
