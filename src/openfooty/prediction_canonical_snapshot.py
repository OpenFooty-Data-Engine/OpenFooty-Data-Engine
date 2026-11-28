"""Fail-closed validation for canonical snapshots consumed by the fixture catalogue.

This validates dataset structure and referential integrity. It deliberately does
not infer kickoff timezones, fixture lifecycle, official verification, or model
readiness; those remain separate evidence gates.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .schemas import SCHEMAS, SCHEMA_VERSION

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SEASON_SCOPE = ROOT / "config" / "season_scope.json"
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class CanonicalSnapshotError(ValueError):
    """Canonical snapshot is missing or fails structural/data-integrity checks."""


def _read_dataset(root: Path, name: str) -> list[dict[str, str]]:
    path = root / f"{name}.csv"
    if not path.is_file():
        raise CanonicalSnapshotError(f"Required canonical dataset is missing: {name}.csv")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        expected = list(SCHEMAS[name])
        if reader.fieldnames != expected:
            raise CanonicalSnapshotError(
                f"{name}.csv header does not match schema v{SCHEMA_VERSION}: expected {expected}, got {reader.fieldnames}"
            )
        rows = list(reader)
    if not rows:
        raise CanonicalSnapshotError(f"Canonical dataset is empty: {name}.csv")
    return rows


def _valid_provenance(row: dict[str, str], dataset: str, index: int) -> None:
    for field in ("source_id", "source_url", "retrieved_at_utc", "parser_version"):
        if not (row.get(field) or "").strip():
            raise CanonicalSnapshotError(
                f"{dataset}.csv row {index} is missing required provenance field {field}"
            )
    if not row["source_url"].startswith("https://"):
        raise CanonicalSnapshotError(
            f"{dataset}.csv row {index} source_url must use HTTPS"
        )
    try:
        retrieved = datetime.fromisoformat(row["retrieved_at_utc"].replace("Z", "+00:00"))
    except ValueError as error:
        raise CanonicalSnapshotError(
            f"{dataset}.csv row {index} has invalid retrieved_at_utc"
        ) from error
    if retrieved.tzinfo is None or retrieved.utcoffset() != timezone.utc.utcoffset(retrieved):
        raise CanonicalSnapshotError(
            f"{dataset}.csv row {index} retrieved_at_utc must be timezone-aware UTC"
        )
    if not SHA256_PATTERN.fullmatch((row.get("record_hash") or "").lower()):
        raise CanonicalSnapshotError(
            f"{dataset}.csv row {index} record_hash must be a 64-character SHA-256"
        )


def validate_canonical_fixture_snapshot(
    data_dir: str | Path,
    *,
    current_season: str | None = None,
    season_scope_path: str | Path | None = None,
) -> dict[str, Any]:
    """Validate non-empty canonical teams/fixtures and their referential integrity."""
    root = Path(data_dir)
    if current_season is None:
        scope_path = Path(season_scope_path) if season_scope_path else DEFAULT_SEASON_SCOPE
        scope = json.loads(scope_path.read_text(encoding="utf-8"))
        current_season = scope.get("current_season", {}).get("id")
    if not isinstance(current_season, str) or not current_season.strip():
        raise CanonicalSnapshotError("Configured current-season ID is missing.")

    teams = _read_dataset(root, "teams")
    fixtures = _read_dataset(root, "fixtures")

    team_ids: set[str] = set()
    for index, row in enumerate(teams, start=2):
        team_id = (row.get("team_id") or "").strip()
        name = (row.get("name") or "").strip()
        if not team_id or not name:
            raise CanonicalSnapshotError(
                f"teams.csv row {index} requires non-empty team_id and name"
            )
        if team_id in team_ids:
            raise CanonicalSnapshotError(f"Duplicate canonical team_id: {team_id}")
        team_ids.add(team_id)
        _valid_provenance(row, "teams", index)

    fixture_ids: set[str] = set()
    current_season_count = 0
    for index, row in enumerate(fixtures, start=2):
        fixture_id = (row.get("fixture_id") or "").strip()
        competition_id = (row.get("competition_id") or "").strip()
        season_id = (row.get("season_id") or "").strip()
        home_id = (row.get("home_team_id") or "").strip()
        away_id = (row.get("away_team_id") or "").strip()
        if not all((fixture_id, competition_id, season_id, home_id, away_id)):
            raise CanonicalSnapshotError(
                f"fixtures.csv row {index} is missing fixture, competition, season or team identity"
            )
        if fixture_id in fixture_ids:
            raise CanonicalSnapshotError(f"Duplicate canonical fixture_id: {fixture_id}")
        fixture_ids.add(fixture_id)
        if home_id == away_id:
            raise CanonicalSnapshotError(f"Fixture {fixture_id} has the same home and away team")
        if home_id not in team_ids or away_id not in team_ids:
            raise CanonicalSnapshotError(
                f"Fixture {fixture_id} references a team absent from teams.csv"
            )
        try:
            date.fromisoformat((row.get("kickoff_date") or "").strip())
        except ValueError as error:
            raise CanonicalSnapshotError(
                f"Fixture {fixture_id} has an invalid source-calendar kickoff_date"
            ) from error
        if season_id.rsplit(":", 1)[-1] == current_season:
            current_season_count += 1
        _valid_provenance(row, "fixtures", index)

    if current_season_count == 0:
        raise CanonicalSnapshotError(
            f"No canonical fixtures exist for configured current season {current_season}."
        )

    return {
        "valid": True,
        "current_season": current_season,
        "team_count": len(teams),
        "fixture_count": len(fixtures),
        "current_season_fixture_count": current_season_count,
        "timezone_inference_performed": False,
        "lifecycle_verified": False,
        "prediction_readiness_granted": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a canonical fixture catalogue snapshot.")
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--season")
    parser.add_argument("--output", default="canonical_snapshot_validation.json")
    args = parser.parse_args()
    try:
        report = validate_canonical_fixture_snapshot(
            args.data_dir, current_season=args.season
        )
    except (CanonicalSnapshotError, OSError, ValueError) as error:
        report = {"valid": False, "reason": str(error)}
    Path(args.output).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
