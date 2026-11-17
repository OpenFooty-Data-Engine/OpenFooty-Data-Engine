"""Post-collection integrity and coverage audit for normalized CSV datasets."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any

from .csv_store import CsvStore


def audit_collection(
    store: CsvStore,
    catalogue: dict[str, Any],
    *,
    retrieved_at_utc: str | None = None,
) -> dict[str, Any]:
    """Validate expected source row counts, keys, relationships, and provenance."""
    competitions = store.read("competitions")
    seasons = store.read("seasons")
    teams = store.read("teams")
    fixtures = store.read("fixtures")
    results = store.read("results")

    errors: list[str] = []
    warnings: list[str] = []
    expected_competition_ids = {
        item["competition_id"] for item in catalogue["competitions"]
    }
    actual_competition_ids = {row["competition_id"] for row in competitions}
    if expected_competition_ids != actual_competition_ids:
        errors.append(
            "Competition coverage mismatch: "
            f"expected={sorted(expected_competition_ids)}, "
            f"actual={sorted(actual_competition_ids)}"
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
    for fixture in fixtures:
        if fixture.get("home_team_id") not in team_ids:
            errors.append(f"Fixture {fixture.get('fixture_id')} has unknown home team")
        if fixture.get("away_team_id") not in team_ids:
            errors.append(f"Fixture {fixture.get('fixture_id')} has unknown away team")
        if fixture.get("home_team_id") == fixture.get("away_team_id"):
            errors.append(f"Fixture {fixture.get('fixture_id')} has identical participants")
        if not fixture.get("kickoff_date"):
            errors.append(f"Fixture {fixture.get('fixture_id')} has no kickoff date")
        if fixture.get("kickoff_timezone"):
            warnings.append(
                f"Fixture {fixture.get('fixture_id')} has a timezone value; verify source evidence"
            )

    results_by_fixture = {row["fixture_id"]: row for row in results}
    for fixture in fixtures:
        has_result = fixture["fixture_id"] in results_by_fixture
        if fixture.get("status") == "finished" and not has_result:
            errors.append(f"Finished fixture {fixture['fixture_id']} has no result row")
        if has_result and fixture.get("status") != "finished":
            errors.append(f"Fixture {fixture['fixture_id']} has a result but is not finished")

    provenance_datasets = {
        "competitions": competitions,
        "seasons": seasons,
        "teams": teams,
        "fixtures": fixtures,
        "results": results,
    }
    for dataset, rows in provenance_datasets.items():
        for index, row in enumerate(rows):
            for field in ("source_id", "source_url", "retrieved_at_utc", "parser_version"):
                if not row.get(field):
                    errors.append(f"{dataset}[{index}] is missing provenance field {field}")

    competition_report = []
    for item in catalogue["competitions"]:
        competition_id = item["competition_id"]
        competition_fixtures = [
            row for row in fixtures if row["competition_id"] == competition_id
        ]
        competition_results = [
            row for row in results
            if row["fixture_id"] in {
                fixture["fixture_id"] for fixture in competition_fixtures
            }
        ]
        expected = int(item["expected_match_count"])
        actual = len(competition_fixtures)
        if actual != expected:
            errors.append(
                f"{competition_id} fixture count mismatch: expected {expected}, got {actual}"
            )
        competition_report.append({
            "competition_id": competition_id,
            "name": item["name"],
            "expected_source_rows": expected,
            "normalized_fixture_rows": actual,
            "completed_results": len(competition_results),
            "fixtures_without_results": actual - len(competition_results),
            "coverage_percent": round(actual / expected * 100, 2) if expected else None,
        })

    return {
        "audit_version": "1",
        "source_id": catalogue["source_id"],
        "retrieved_at_utc": retrieved_at_utc or datetime.now(timezone.utc).isoformat(),
        "summary": {
            "competitions": len(competitions),
            "seasons": len(seasons),
            "teams": len(teams),
            "fixtures": len(fixtures),
            "results": len(results),
            "errors": len(errors),
            "warnings": len(warnings),
            "passed": not errors,
        },
        "competitions_detail": competition_report,
        "errors": errors,
        "warnings": warnings,
    }
