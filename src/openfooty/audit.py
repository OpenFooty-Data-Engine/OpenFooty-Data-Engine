"""Post-collection integrity, coverage, and freshness audit."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timezone
from typing import Any

from .csv_store import CsvStore
from .schemas import SCHEMA_VERSION

# Three weeks allows for normal international breaks while still flagging a
# source that has stopped publishing current-season results.
MAX_RESULT_AGE_DAYS = 21
FINAL_FIXTURE_STATUSES = frozenset({
    "finished", "completed", "played", "ft", "aet", "pen", "final",
})


def _fixture_result_errors(
    fixtures: list[dict[str, str]],
    results_by_fixture: dict[str, dict[str, str]],
) -> list[str]:
    errors: list[str] = []
    for fixture in fixtures:
        has_result = fixture["fixture_id"] in results_by_fixture
        status = str(fixture.get("status") or "").strip().casefold()
        if status in FINAL_FIXTURE_STATUSES and not has_result:
            errors.append(f"Finished fixture {fixture['fixture_id']} has no result row")
        if has_result and status not in FINAL_FIXTURE_STATUSES:
            errors.append(f"Fixture {fixture['fixture_id']} has a result but is not finished")
    return errors


def audit_collection(
    store: CsvStore,
    catalogue: dict[str, Any],
    *,
    retrieved_at_utc: str | None = None,
) -> dict[str, Any]:
    """Validate source rows, derived snapshots, relationships, provenance, and freshness."""
    competitions = store.read("competitions")
    seasons = store.read("seasons")
    teams = store.read("teams")
    fixtures = store.read("fixtures")
    results = store.read("results")
    standings = store.read("standings")
    team_performance = store.read("team_performance")

    errors: list[str] = []
    warnings: list[str] = []
    audit_time = datetime.fromisoformat(
        (retrieved_at_utc or datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
    )
    audit_date = audit_time.date()
    expected_competition_ids = {
        item["competition_id"] for item in catalogue["competitions"]
    }
    actual_competition_ids = {row["competition_id"] for row in competitions}
    missing_competition_ids = expected_competition_ids - actual_competition_ids
    if missing_competition_ids:
        errors.append(
            "Competition coverage mismatch: "
            f"expected={sorted(expected_competition_ids)}, "
            f"actual={sorted(actual_competition_ids)}"
        )
    extra_competition_ids = actual_competition_ids - expected_competition_ids
    if extra_competition_ids:
        warnings.append(
            "Canonical competitions outside the catalogue: "
            + ", ".join(sorted(extra_competition_ids))
        )

    def duplicates(rows: list[dict[str, str]], key: str) -> list[str]:
        counts = Counter(row.get(key, "") for row in rows)
        return sorted(value for value, count in counts.items() if value and count > 1)

    for dataset, rows, key in (
        ("competitions", competitions, "competition_id"),
        ("seasons", seasons, "season_id"),
        ("teams", teams, "team_id"),
        ("fixtures", fixtures, "fixture_id"),
        ("results", results, "fixture_id"),
    ):
        repeated = duplicates(rows, key)
        if repeated:
            errors.append(f"{dataset} contains duplicate {key} values: {repeated[:10]}")

    fixture_ids = {row["fixture_id"] for row in fixtures}
    result_fixture_ids = {row["fixture_id"] for row in results}
    orphan_results = sorted(result_fixture_ids - fixture_ids)
    if orphan_results:
        errors.append(f"Results reference missing fixtures: {orphan_results[:10]}")

    team_ids = {row["team_id"] for row in teams}
    season_ids = {row["season_id"] for row in seasons}
    for fixture in fixtures:
        if fixture.get("home_team_id") not in team_ids:
            errors.append(f"Fixture {fixture.get('fixture_id')} has unknown home team")
        if fixture.get("away_team_id") not in team_ids:
            errors.append(f"Fixture {fixture.get('fixture_id')} has unknown away team")
        if fixture.get("home_team_id") == fixture.get("away_team_id"):
            errors.append(f"Fixture {fixture.get('fixture_id')} has identical participants")
        if not fixture.get("kickoff_date"):
            errors.append(f"Fixture {fixture.get('fixture_id')} has no kickoff date")
        else:
            try:
                date.fromisoformat(fixture["kickoff_date"])
            except ValueError:
                errors.append(
                    f"Fixture {fixture.get('fixture_id')} has invalid kickoff date "
                    f"{fixture.get('kickoff_date')!r}"
                )
        if fixture.get("kickoff_timezone"):
            warnings.append(
                f"Fixture {fixture.get('fixture_id')} has a timezone value; verify source evidence"
            )

    results_by_fixture = {row["fixture_id"]: row for row in results}
    fixture_dates: dict[str, date] = {}
    for fixture in fixtures:
        try:
            fixture_dates[fixture["fixture_id"]] = date.fromisoformat(
                fixture["kickoff_date"]
            )
        except (KeyError, ValueError):
            # The invalid/missing date is already reported above; keep the audit
            # running so other integrity and freshness findings are still returned.
            continue

    errors.extend(_fixture_result_errors(fixtures, results_by_fixture))

    provenance_datasets = {
        "competitions": competitions,
        "seasons": seasons,
        "teams": teams,
        "fixtures": fixtures,
        "results": results,
        "standings": standings,
        "team_performance": team_performance,
    }
    for dataset, rows in provenance_datasets.items():
        for index, row in enumerate(rows):
            for field in ("source_id", "source_url", "retrieved_at_utc", "parser_version"):
                if not row.get(field):
                    errors.append(f"{dataset}[{index}] is missing provenance field {field}")

    def check_derived_rows(dataset: str, rows: list[dict[str, str]]) -> None:
        seen_keys: set[tuple[str, str, str]] = set()
        for index, row in enumerate(rows):
            key = (
                row.get("competition_id", ""),
                row.get("season_id", ""),
                row.get("team_id", ""),
            )
            if not all(key):
                errors.append(f"{dataset}[{index}] has an incomplete natural key")
            if key in seen_keys:
                errors.append(f"{dataset} contains duplicate natural key: {key}")
            seen_keys.add(key)
            if key[2] not in team_ids:
                errors.append(f"{dataset}[{index}] references unknown team {key[2]}")
            if key[1] not in season_ids:
                errors.append(f"{dataset}[{index}] references unknown season {key[1]}")
            if key[0] not in actual_competition_ids:
                errors.append(f"{dataset}[{index}] references unknown competition {key[0]}")

    check_derived_rows("standings", standings)
    check_derived_rows("team_performance", team_performance)

    positions: set[tuple[str, str, str]] = set()
    for index, row in enumerate(standings):
        try:
            played = int(row["played"])
            won = int(row["won"])
            drawn = int(row["drawn"])
            lost = int(row["lost"])
            goals_for = int(row["goals_for"])
            goals_against = int(row["goals_against"])
            goal_difference = int(row["goal_difference"])
            points = int(row["points"])
            position = int(row["position"])
            if min(played, won, drawn, lost, goals_for, goals_against) < 0 or position < 1:
                raise ValueError("negative statistic or invalid position")
            if won + drawn + lost != played:
                raise ValueError("W/D/L do not sum to played")
            if points != won * 3 + drawn:
                raise ValueError("points do not match 3/1/0 scoring")
            if goal_difference != goals_for - goals_against:
                raise ValueError("goal difference is inconsistent")
            if row.get("is_official") != "false" or not row.get("ranking_method"):
                raise ValueError("derived table is not explicitly marked provisional")
            position_key = (row["competition_id"], row["season_id"], row["position"])
            if position_key in positions:
                raise ValueError(f"duplicate position {position_key}")
            positions.add(position_key)
        except (KeyError, ValueError) as error:
            errors.append(f"standings[{index}] is invalid: {error}")

    for index, row in enumerate(team_performance):
        try:
            fields = (
                "matches_played", "wins", "draws", "losses", "goals_for",
                "goals_against", "goal_difference", "points",
                "home_matches_played", "home_wins", "home_draws", "home_losses",
                "home_goals_for", "home_goals_against",
                "away_matches_played", "away_wins", "away_draws", "away_losses",
                "away_goals_for", "away_goals_against", "clean_sheets", "failed_to_score",
            )
            values = {field: int(row[field]) for field in fields}
            non_negative = [value for field, value in values.items() if field != "goal_difference"]
            if min(non_negative) < 0:
                raise ValueError("negative statistic")
            played = values["matches_played"]
            if values["wins"] + values["draws"] + values["losses"] != played:
                raise ValueError("W/D/L do not sum to matches_played")
            if values["points"] != values["wins"] * 3 + values["draws"]:
                raise ValueError("points do not match 3/1/0 scoring")
            if values["goal_difference"] != values["goals_for"] - values["goals_against"]:
                raise ValueError("goal difference is inconsistent")
            if values["home_matches_played"] + values["away_matches_played"] != played:
                raise ValueError("home/away matches do not sum to matches_played")
            for suffix in ("wins", "draws", "losses", "goals_for", "goals_against"):
                if values[f"home_{suffix}"] + values[f"away_{suffix}"] != values[suffix]:
                    raise ValueError(f"home/away {suffix} do not sum to total")
            if values["clean_sheets"] > played or values["failed_to_score"] > played:
                raise ValueError("clean sheets or failed-to-score exceed matches played")
            form_5 = row.get("form_last_5", "")
            form_10 = row.get("form_last_10", "")
            if len(form_5) > 5 or len(form_10) > 10:
                raise ValueError("form window exceeds its configured length")
            if any(code not in "WDL" for code in form_5 + form_10):
                raise ValueError("form contains an unsupported result code")
            if form_5 != form_10[-5:]:
                raise ValueError("last-five form does not match the last-five suffix of last-ten form")
        except (KeyError, ValueError) as error:
            errors.append(f"team_performance[{index}] is invalid: {error}")

    competition_report = []
    for item in catalogue["competitions"]:
        competition_id = item["competition_id"]
        competition_fixtures = [
            row for row in fixtures if row["competition_id"] == competition_id
        ]
        competition_fixture_ids = {row["fixture_id"] for row in competition_fixtures}
        competition_results = [
            row for row in results if row["fixture_id"] in competition_fixture_ids
        ]
        expected = int(item["expected_match_count"])
        actual = len(competition_fixtures)
        if actual != expected:
            errors.append(
                f"{competition_id} fixture count mismatch: expected {expected}, got {actual}"
            )

        result_dates = [
            fixture_dates[fixture["fixture_id"]]
            for fixture in competition_fixtures
            if fixture["fixture_id"] in results_by_fixture
            and fixture["fixture_id"] in fixture_dates
        ]
        latest_result_date = max(result_dates) if result_dates else None
        result_age_days = (
            (audit_date - latest_result_date).days if latest_result_date else None
        )
        past_fixture_count = sum(
            fixture["fixture_id"] in fixture_dates
            and fixture_dates[fixture["fixture_id"]] < audit_date
            for fixture in competition_fixtures
        )
        past_fixtures_with_results = sum(
            fixture["fixture_id"] in fixture_dates
            and fixture_dates[fixture["fixture_id"]] < audit_date
            and fixture["fixture_id"] in results_by_fixture
            for fixture in competition_fixtures
        )
        past_without_results = past_fixture_count - past_fixtures_with_results
        future_fixture_count = sum(
            fixture["fixture_id"] in fixture_dates
            and fixture_dates[fixture["fixture_id"]] > audit_date
            for fixture in competition_fixtures
        )
        future_without_results = sum(
            fixture["fixture_id"] in fixture_dates
            and fixture_dates[fixture["fixture_id"]] > audit_date
            and fixture["fixture_id"] not in results_by_fixture
            for fixture in competition_fixtures
        )
        fixture_catalogue_coverage = (
            round(actual / expected * 100, 2) if expected else None
        )
        result_coverage = (
            round(len(competition_results) / actual * 100, 2) if actual else None
        )
        past_result_coverage = (
            round(past_fixtures_with_results / past_fixture_count * 100, 2)
            if past_fixture_count else None
        )

        if latest_result_date is None:
            warnings.append(f"{competition_id} has no completed results in the collected season")
        elif result_age_days > MAX_RESULT_AGE_DAYS:
            warnings.append(
                f"{competition_id} latest completed result is {result_age_days} days old "
                f"({latest_result_date.isoformat()}); freshness threshold is "
                f"{MAX_RESULT_AGE_DAYS} days"
            )
        if past_without_results:
            warnings.append(
                f"{competition_id} has {past_without_results} past-dated fixtures without results"
            )

        competition_report.append({
            "competition_id": competition_id,
            "name": item["name"],
            "expected_source_rows": expected,
            "normalized_fixture_rows": actual,
            # Keep the legacy field for compatibility, but name its meaning explicitly.
            "coverage_percent": fixture_catalogue_coverage,
            "fixture_catalogue_coverage_percent": fixture_catalogue_coverage,
            "completed_results": len(competition_results),
            "fixtures_without_results": actual - len(competition_results),
            "result_coverage_percent": result_coverage,
            "past_fixture_count": past_fixture_count,
            "past_fixtures_with_results": past_fixtures_with_results,
            "past_fixtures_without_results": past_without_results,
            "past_result_coverage_percent": past_result_coverage,
            "future_fixture_count": future_fixture_count,
            "latest_completed_result_date": (
                latest_result_date.isoformat() if latest_result_date else None
            ),
            "latest_result_age_days": result_age_days,
            "future_fixtures_without_results": future_without_results,
            "standings_rows": sum(row["competition_id"] == competition_id for row in standings),
            "team_performance_rows": sum(
                row["competition_id"] == competition_id for row in team_performance
            ),
        })

    return {
        "audit_version": "4",
        "schema_version": SCHEMA_VERSION,
        "source_id": catalogue["source_id"],
        "retrieved_at_utc": retrieved_at_utc or datetime.now(timezone.utc).isoformat(),
        "freshness_policy": {
            "max_completed_result_age_days": MAX_RESULT_AGE_DAYS,
            "warning_only": True,
        },
        "summary": {
            "competitions": len(competitions),
            "seasons": len(seasons),
            "teams": len(teams),
            "fixtures": len(fixtures),
            "results": len(results),
            "standings": len(standings),
            "team_performance": len(team_performance),
            "errors": len(errors),
            "warnings": len(warnings),
            "passed": not errors,
        },
        "competitions_detail": competition_report,
        "errors": errors,
        "warnings": warnings,
    }
