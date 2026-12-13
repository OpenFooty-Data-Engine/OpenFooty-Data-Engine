"""Fail-closed preflight contract for prediction-model fixture requests."""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
import tomllib
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .source_control import (
    CONFIG_PATH as SOURCE_CONTROLS_PATH,
    operation_is_allowed,
    source_status,
)

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE_PATH = ROOT / "config" / "openfootball_competitions.toml"
SEASON_SCOPE_PATH = ROOT / "config" / "season_scope.json"
INTEGRATION_PATH = ROOT / "config" / "prediction_integration.json"
REQUEST_FIELDS = {"request_id", "competition_id", "season_id", "home_team", "away_team", "kickoff_date"}
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,79}$")


class PredictionRequestError(ValueError):
    """Malformed or out-of-scope prediction fixture request."""


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return payload


def validate_request(request: dict[str, Any], *, catalogue_path: Path = CATALOGUE_PATH,
                     season_scope_path: Path = SEASON_SCOPE_PATH,
                     enforce_current_season: bool = True) -> dict[str, str]:
    if not isinstance(request, dict) or set(request) != REQUEST_FIELDS:
        raise PredictionRequestError("Request must contain exactly the six documented fields.")
    normalized = {}
    for field in REQUEST_FIELDS:
        value = request[field]
        if not isinstance(value, str) or not value.strip():
            raise PredictionRequestError(f"{field} must be a non-empty string.")
        normalized[field] = value.strip()
    if not REQUEST_ID_PATTERN.fullmatch(normalized["request_id"]):
        raise PredictionRequestError("request_id must be 8-80 safe identifier characters.")
    if len(normalized["home_team"]) > 100 or len(normalized["away_team"]) > 100:
        raise PredictionRequestError("Team names must not exceed 100 characters.")
    if normalized["home_team"].casefold() == normalized["away_team"].casefold():
        raise PredictionRequestError("Home and away teams must be different.")
    try:
        date.fromisoformat(normalized["kickoff_date"])
    except ValueError as error:
        raise PredictionRequestError("kickoff_date must use YYYY-MM-DD.") from error
    if enforce_current_season:
        catalogue = tomllib.loads(catalogue_path.read_text(encoding="utf-8"))
        allowed = {(x["competition_id"], x["season_id"]) for x in catalogue.get("competitions", [])}
        if (normalized["competition_id"], normalized["season_id"]) not in allowed:
            raise PredictionRequestError("Competition/season is not an exact catalogue entry.")
        scope = _load_json(season_scope_path)
        current = scope.get("current_season", {}).get("id")
        policy = scope.get("policy", {})
        if normalized["season_id"].rsplit(":", 1)[-1] != current:
            raise PredictionRequestError("Only the configured current season is permitted.")
        if (
            policy.get("only_current_season") is not True
            or policy.get("previous_season_for_features") is not True
            or policy.get("maximum_active_seasons") != 2
            or policy.get("previous_season_prediction_fixture_requests") is not False
        ):
            raise PredictionRequestError("Two-season feature scope/current-season fixture policy is not explicitly enforced.")
    return normalized


def build_preflight_response(
    request: dict[str, Any],
    *,
    integration_path: Path = INTEGRATION_PATH,
    source_controls_path: Path = SOURCE_CONTROLS_PATH,
    now: datetime | None = None,
) -> dict[str, Any]:
    config = _load_json(integration_path)
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported prediction integration configuration schema.")
    enabled = config.get("integration_enabled") is True
    collection = config.get("on_demand_collection_enabled") is True
    handler = config.get("collection_handler_implemented") is True
    authorized = config.get("prediction_use_authorized") is True
    sources = config.get("eligible_sources", [])
    if not isinstance(sources, list) or any(not isinstance(x, str) for x in sources):
        raise ValueError("eligible_sources must be an array of source IDs.")
    source_gate_results = {}
    eligible_sources = []
    for source_id in sources:
        try:
            state = source_status(source_id, path=source_controls_path)
            collection_allowed = operation_is_allowed(
                source_id, "collection", path=source_controls_path
            )
            prediction_allowed = operation_is_allowed(
                source_id, "prediction", path=source_controls_path
            )
            source_gate_results[source_id] = {
                "status": state["status"],
                "collection_allowed": collection_allowed,
                "prediction_allowed": prediction_allowed,
                "eligible": prediction_allowed,
            }
            if prediction_allowed:
                eligible_sources.append(source_id)
        except (KeyError, ValueError) as error:
            source_gate_results[source_id] = {
                "status": "UNKNOWN_OR_INVALID",
                "collection_allowed": False,
                "prediction_allowed": False,
                "eligible": False,
                "reason": str(error),
            }
    ready = enabled and authorized and bool(eligible_sources)
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return {
        "schema_version": 1,
        "request_id": request["request_id"],
        "generated_at_utc": stamp.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "request_status": "READY_FOR_STORED_DATA_PREDICTION" if ready else "BLOCKED_NOT_PREDICTION_READY",
        "fixture_request": request,
        "integration_gates": {
            "integration_enabled": enabled,
            "on_demand_collection_enabled": collection,
            "collection_handler_implemented": handler,
            "prediction_use_authorized": authorized,
            "configured_sources": sources,
            "eligible_sources": eligible_sources,
            "source_gate_results": source_gate_results,
            "reason": config.get("reason", ""),
        },
        "collection_started": False,
        "data_returned": False,
        "prediction_ready": False,
        "provider_requests_attempted": 0,
        "next_action": "Implement stored-fixture lookup and prediction execution. On-demand collection is optional and may run only when selected fixture data is missing and the relevant source switch is ON."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a prediction fixture request without source access.")
    parser.add_argument("--output", default="prediction_request_response.json")
    parser.add_argument("--request-output", default=None,
                        help="Optional path for the validated, normalized fixture request.")
    args = parser.parse_args()
    raw = os.environ.get("OPENFOOTY_REQUEST_JSON", "")
    dispatch_request_id = ""
    if not raw and os.environ.get("GITHUB_EVENT_PATH"):
        event = _load_json(Path(os.environ["GITHUB_EVENT_PATH"]))
        inputs = event.get("inputs") or {}
        raw = inputs.get("request_json", "")
        dispatch_request_id = inputs.get("request_id", "")
    try:
        if not raw:
            raise PredictionRequestError("workflow_dispatch request_json input is required.")
        request = validate_request(json.loads(raw))
        if dispatch_request_id and request["request_id"] != dispatch_request_id:
            raise PredictionRequestError("request_id does not match the workflow dispatch correlation ID.")
        response = build_preflight_response(request)
        if args.request_output:
            request_path = Path(args.request_output)
            request_path.parent.mkdir(parents=True, exist_ok=True)
            request_path.write_text(
                json.dumps(request, indent=2) + "\n", encoding="utf-8"
            )
    except (json.JSONDecodeError, PredictionRequestError, OSError, ValueError) as error:
        response = {"schema_version": 1, "request_status": "REJECTED_INVALID_REQUEST",
                    "error": str(error), "collection_started": False, "data_returned": False,
                    "prediction_ready": False, "provider_requests_attempted": 0}
        Path(args.output).write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(response, indent=2))
        return 2
    Path(args.output).write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(response, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
