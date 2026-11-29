"""Read-only adapter from canonical CSV snapshots to prediction contract v1.

This module never collects from providers and never writes to the canonical store.
"""
from __future__ import annotations

import csv
import json
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .prediction_request import validate_request

CONTRACT_VERSION = "openfooty-prediction-data-v1"


class StoredPredictionDataError(ValueError):
    """Stored CSV data cannot safely be read for a prediction response."""


def _read_csv(data_dir: Path, name: str) -> list[dict[str, str]]:
    path = data_dir / f"{name}.csv"
    if not path.is_file():
        raise StoredPredictionDataError(f"Required stored dataset is missing: {name}.csv")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise StoredPredictionDataError(f"Stored dataset has no header: {name}.csv")
        return list(reader)


def _utc(value: str | None, field: str) -> str | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _kickoff_utc(row: dict[str, str]) -> tuple[str | None, str | None]:
    """Convert only when both the local clock and an explicit IANA timezone exist."""
    source_date = (row.get("kickoff_date") or "").strip()
    source_time = (row.get("kickoff_time_local") or "").strip()
    timezone_name = (row.get("kickoff_timezone") or "").strip()
    if not source_date:
        return None, "kickoff_date_missing"
    if not source_time:
        return None, "kickoff_time_missing"
    if not timezone_name:
        return None, "kickoff_timezone_missing"
    try:
        local_date = date.fromisoformat(source_date)
        local_time = time.fromisoformat(source_time)
        zone = ZoneInfo(timezone_name)
        if local_time.tzinfo is not None:
            return None, "kickoff_time_must_be_local_clock_without_offset"
    except (ValueError, ZoneInfoNotFoundError):
        return None, "kickoff_timezone_or_clock_invalid"
    naive = datetime.combine(local_date, local_time)
    first = naive.replace(tzinfo=zone, fold=0)
    second = naive.replace(tzinfo=zone, fold=1)
    first_round_trip = first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
    second_round_trip = second.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
    if first_round_trip != naive and second_round_trip != naive:
        return None, "kickoff_local_time_nonexistent"
    if first.utcoffset() != second.utcoffset():
        return None, "kickoff_local_time_ambiguous"
    if first_round_trip != naive:
        return None, "kickoff_local_time_nonexistent"
    return first.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"), None


def _status(value: str | None) -> str:
    status = (value or "").strip().casefold()
    mapping = {
        "scheduled": "scheduled", "not started": "scheduled", "ns": "scheduled",
        "postponed": "postponed", "cancelled": "cancelled", "canceled": "cancelled",
        "live": "live", "in play": "live", "finished": "completed",
        "completed": "completed", "played": "completed", "ft": "completed",
    }
    return mapping.get(status, "unknown")


def _provenance(row: dict[str, str], *, fallback_source: str | None = None) -> dict[str, Any] | None:
    source_id = (row.get("source_id") or fallback_source or "").strip()
    retrieved = _utc(row.get("retrieved_at_utc"), "retrieved_at_utc")
    if not source_id or not retrieved:
        return None
    source_url = (row.get("source_url") or "").strip() or None
    source_record_id = (row.get("source_record_id") or "").strip() or None
    parser_version = (row.get("parser_version") or "").strip() or None
    # A canonical CSV row is accepted by the store; this does not assert
    # independent official-fixture verification or model-component readiness.
    return {
        "source_id": source_id,
        "source_record_id": source_record_id,
        "source_url": source_url,
        "retrieved_at_utc": retrieved,
        "source_updated_at_utc": None,
        "payload_sha256": None,
        "parser_version": parser_version,
        "validation_status": "accepted",
        "raw_evidence_ref": None,
    }


def _response(
    request_id: str,
    status: str,
    *,
    now: datetime,
    fixture: dict[str, Any] | None = None,
    profiles: dict[str, Any] | None = None,
    missing: list[str] | None = None,
    invalid: list[dict[str, str]] | None = None,
    conflicts: list[dict[str, str]] | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    stamp = now.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "contract_version": CONTRACT_VERSION,
        "request_id": request_id,
        "generated_at_utc": stamp,
        "response_status": status,
        "fixture": fixture,
        "team_profiles": profiles or {"home": None, "away": None},
        "diagnostics": {
            "missing_fields": sorted(set(missing or [])),
            "invalid_observations": invalid or [],
            "conflicts": conflicts or [],
            "warnings": warnings or [],
        },
    }


