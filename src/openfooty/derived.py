"""Derive transparent league tables and team performance from completed results.

These outputs are calculated snapshots, not official league tables. Ranking uses
points, goal difference, goals scored, wins, then team name as a deterministic
fallback; competition-specific head-to-head rules are not inferred.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any


SOURCE_ID = "openfooty_derived_results"
PARSER_VERSION = "derived-team-performance-v1"
RANKING_METHOD = "points,goal_difference,goals_for,wins,team_name"


def _score(value: object, fixture_id: str, field: str) -> int:
    raw = str(value).strip()
    if not raw.isdigit():
        raise ValueError(f"Fixture {fixture_id} has invalid {field}: {value!r}")
    return int(raw)


def _new_team_stats() -> dict[str, Any]:
    return {
        "played": 0, "won": 0, "drawn": 0, "lost": 0,
        "goals_for": 0, "goals_against": 0, "points": 0,
        "home_played": 0, "home_won": 0, "home_drawn": 0, "home_lost": 0,
        "home_goals_for": 0, "home_goals_against": 0,
        "away_played": 0, "away_won": 0, "away_drawn": 0, "away_lost": 0,
        "away_goals_for": 0, "away_goals_against": 0,
        "clean_sheets": 0, "failed_to_score": 0,
        "form": [], "fixture_ids": set(), "source_urls": set(),
    }


def derive_standings_and_performance(
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    teams: list[dict[str, str]],
    *,
    calculated_at_utc: str | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Build provisional standings and team-performance rows from final scores."""
    timestamp = calculated_at_utc or (
        datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    )
    team_names = {row["team_id"]: row.get("name", row["team_id"]) for row in teams}
    fixture_by_id: dict[str, dict[str, str]] = {}
    stats: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(_new_team_stats)

    for fixture in fixtures:
        fixture_id = fixture.get("fixture_id", "")
        competition_id = fixture.get("competition_id", "")
        season_id = fixture.get("season_id", "")
        home_id = fixture.get("home_team_id", "")
        away_id = fixture.get("away_team_id", "")
        if not all((fixture_id, competition_id, season_id, home_id, away_id)):
            raise ValueError(f"Fixture has missing identity fields: {fixture_id!r}")
        if home_id == away_id:
            raise ValueError(f"Fixture {fixture_id} has identical participants")
        if fixture_id in fixture_by_id:
            raise ValueError(f"Duplicate fixture_id: {fixture_id}")
        fixture_by_id[fixture_id] = fixture
        source_url = fixture.get("source_url", "")
        for team_id in (home_id, away_id):
            item = stats[(competition_id, season_id, team_id)]
            item["fixture_ids"].add(fixture_id)
            if source_url:
                item["source_urls"].add(source_url)

    seen_results: set[str] = set()
    for result in results:
        fixture_id = result.get("fixture_id", "")
        if fixture_id not in fixture_by_id:
            raise ValueError(f"Result references unknown fixture: {fixture_id!r}")
        if fixture_id in seen_results:
            raise ValueError(f"Duplicate result for fixture: {fixture_id}")
        seen_results.add(fixture_id)
        if result.get("result_status") != "final":
            raise ValueError(f"Result for fixture {fixture_id} is not marked final")

        fixture = fixture_by_id[fixture_id]
        home_score = _score(result.get("home_score", ""), fixture_id, "home_score")
        away_score = _score(result.get("away_score", ""), fixture_id, "away_score")
        competition_id = fixture["competition_id"]
        season_id = fixture["season_id"]
        home_id = fixture["home_team_id"]
        away_id = fixture["away_team_id"]
        match_order = (
            fixture.get("kickoff_date", ""),
            fixture.get("kickoff_time_local", ""),
            fixture_id,
        )

        if home_score > away_score:
            home_outcome, away_outcome = "W", "L"
            home_points, away_points = 3, 0
        elif home_score < away_score:
            home_outcome, away_outcome = "L", "W"
            home_points, away_points = 0, 3
        else:
            home_outcome = away_outcome = "D"
            home_points = away_points = 1

        for team_id, scored, conceded, outcome, points, venue in (
            (home_id, home_score, away_score, home_outcome, home_points, "home"),
            (away_id, away_score, home_score, away_outcome, away_points, "away"),
        ):
            item = stats[(competition_id, season_id, team_id)]
            item["played"] += 1
            item["goals_for"] += scored
            item["goals_against"] += conceded
            item["points"] += points
            item["won"] += outcome == "W"
            item["drawn"] += outcome == "D"
            item["lost"] += outcome == "L"
            item["clean_sheets"] += conceded == 0
            item["failed_to_score"] += scored == 0
            item["form"].append((match_order, outcome))
            item[f"{venue}_played"] += 1
            item[f"{venue}_goals_for"] += scored
            item[f"{venue}_goals_against"] += conceded
            item[f"{venue}_won"] += outcome == "W"
            item[f"{venue}_drawn"] += outcome == "D"
            item[f"{venue}_lost"] += outcome == "L"

    grouped: dict[tuple[str, str], list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for (competition_id, season_id, team_id), item in stats.items():
        grouped[(competition_id, season_id)].append((team_id, item))

    standings: list[dict[str, str]] = []
    performance: list[dict[str, str]] = []
    for (competition_id, season_id), entries in sorted(grouped.items()):
        ranked = sorted(
            entries,
            key=lambda pair: (
                -pair[1]["points"],
                -(pair[1]["goals_for"] - pair[1]["goals_against"]),
                -pair[1]["goals_for"],
                -pair[1]["won"],
                team_names.get(pair[0], pair[0]).casefold(),
                pair[0],
            ),
        )
        for position, (team_id, item) in enumerate(ranked, start=1):
            provenance = {
                "source_id": SOURCE_ID,
                "source_url": ";".join(sorted(item["source_urls"])),
                "retrieved_at_utc": timestamp,
                "parser_version": PARSER_VERSION,
                "source_record_id": ";".join(sorted(item["fixture_ids"])),
                "record_hash": "",
            }
            common = {
                "competition_id": competition_id,
                "season_id": season_id,
                "team_id": team_id,
            }
            standings.append({
                **common,
                "position": str(position),
                "played": str(item["played"]),
                "won": str(item["won"]),
                "drawn": str(item["drawn"]),
                "lost": str(item["lost"]),
                "goals_for": str(item["goals_for"]),
                "goals_against": str(item["goals_against"]),
                "goal_difference": str(item["goals_for"] - item["goals_against"]),
                "points": str(item["points"]),
                "ranking_method": RANKING_METHOD,
                "is_official": "false",
                **provenance,
            })
            if item["played"] == 0:
                continue
            ordered_form = [
                outcome for _, outcome in sorted(item["form"], key=lambda entry: entry[0])
            ]
            performance.append({
                **common,
                "matches_played": str(item["played"]),
                "wins": str(item["won"]),
                "draws": str(item["drawn"]),
                "losses": str(item["lost"]),
                "goals_for": str(item["goals_for"]),
                "goals_against": str(item["goals_against"]),
                "goal_difference": str(item["goals_for"] - item["goals_against"]),
                "points": str(item["points"]),
                "home_matches_played": str(item["home_played"]),
                "home_wins": str(item["home_won"]),
                "home_draws": str(item["home_drawn"]),
                "home_losses": str(item["home_lost"]),
                "home_goals_for": str(item["home_goals_for"]),
                "home_goals_against": str(item["home_goals_against"]),
                "away_matches_played": str(item["away_played"]),
                "away_wins": str(item["away_won"]),
                "away_draws": str(item["away_drawn"]),
                "away_losses": str(item["away_lost"]),
                "away_goals_for": str(item["away_goals_for"]),
                "away_goals_against": str(item["away_goals_against"]),
                "clean_sheets": str(item["clean_sheets"]),
                "failed_to_score": str(item["failed_to_score"]),
                "average_goals_for": f"{item['goals_for'] / item['played']:.3f}",
                "average_goals_against": f"{item['goals_against'] / item['played']:.3f}",
                "form_last_5": "".join(ordered_form[-5:]),
                "form_last_10": "".join(ordered_form[-10:]),
                **provenance,
            })

    return {"standings": standings, "team_performance": performance}
