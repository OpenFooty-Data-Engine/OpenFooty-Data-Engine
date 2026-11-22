"""Bounded, switch-gated SportsAPI Pro match-detail provenance/identity probe.

The endpoint is the same provider as the schedule snapshot. Its response is
therefore same-source metadata, never independent corroboration. Raw responses
and hashes are retained in the private Actions artifact only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openfooty import source_control
from openfooty.source_control import SourceControlError

SOURCE_ID = "sportsapipro"
OPERATION = "qualification"
MAX_DETAIL_REQUESTS = 40
MIN_REQUEST_INTERVAL_SECONDS = 1.0
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/CyGhJa002/OpenFooty-Data-Engine)"
API_VERSION = "v2"
API_BASE_URL = "https://api.sportsapipro.com/v2/football"
API_BASES = (f"{API_BASE_URL}/api/match/{{event_id}}",)
VERIFICATION_FIELDS = (
    "home_team",
    "away_team",
    "competition",
    "country",
    "kickoff_utc",
    "status",
)
PROVENANCE_TERMS = ("source", "provider", "origin", "feed", "upstream", "vendor", "attribution")
NON_LINEAGE_PROVIDER_CONTEXTS = {"odds", "bookmaker", "market", "betting", "price", "prices"}
IDENTIFIER_PATHS = (
    "id",
    "customId",
    "detailId",
    "season.id",
    "season.name",
    "season.year",
    "tournament.id",
    "tournament.name",
    "uniqueTournament.id",
    "uniqueTournament.name",
    "homeTeam.id",
    "homeTeam.name",
    "awayTeam.id",
    "awayTeam.name",
    "status.type",
    "startTimestamp",
    "venue.id",
    "venue.name",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _safe_headers(headers: Any) -> dict[str, str]:
    allowed = {
        "content-type",
        "date",
        "retry-after",
        "x-ratelimit-limit",
        "x-ratelimit-remaining",
        "x-ratelimit-reset",
        "x-request-id",
        "request-id",
    }
    if headers is None:
        return {}
    return {
        str(key).lower(): str(value)
        for key, value in headers.items()
        if str(key).lower() in allowed
    }


def _request(url: str, api_key: str, *, opener: Callable = urlopen) -> tuple[int | None, bytes, dict, str | None]:
    request = Request(
        url,
        headers={
            "x-api-key": api_key,
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    try:
        response = opener(request, timeout=25)
        with response:
            body = response.read()
            return (
                int(getattr(response, "status", 200)),
                body,
                _safe_headers(getattr(response, "headers", None)),
                None,
            )
    except HTTPError as error:
        body = error.read()
        return int(error.code), body, _safe_headers(error.headers), str(error)
    except URLError as error:
        return None, b"", {}, str(error)


def _event_object(payload: Any) -> dict:
    if not isinstance(payload, dict):
        return {}
    if isinstance(payload.get("match"), dict):
        return payload["match"]
    data = payload.get("data")
    if isinstance(data, dict) and isinstance(data.get("event"), dict):
        return data["event"]
    if isinstance(payload.get("event"), dict):
        return payload["event"]
    return {}


def _path_value(payload: Any, path: str) -> Any:
    value = payload
    for part in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def _walk_provenance_fields(value: Any, path: str = "") -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            current = f"{path}.{key}" if path else str(key)
            if any(term in str(key).lower() for term in PROVENANCE_TERMS):
                found.append({"path": current, "value": child})
            found.extend(_walk_provenance_fields(child, current))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_walk_provenance_fields(child, f"{path}[{index}]"))
    return found


def _identifier_candidates(event: dict) -> dict[str, Any]:
    return {
        path: _path_value(event, path)
        for path in IDENTIFIER_PATHS
        if _path_value(event, path) is not None
    }

def _is_non_lineage_provider_path(path: str) -> bool:
    segments = [
        segment.split("[", 1)[0].casefold()
        for segment in path.replace("]", "").split(".")
    ]
    return any(segment in NON_LINEAGE_PROVIDER_CONTEXTS for segment in segments)


def _first_value(payload: dict, paths: tuple[str, ...]) -> Any:
    for path in paths:
        value = _path_value(payload, path)
        if value not in (None, ""):
            return value
    return None


def _normal(value: Any) -> str | None:
    if value is None:
        return None
    return str(value).strip().casefold()


def _comparison(field: str, observed: Any, expected: Any) -> dict[str, Any]:
    if observed is None or expected is None:
        state = "not_available"
    else:
        state = "match" if _normal(observed) == _normal(expected) else "mismatch"
    return {
        "field": field,
        "match_detail_value": observed,
        "schedule_sample_value": expected,
        "state": state,
    }


def _same_provider_comparison(event: dict, sample: dict) -> list[dict[str, Any]]:
    kickoff = _path_value(event, "startTimestamp")
    kickoff_utc = None
    if isinstance(kickoff, (int, float)):
        kickoff_utc = (
            datetime.fromtimestamp(kickoff, tz=timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )
    country = _first_value(
        event,
        (
            "tournament.category.country.alpha2",
            "tournament.category.alpha2",
            "uniqueTournament.category.country.alpha2",
            "uniqueTournament.category.alpha2",
        ),
    )
    return [
        _comparison("home_team_id", _path_value(event, "homeTeam.id"), sample.get("home_team_id")),
        _comparison("home_team_name", _path_value(event, "homeTeam.name"), sample.get("home_team_name")),
        _comparison("away_team_id", _path_value(event, "awayTeam.id"), sample.get("away_team_id")),
        _comparison("away_team_name", _path_value(event, "awayTeam.name"), sample.get("away_team_name")),
        _comparison("tournament_name", _path_value(event, "tournament.name"), sample.get("tournament_name")),
        _comparison(
            "unique_tournament_name",
            _path_value(event, "uniqueTournament.name"),
            sample.get("unique_tournament_name"),
        ),
        _comparison("country_alpha2", country, sample.get("country_alpha2")),
        _comparison("kickoff_utc", kickoff_utc, sample.get("kickoff_utc")),
        _comparison("status", _path_value(event, "status.type"), sample.get("status")),
    ]


def _unverified_candidates(manifest: dict, records: list[dict]) -> list[dict]:
    records_by_id = {str(item.get("event_id")): item for item in records}
    candidates = []
    for sample in manifest.get("sample", []):
        event_id = str(sample.get("event_id", ""))
        record = records_by_id.get(event_id)
        if not event_id or not isinstance(record, dict):
            continue
        field_results = record.get("field_results", {})
        missing_fields = [
            field for field in VERIFICATION_FIELDS
            if not isinstance(field_results.get(field), dict)
            or field_results[field].get("outcome") == "not_checked"
        ]
        if missing_fields:
            candidate = dict(sample)
            candidate["missing_fields"] = missing_fields
            candidates.append(candidate)
    seed = str(manifest.get("seed", ""))
    candidates.sort(
        key=lambda item: hashlib.sha256(
            f"{seed}:{item['event_id']}".encode("utf-8")
        ).hexdigest()
    )
    return candidates


def _load_previous_state(path: str | Path | None) -> dict:
    if not path or not Path(path).is_file():
        return {
            "attempted_event_ids": [],
            "successful_event_ids": [],
            "failed_event_ids": [],
            "resolved_season_tournament_ids": [],
            "season_metadata_by_tournament_id": {},
        }
    payload = _read_json(path)
    if not isinstance(payload, dict):
        raise ValueError("Previous probe state must be a JSON object.")
    payload.setdefault("resolved_season_tournament_ids", [])
    payload.setdefault("season_metadata_by_tournament_id", {})
    return payload


def _prioritize_season_metadata_candidates(
    candidates: list[dict],
    *,
    seed: str,
    resolved_tournament_ids: set[str],
) -> list[dict]:
    """Probe one event per unresolved per-season tournament before duplicate fixtures."""
    grouped: dict[str, list[dict]] = {}
    without_tournament: list[dict] = []
    for item in candidates:
        tournament_id = item.get("tournament_id")
        if tournament_id in (None, ""):
            without_tournament.append(item)
        else:
            grouped.setdefault(str(tournament_id), []).append(item)

    def rank(item: dict) -> str:
        return hashlib.sha256(
            f"{seed}:{item.get('event_id', '')}".encode("utf-8")
        ).hexdigest()

    for group in grouped.values():
        group.sort(key=rank)
    unresolved = [
        group for tournament_id, group in grouped.items()
        if tournament_id not in resolved_tournament_ids
    ]
    resolved = [
        group for tournament_id, group in grouped.items()
        if tournament_id in resolved_tournament_ids
    ]
    unresolved.sort(key=lambda group: rank(group[0]))
    resolved.sort(key=lambda group: rank(group[0]))
    without_tournament.sort(key=rank)

    # First cover as many distinct unresolved tournament IDs as possible.
    # Then use remaining budget on other candidates while retaining determinism.
    representatives = [group[0] for group in unresolved]
    representatives.extend(group[0] for group in resolved)
    duplicates = [item for group in unresolved + resolved for item in group[1:]]
    duplicates.sort(key=rank)
    return representatives + duplicates + without_tournament


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def run_probe(
    *,
    manifest_path: str | Path,
    records_path: str | Path,
    output_dir: str | Path,
    previous_state_path: str | Path | None = None,
    sample_run_id: str | None = None,
    previous_probe_run_id: str | None = None,
    max_requests: int = MAX_DETAIL_REQUESTS,
    api_key: str | None = None,
    opener: Callable = urlopen,
    control_path: str | Path | None = None,
) -> dict:
    if not 1 <= max_requests <= MAX_DETAIL_REQUESTS:
        raise ValueError(f"max_requests must be between 1 and {MAX_DETAIL_REQUESTS}")
    root = Path(output_dir)
    raw_dir = root / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    generated_at = utc_now()
    report: dict[str, Any] = {
        "schema_version": 1,
        "report_type": "sportsapipro_match_detail_qualification_probe",
        "source_id": SOURCE_ID,
        "operation": OPERATION,
        "api_version": API_VERSION,
        "documented_base_url": API_BASE_URL,
        "documented_match_detail_endpoint_template": API_BASES[0],
        "provider_documentation_context": {
            "terms_url": "https://sportsapipro.com/terms",
            "changelog_url": "https://docs.sportsapipro.com/changelog",
            "match_endpoint_docs_url": "https://docs.sportsapipro.com/api-reference/football-v2/match",
            "data_rights_url": "https://docs.sportsapipro.com/data-rights",
            "aggregation_disclosed": True,
            "named_upstream_providers_disclosed": False,
            "version_policy": "Public changelog states V1, V2 and V3 are independent API versions sourced from different providers; this probe covers V2 only.",
            "retention_boundary": "Raw responses and provenance metadata are retained for private internal audit only; no public raw-response redistribution.",
        },
        "generated_at_utc": generated_at,
        "sample_run_id": sample_run_id,
        "previous_probe_run_id": previous_probe_run_id,
        "max_requests": max_requests,
        "provider_requests_attempted": 0,
        "selected_event_count": 0,
        "successful_detail_responses": 0,
        "failed_detail_responses": 0,
        "provenance_field_events": 0,
        "results": [],
        "limitations": [
            "Match-detail responses come from SportsAPI Pro itself and are not independent corroboration.",
            "SportsAPI Pro's public terms describe an aggregated service using public sources, original processing and licensed third-party providers, but do not name the upstream providers.",
            "Its public changelog says V1, V2 and V3 are independently sourced versions; this probe examines V2 only.",
            "Candidate source/provider/origin/feed keys are not proof of upstream identity; manual semantic review is required.",
            "Odds, bookmaker, market and betting provider identifiers are excluded from event-level lineage candidates.",
            "customId and detailId are opaque candidate identifiers; no upstream source identity is inferred from them.",
            "Raw responses are retained only in this private qualification artifact; nothing is promoted to canonical storage or prediction use.",
        ],
    }
    try:
        source_control.require_source_operation(
            SOURCE_ID, OPERATION, path=control_path or source_control.CONFIG_PATH
        )
    except SourceControlError as error:
        report.update({
            "decision": "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_NOT_ALLOWED",
            "source_gate_error": str(error),
            "provider_requests_attempted": 0,
        })
        previous = _load_previous_state(previous_state_path)
        _write_json(root / "match_detail_probe_report.json", report)
        _write_json(root / "probe_state.json", previous)
        return report

    key = (api_key if api_key is not None else os.environ.get("SPORTSAPI_PRO_API_KEY", "")).strip()
    if not key:
        report.update({
            "decision": "BLOCKED_MISSING_CREDENTIAL",
            "provider_requests_attempted": 0,
        })
        _write_json(root / "match_detail_probe_report.json", report)
        raise ValueError("SPORTSAPI_PRO_API_KEY is not configured; no provider request was sent.")

    manifest = _read_json(manifest_path)
    records = _read_json(records_path)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("sample"), list):
        raise ValueError("Sample manifest must contain a sample array.")
    if not isinstance(records, list):
        raise ValueError("Verification records must be a JSON array.")

    previous = _load_previous_state(previous_state_path)
    already_attempted = {str(value) for value in previous.get("attempted_event_ids", [])}
    resolved_tournament_ids = {
        str(value) for value in previous.get("resolved_season_tournament_ids", [])
    }
    season_metadata_by_tournament_id = dict(
        previous.get("season_metadata_by_tournament_id", {})
    )
    candidates = [
        item for item in _unverified_candidates(manifest, records)
        if str(item["event_id"]) not in already_attempted
    ]
    ordered_candidates = _prioritize_season_metadata_candidates(
        candidates,
        seed=str(manifest.get("seed", "")),
        resolved_tournament_ids=resolved_tournament_ids,
    )
    selected = ordered_candidates[:max_requests]
    selected_tournament_ids = [
        str(item["tournament_id"])
        for item in selected
        if item.get("tournament_id") not in (None, "")
    ]
    sample_tournament_ids = {
        str(item["tournament_id"])
        for item in manifest.get("sample", [])
        if item.get("tournament_id") not in (None, "")
    }
    report.update({
        "remaining_unprobed_candidates": len(candidates),
        "selected_event_count": len(selected),
        "remaining_after_this_run": max(0, len(candidates) - len(selected)),
        "selected_event_ids": [str(item["event_id"]) for item in selected],
        "selected_tournament_ids": selected_tournament_ids,
        "selected_unique_tournament_count": len(set(selected_tournament_ids)),
        "previously_attempted_event_count": len(already_attempted),
        "season_metadata_probe_policy": "one event per unresolved tournament_id first; each successful season.id resolves that tournament_id for subsequent rotations",
        "sample_unique_tournament_count": len(sample_tournament_ids),
    })
    if not selected:
        report["decision"] = "NO_UNPROBED_SAMPLE_FIXTURES_REMAIN"
        _write_json(root / "match_detail_probe_report.json", report)
        _write_json(root / "probe_state.json", previous)
        return report

    attempted_ids = list(already_attempted)
    successful_ids = {str(value) for value in previous.get("successful_event_ids", [])}
    failed_ids = {str(value) for value in previous.get("failed_event_ids", [])}
    chosen_base: str | None = None
    last_request_at: float | None = None
    endpoint_resolution_failed = False

    def perform(url: str) -> dict[str, Any]:
        nonlocal last_request_at
        source_control.require_source_operation(
            SOURCE_ID, OPERATION, path=control_path or source_control.CONFIG_PATH
        )
        if last_request_at is not None:
            delay = MIN_REQUEST_INTERVAL_SECONDS - (time.monotonic() - last_request_at)
            if delay > 0:
                time.sleep(delay)
        last_request_at = time.monotonic()
        status, body, headers, error = _request(url, key, opener=opener)
        report["provider_requests_attempted"] += 1
        raw_file = None
        if body:
            raw_file = f"{url.rsplit('/', 1)[-1].split('?', 1)[0]}-{report['provider_requests_attempted']}.raw"
            (raw_dir / raw_file).write_bytes(body)
        return {
            "url": url,
            "http_status": status,
            "retrieved_at_utc": utc_now(),
            "body_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest() if body else None,
            "raw_file": f"raw/{raw_file}" if raw_file else None,
            "response_headers": headers,
            "transport_error": error,
            "_body": body,
        }

    for sample in selected:
        event_id = str(sample["event_id"])
        attempts: list[dict[str, Any]] = []
        try:
            if chosen_base is None:
                for base in API_BASES:
                    if report["provider_requests_attempted"] >= max_requests:
                        break
                    attempt = perform(base.format(event_id=event_id))
                    attempts.append(attempt)
                    if attempt["http_status"] == 200:
                        chosen_base = base
                        break
                    if attempt["http_status"] not in (404, None):
                        chosen_base = base
                        break
                if chosen_base is None:
                    endpoint_resolution_failed = True
                    report["results"].append({
                        "event_id": event_id,
                        "sample": sample,
                        "attempts": [{k: v for k, v in item.items() if k != "_body"} for item in attempts],
                        "decision": "MATCH_DETAIL_ENDPOINT_NOT_RESOLVED",
                    })
                    break
            else:
                if report["provider_requests_attempted"] >= max_requests:
                    break
                attempts.append(perform(chosen_base.format(event_id=event_id)))
        except SourceControlError as error:
            report["switch_interruption"] = str(error)
            report["stop_reason"] = f"Source switch/operation gate changed during run: {error}"
            break

        final_attempt = attempts[-1]
        body = final_attempt.pop("_body")
        payload = None
        json_error = None
        if body and final_attempt["http_status"] == 200:
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                json_error = f"{type(error).__name__}: {error}"
        event = _event_object(payload) if payload is not None else {}
        provenance = _walk_provenance_fields(payload) if isinstance(payload, dict) else []
        event_provenance_all = _walk_provenance_fields(event) if event else []
        event_provenance = [
            item for item in event_provenance_all
            if not _is_non_lineage_provider_path(item["path"])
        ]
        excluded_non_lineage_provenance = [
            item for item in event_provenance_all
            if _is_non_lineage_provider_path(item["path"])
        ]
        identifiers = _identifier_candidates(event)
        season_metadata = {
            "season_id": _path_value(event, "season.id"),
            "season_name": _path_value(event, "season.name"),
            "season_year": _path_value(event, "season.year"),
            "tournament_id": sample.get("tournament_id"),
            "unique_tournament_id": sample.get("unique_tournament_id"),
        }
        result = {
            "event_id": event_id,
            "sample": sample,
            "season_metadata": season_metadata,
            "attempts": [{k: v for k, v in item.items() if k != "_body"} for item in attempts],
            "http_status": final_attempt["http_status"],
            "json_error": json_error,
            "top_level_keys": sorted(payload.keys()) if isinstance(payload, dict) else [],
            "event_keys": sorted(event.keys()),
            "provenance_key_paths": provenance,
            "event_level_candidate_provenance_paths": event_provenance,
            "excluded_non_lineage_provider_paths": excluded_non_lineage_provenance,
            "identifier_candidates": identifiers,
            "same_provider_schedule_comparison": (
                _same_provider_comparison(event, sample) if event else []
            ),
        }
        report["results"].append(result)
        status = final_attempt["http_status"]
        if status in (401, 403, 429) or status is None or (isinstance(status, int) and status >= 500):
            report["failed_detail_responses"] += 1
            report["stop_reason"] = f"Provider/transport failure ({status}); stopped to protect the daily request budget."
            break
        attempted_ids.append(event_id)
        if event and status == 200:
            successful_ids.add(event_id)
            report["successful_detail_responses"] += 1
            if event_provenance:
                report["provenance_field_events"] += 1
            tournament_id = sample.get("tournament_id")
            season_id = season_metadata.get("season_id")
            if tournament_id not in (None, "") and season_id not in (None, ""):
                tournament_key = str(tournament_id)
                resolved_tournament_ids.add(tournament_key)
                season_metadata_by_tournament_id[tournament_key] = {
                    **season_metadata,
                    "event_id": event_id,
                    "retrieved_at_utc": final_attempt["retrieved_at_utc"],
                }
        else:
            failed_ids.add(event_id)
            report["failed_detail_responses"] += 1

    new_state = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "generated_at_utc": utc_now(),
        "sample_run_id": sample_run_id,
        "source_run_id": str(manifest.get("source_run_id", "")),
        "frame_sha256": str(manifest.get("frame_sha256", "")),
        "attempted_event_ids": sorted(set(attempted_ids)),
        "successful_event_ids": sorted(successful_ids),
        "failed_event_ids": sorted(failed_ids),
        "resolved_season_tournament_ids": sorted(resolved_tournament_ids),
        "season_metadata_by_tournament_id": season_metadata_by_tournament_id,
    }
    all_provenance_paths = sorted({
        item["path"]
        for result in report["results"]
        for item in result.get("provenance_key_paths", [])
    })
    all_event_level_provenance_paths = sorted({
        item["path"]
        for result in report["results"]
        for item in result.get("event_level_candidate_provenance_paths", [])
    })
    all_excluded_non_lineage_paths = sorted({
        item["path"]
        for result in report["results"]
        for item in result.get("excluded_non_lineage_provider_paths", [])
    })
    if endpoint_resolution_failed:
        decision = "MATCH_DETAIL_ENDPOINT_NOT_RESOLVED"
    elif report.get("stop_reason"):
        decision = "MATCH_DETAIL_PROBE_INTERRUPTED"
    elif report["successful_detail_responses"] == len(selected):
        decision = "MATCH_DETAIL_PROBE_COMPLETE"
    elif report["successful_detail_responses"] > 0:
        decision = "MATCH_DETAIL_PROBE_PARTIAL"
    else:
        decision = "MATCH_DETAIL_PROBE_NO_VALID_DETAILS"
    report.update({
        "decision": decision,
        "base_url_template": chosen_base,
        "attempted_event_count": len(set(attempted_ids) - already_attempted),
        "remaining_after_this_run": max(
            0, len(candidates) - len(set(attempted_ids) - already_attempted)
        ),
        "cumulative_attempted_event_count": len(new_state["attempted_event_ids"]),
        "cumulative_successful_event_count": len(new_state["successful_event_ids"]),
        "cumulative_failed_event_count": len(new_state["failed_event_ids"]),
        "provenance_key_paths_seen": all_provenance_paths,
        "event_level_candidate_provenance_paths_seen": all_event_level_provenance_paths,
        "excluded_non_lineage_provider_paths_seen": all_excluded_non_lineage_paths,
        "candidate_event_level_provenance_found": bool(all_event_level_provenance_paths),
        "explicit_upstream_provider_identified": False,
        "season_metadata_summary": {
            "selected_tournament_count": len(set(selected_tournament_ids)),
            "season_id_found_this_run": sum(
                1 for item in report["results"]
                if item.get("season_metadata", {}).get("season_id") not in (None, "")
            ),
            "season_name_found_this_run": sum(
                1 for item in report["results"]
                if item.get("season_metadata", {}).get("season_name") not in (None, "")
            ),
            "season_year_found_this_run": sum(
                1 for item in report["results"]
                if item.get("season_metadata", {}).get("season_year") not in (None, "")
            ),
            "cumulative_resolved_tournament_count": len(resolved_tournament_ids),
            "remaining_unique_tournament_count": len(
                sample_tournament_ids - resolved_tournament_ids
            ),
        },
    })
    if not all_event_level_provenance_paths:
        report["limitations"].append(
            "No event-level candidate source/provider/origin/feed/upstream/vendor/attribution key was found in the match object inspected in this run."
        )
    report["limitations"].append(
        "No upstream provider is identified automatically from candidate key names; a human must inspect the private raw response and provider documentation."
    )
    _write_json(root / "match_detail_probe_report.json", report)
    _write_json(root / "probe_state.json", new_state)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--records", required=True)
    parser.add_argument("--previous-state")
    parser.add_argument("--sample-run-id")
    parser.add_argument("--previous-probe-run-id")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--max-requests", type=int, default=MAX_DETAIL_REQUESTS)
    parser.add_argument("--source-control-path")
    args = parser.parse_args()
    try:
        report = run_probe(
            manifest_path=args.manifest,
            records_path=args.records,
            output_dir=args.output_dir,
            previous_state_path=args.previous_state,
            sample_run_id=args.sample_run_id,
            previous_probe_run_id=args.previous_probe_run_id,
            max_requests=args.max_requests,
            control_path=args.source_control_path,
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(json.dumps({
            "source_id": SOURCE_ID,
            "decision": "PROBE_FAILED",
            "error": str(error),
            "provider_requests_attempted": 0,
        }, indent=2))
        return 2
    print(json.dumps({
        "source_id": SOURCE_ID,
        "decision": report.get("decision"),
        "provider_requests_attempted": report.get("provider_requests_attempted", 0),
        "selected_event_count": report.get("selected_event_count", 0),
        "successful_detail_responses": report.get("successful_detail_responses", 0),
        "provenance_field_events": report.get("provenance_field_events", 0),
        "season_metadata_summary": report.get("season_metadata_summary", {}),
        "stop_reason": report.get("stop_reason"),
        "report": str(Path(args.output_dir) / "match_detail_probe_report.json"),
    }, indent=2))
    if report.get("decision") == "MATCH_DETAIL_ENDPOINT_NOT_RESOLVED" or report.get("stop_reason"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