def build_stored_prediction_response(
    request: dict[str, Any],
    *,
    data_dir: str | Path,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Resolve one exact stored fixture and return its evidence without mutation."""
    normalized = validate_request(request)
    generated = now or datetime.now(timezone.utc)
    if generated.tzinfo is None or generated.utcoffset() is None:
        raise ValueError("now must be timezone-aware.")

    root = Path(data_dir)
    fixtures = _read_csv(root, "fixtures")
    teams = _read_csv(root, "teams")
    results = _read_csv(root, "results")
    statistics = _read_csv(root, "match_statistics")

    team_names: dict[str, list[dict[str, str]]] = {}
    for team in teams:
        name = (team.get("name") or "").strip().casefold()
        if name:
            team_names.setdefault(name, []).append(team)
    home_matches = team_names.get(normalized["home_team"].casefold(), [])
    away_matches = team_names.get(normalized["away_team"].casefold(), [])
    if len(home_matches) != 1 or len(away_matches) != 1:
        return _response(
            normalized["request_id"], "FIXTURE_NOT_FOUND", now=generated,
            missing=["canonical_home_team_id", "canonical_away_team_id"],
            warnings=["Team names must resolve exactly once in the stored canonical team catalogue."],
        )
    home_id, away_id = home_matches[0].get("team_id", ""), away_matches[0].get("team_id", "")
    candidates = [
        row for row in fixtures
        if row.get("competition_id") == normalized["competition_id"]
        and row.get("season_id") == normalized["season_id"]
        and row.get("home_team_id") == home_id
        and row.get("away_team_id") == away_id
        and row.get("kickoff_date") == normalized["kickoff_date"]
    ]
    if not candidates:
        return _response(
            normalized["request_id"], "FIXTURE_NOT_FOUND", now=generated,
            missing=["canonical_fixture"],
        )
    if len(candidates) != 1:
        return _response(
            normalized["request_id"], "FIXTURE_AMBIGUOUS", now=generated,
            missing=["unique_canonical_fixture"],
            conflicts=[{"field": "fixture_identity", "reason": f"{len(candidates)} exact canonical rows matched the request."}],
        )

    row = candidates[0]
    kickoff, kickoff_error = _kickoff_utc(row)
    provenance = _provenance(row)
    missing: list[str] = []
    invalid: list[dict[str, str]] = []
    if kickoff_error:
        missing.append(f"fixture.{kickoff_error}")
    if provenance is None:
        missing.append("fixture.source_provenance")
        invalid.append({"field": "fixture.provenance", "reason": "Canonical fixture row lacks a valid source ID or UTC retrieval timestamp."})
    if not kickoff or provenance is None:
        return _response(
            normalized["request_id"], "DATA_INCOMPLETE", now=generated,
            missing=missing, invalid=invalid,
            warnings=["The exact canonical fixture row exists, but it cannot be returned as a verified UTC fixture envelope. No timezone was inferred."],
        )

    result_by_fixture = {item.get("fixture_id"): item for item in results}
    stats_by_fixture: dict[str, list[dict[str, str]]] = {}
    for item in statistics:
        stats_by_fixture.setdefault(item.get("fixture_id", ""), []).append(item)

    def profile(team_id: str, team_name: str) -> dict[str, Any]:
        history: list[tuple[str, dict[str, Any]]] = []
        for past in fixtures:
            if past.get("competition_id") != normalized["competition_id"] or past.get("season_id") != normalized["season_id"]:
                continue
            if team_id not in {past.get("home_team_id"), past.get("away_team_id")}:
                continue
            past_result = result_by_fixture.get(past.get("fixture_id"))
            if not past_result:
                continue
            past_kickoff, past_error = _kickoff_utc(past)
            if not past_kickoff or past_error or past_kickoff >= kickoff:
                continue
            is_home = past.get("home_team_id") == team_id
            opponent_id = past.get("away_team_id") if is_home else past.get("home_team_id")
            opponent = next((x for x in teams if x.get("team_id") == opponent_id), {})
            home_score = past_result.get("home_score", "")
            away_score = past_result.get("away_score", "")
            try:
                goals_for = float(home_score if is_home else away_score)
                goals_against = float(away_score if is_home else home_score)
            except (TypeError, ValueError):
                continue
            stat_values: dict[str, float | None] = {}
            for stat in stats_by_fixture.get(past.get("fixture_id", ""), []):
                if stat.get("team_id") != team_id:
                    continue
                try:
                    stat_values[stat.get("statistic", "unknown")] = float(stat.get("value", ""))
                except (TypeError, ValueError):
                    stat_values[stat.get("statistic", "unknown")] = None
            match_provenance = _provenance(past)
            if match_provenance is None:
                continue
            match = {
                "fixture_id": past.get("fixture_id", ""),
                "kickoff_at_utc": past_kickoff,
                "venue": "home" if is_home else "away",
                "opponent_id": opponent_id or None,
                "opponent_name": opponent.get("name") or None,
                "goals_for": goals_for,
                "goals_against": goals_against,
                "opponent_strength": None,
                "statistics": stat_values,
                "source_provenance": [match_provenance],
            }
            history.append((past_kickoff, match))
        history.sort(key=lambda item: item[0])
        recent = [item[1] for item in history[-10:]]
        return {
            "team_id": team_id,
            "team_name": team_name,
            "recent_matches": recent,
            "availability": {"status": "unknown", "players": [], "source_provenance": []},
            "source_provenance": [],
        }

    fixture = {
        "fixture_id": row.get("fixture_id", ""),
        "competition_id": row.get("competition_id", ""),
        "season_id": row.get("season_id", ""),
        "home_team_id": home_id,
        "away_team_id": away_id,
        "home_team": home_matches[0].get("name", normalized["home_team"]),
        "away_team": away_matches[0].get("name", normalized["away_team"]),
        "kickoff_at_utc": kickoff,
        "status": _status(row.get("status")),
        "source_provenance": [provenance],
    }
    profiles = {
        "home": profile(home_id, fixture["home_team"]),
        "away": profile(away_id, fixture["away_team"]),
    }
    for side in ("home", "away"):
        if len(profiles[side]["recent_matches"]) < 10:
            missing.append(f"team_profiles.{side}.recent_matches")
        if not profiles[side]["recent_matches"]:
            missing.append(f"team_profiles.{side}.recent_matches.no_verified_utc_history")
        missing.append(f"team_profiles.{side}.availability")
        missing.append(f"team_profiles.{side}.opponent_strength")
        missing.append(f"team_profiles.{side}.tactical_analysis")

    status = "DATA_AVAILABLE"
    warnings = [
        "DATA_AVAILABLE confirms a stored data envelope only; the prediction app must apply its own freshness and strict component-readiness gates.",
        "No provider requests were made. The adapter reads only the supplied canonical CSV snapshot.",
    ]
    if fixture["status"] != "scheduled":
        status = "DATA_INCOMPLETE"
        missing.append("fixture.status_not_confirmed_scheduled")
        warnings.append("The stored fixture is not explicitly scheduled; it must not enter the future-prediction path.")
    return _response(
        normalized["request_id"], status, now=generated,
        fixture=fixture, profiles=profiles, missing=missing, invalid=invalid,
        warnings=warnings,
    )


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Build a read-only prediction response from stored canonical CSVs.")
    parser.add_argument("--request", required=True, help="JSON file containing the exact fixture request.")
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="prediction_data_response.json")
    parser.add_argument(
        "--snapshot-error",
        default="",
        help="Reason the workflow could not provide a fresh canonical snapshot.",
    )
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    if args.snapshot_error.strip():
        request_id = request.get("request_id") if isinstance(request, dict) else None
        if not isinstance(request_id, str) or len(request_id) < 8:
            raise ValueError("A valid request_id is required to report a missing canonical snapshot.")
        response = _response(
            request_id, "ERROR", now=datetime.now(timezone.utc),
            missing=["canonical_snapshot"],
            warnings=["Stored-data lookup failed closed; no provider request was attempted."],
        )
        response["error"] = {
            "code": "NO_FRESH_CANONICAL_SNAPSHOT",
            "message": args.snapshot_error.strip(),
        }
    else:
        try:
            response = build_stored_prediction_response(request, data_dir=args.data_dir)
        except (StoredPredictionDataError, OSError, ValueError) as error:
            request_id = request.get("request_id") if isinstance(request, dict) else None
            if not isinstance(request_id, str) or len(request_id) < 8:
                raise
            response = _response(
                request_id, "ERROR", now=datetime.now(timezone.utc),
                missing=["canonical_snapshot"],
                warnings=["Stored-data lookup failed closed; no provider request was attempted."],
            )
            response["error"] = {"code": "STORED_DATA_UNAVAILABLE", "message": str(error)}
    Path(args.output).write_text(json.dumps(response, indent=2) + chr(10), encoding="utf-8")
    print(json.dumps(response, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
