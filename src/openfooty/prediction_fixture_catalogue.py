"""Read-only catalogue search over the latest canonical CSV snapshot.

Fixture dates are returned as source-calendar dates. The catalogue never
assumes a timezone or treats a future date as proof of scheduled lifecycle.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .prediction_data_adapter import _kickoff_utc, _provenance

ROOT = Path(__file__).resolve().parents[2]
SEASON_SCOPE_PATH = ROOT / "config" / "season_scope.json"
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,79}$")
CONTRACT_VERSION = "openfooty-fixture-catalogue-v1"
REQUEST_FIELDS = {"request_id", "search_term", "competition_id", "season_id", "window_days"}


class FixtureCatalogueError(ValueError):
    """Invalid catalogue request or unavailable stored dataset."""


def _read_csv(data_dir: Path, name: str) -> list[dict[str, str]]:
    path = data_dir / f"{name}.csv"
    if not path.is_file():
        raise FixtureCatalogueError(f"Required stored dataset is missing: {name}.csv")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise FixtureCatalogueError(f"Stored dataset has no header: {name}.csv")
        return list(reader)


def validate_catalogue_request(request: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(request, dict) or set(request) != REQUEST_FIELDS:
        raise FixtureCatalogueError("Catalogue request must contain exactly the five documented fields.")
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not REQUEST_ID_PATTERN.fullmatch(request_id):
        raise FixtureCatalogueError("request_id must be 8-80 safe identifier characters.")
    normalized: dict[str, Any] = {"request_id": request_id}
    for field in ("search_term", "competition_id", "season_id"):
        value = request.get(field)
        if not isinstance(value, str):
            raise FixtureCatalogueError(f"{field} must be a string.")
        normalized[field] = value.strip()
    if len(normalized["search_term"]) > 100:
        raise FixtureCatalogueError("search_term must not exceed 100 characters.")
    if len(normalized["competition_id"]) > 100 or len(normalized["season_id"]) > 100:
        raise FixtureCatalogueError("competition_id and season_id must not exceed 100 characters.")
    days = request.get("window_days")
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 14:
        raise FixtureCatalogueError("window_days must be an integer from 1 through 14.")
    normalized["window_days"] = days
    scope = json.loads(SEASON_SCOPE_PATH.read_text(encoding="utf-8"))
    current = scope.get("current_season", {}).get("id")
    if not isinstance(current, str) or not current:
        raise FixtureCatalogueError("Current-season scope is not configured.")
    if normalized["season_id"] and normalized["season_id"].rsplit(":", 1)[-1] != current:
        raise FixtureCatalogueError("Only the configured current season is permitted.")
    normalized["current_season"] = current
    return normalized


def build_fixture_catalogue(
    request: dict[str, Any],
    *,
    data_dir: str | Path,
    now: datetime | None = None,
    max_results: int | None = None,
) -> dict[str, Any]:
    normalized = validate_catalogue_request(request)
    generated = now or datetime.now(timezone.utc)
    if generated.tzinfo is None or generated.utcoffset() is None:
        raise ValueError("now must be timezone-aware.")
    start = generated.astimezone(timezone.utc).date()
    end = start + timedelta(days=normalized["window_days"])
    root = Path(data_dir)
    fixtures = _read_csv(root, "fixtures")
    teams = _read_csv(root, "teams")
    team_names = {row.get("team_id", ""): row.get("name", "") for row in teams}
    selected: list[dict[str, Any]] = []
    search = normalized["search_term"].casefold()
    current_suffix = normalized["current_season"]
    for row in fixtures:
        season_id = (row.get("season_id") or "").strip()
        if season_id.rsplit(":", 1)[-1] != current_suffix:
            continue
        if normalized["season_id"] and season_id != normalized["season_id"]:
            continue
        if normalized["competition_id"] and row.get("competition_id") != normalized["competition_id"]:
            continue
        source_date = (row.get("kickoff_date") or "").strip()
        try:
            parsed_date = date.fromisoformat(source_date)
        except ValueError:
            continue
        if not start <= parsed_date <= end:
            continue
        home_id = (row.get("home_team_id") or "").strip()
        away_id = (row.get("away_team_id") or "").strip()
        home_name = team_names.get(home_id, "")
        away_name = team_names.get(away_id, "")
        if not home_name or not away_name:
            continue
        if search and search not in home_name.casefold() and search not in away_name.casefold():
            continue
        kickoff, kickoff_error = _kickoff_utc(row)
        provenance = _provenance(row)
        missing: list[str] = []
        if kickoff_error:
            missing.append(kickoff_error)
        if provenance is None:
            missing.append("source_provenance_missing_or_invalid")
        # Canonical source CSVs do not provide an independently verified
        # fixture lifecycle. Preserve their raw status value, but expose the
        # lifecycle as unknown and never mark a catalogue row prediction-ready.
        selected.append({
            "fixture_id": row.get("fixture_id", ""),
            "competition_id": row.get("competition_id", ""),
            "season_id": season_id,
            "home_team_id": home_id,
            "away_team_id": away_id,
            "home_team": home_name,
            "away_team": away_name,
            "source_calendar_date": source_date,
            "source_clock_time": (row.get("kickoff_time_local") or "").strip() or None,
            "source_timezone": (row.get("kickoff_timezone") or "").strip() or None,
            "kickoff_at_utc": kickoff,
            "source_status_value": (row.get("status") or "").strip() or None,
            "lifecycle_status": "unknown",
            "prediction_ready": False,
            "missing_fields": missing,
            "source_provenance": [provenance] if provenance else [],
        })
    selected.sort(key=lambda item: (
        item["source_calendar_date"], item["competition_id"],
        item["home_team"].casefold(), item["away_team"].casefold(), item["fixture_id"],
    ))
    total = len(selected)
    truncated = max_results is not None and total > max_results
    if max_results is not None:
        selected = selected[:max_results]
    warnings = [
        "Catalogue dates are source-calendar dates, not UTC dates.",
        "A future source-calendar date does not prove the fixture is scheduled or its lifecycle is current.",
        "Every catalogue row remains prediction_ready=false until fixture identity, kickoff instant, lifecycle and feature readiness are independently established.",
        "This is a read-only view of the supplied canonical CSV snapshot; no provider request or canonical write occurs.",
    ]
    if any(item["kickoff_at_utc"] is None for item in selected):
        warnings.append("Some rows have no verified UTC kickoff; no timezone was inferred.")
    stamp = generated.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "contract_version": CONTRACT_VERSION,
        "request_id": normalized["request_id"],
        "generated_at_utc": stamp,
        "source_calendar_window": {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "window_days": normalized["window_days"],
        },
        "response_status": "CATALOGUE_AVAILABLE" if selected else "NO_FIXTURES_FOUND",
        "fixtures": selected,
        "diagnostics": {
            "matched_count": total,
            "returned_count": len(selected),
            "truncated": truncated,
            "warnings": warnings,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Search stored canonical fixtures without provider access.")
    parser.add_argument("--request", required=True, help="JSON file containing the catalogue request.")
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="fixture_catalogue_response.json")
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    try:
        response = build_fixture_catalogue(request, data_dir=args.data_dir)
    except (FixtureCatalogueError, OSError, ValueError) as error:
        request_id = request.get("request_id") if isinstance(request, dict) else None
        if not isinstance(request_id, str) or not REQUEST_ID_PATTERN.fullmatch(request_id):
            raise
        generated = datetime.now(timezone.utc)
        start = generated.date()
        days = request.get("window_days", 7) if isinstance(request.get("window_days", 7), int) else 7
        days = min(14, max(1, days))
        response = {
            "contract_version": CONTRACT_VERSION,
            "request_id": request_id,
            "generated_at_utc": generated.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "source_calendar_window": {
                "start_date": start.isoformat(),
                "end_date": (start + timedelta(days=days)).isoformat(),
                "window_days": days,
            },
            "response_status": "ERROR",
            "fixtures": [],
            "diagnostics": {
                "matched_count": 0, "returned_count": 0, "truncated": False,
                "warnings": ["Stored fixture catalogue lookup failed closed; no provider request was attempted."],
            },
            "error": {"code": "STORED_CATALOGUE_UNAVAILABLE", "message": str(error)},
        }
    Path(args.output).write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(response, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
