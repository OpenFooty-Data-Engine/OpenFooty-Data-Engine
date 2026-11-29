"""Collect a rotating current-season Football Charts results snapshot.

This is a separate raw-evidence collection. It does not write canonical records,
model features, predictions, or use provider model probabilities.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from openfooty.football_charts_fixture_probe import DOMESTIC_LEAGUES, _response_meta
from openfooty.source_control import SourceControlError, require_source_operation, source_status

SOURCE_ID = "football-charts-free-api"
BASE_URL = "https://api.football-charts.com/api/v1"
USER_AGENT = "OpenFooty-Data-Engine-private-research/1.0"
SEASON = "2026-2027"
DAILY_NO_KEY_BUDGET = 25
FIXTURE_REQUEST_BUDGET = 15
RESULTS_REQUEST_BUDGET = DAILY_NO_KEY_BUDGET - FIXTURE_REQUEST_BUDGET
ROTATION_GROUPS = 3


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def select_results_leagues(
    retrieval_date: date,
    leagues: tuple[dict[str, str], ...] = DOMESTIC_LEAGUES,
) -> tuple[dict[str, str], ...]:
    """Select ten of fifteen leagues; each five-league group is skipped once per 3 days."""
    if len(leagues) != 15:
        raise ValueError("The no-key rotation expects exactly 15 catalogue-verified leagues.")
    omitted_group = retrieval_date.toordinal() % ROTATION_GROUPS
    selected = tuple(
        league for index, league in enumerate(leagues)
        if index // 5 != omitted_group
    )
    if len(selected) != RESULTS_REQUEST_BUDGET:
        raise AssertionError("Results rotation must stay within the ten-request daily budget.")
    return selected


def _score(value: Any) -> tuple[int, int] | None:
    if not isinstance(value, str):
        return None
    parts = value.strip().split(":")
    if len(parts) != 2:
        return None
    try:
        home, away = (int(part.strip()) for part in parts)
    except ValueError:
        return None
    if home < 0 or away < 0:
        return None
    return home, away


def _result_summary(row: dict[str, Any], league: dict[str, str]) -> dict[str, Any]:
    source_date = row.get("date")
    source_time = row.get("time")
    kickoff_utc = None
    if isinstance(source_date, str) and isinstance(source_time, str):
        try:
            parsed_date = date.fromisoformat(source_date)
            parsed_time = datetime.strptime(source_time, "%H:%M:%S").time() if len(source_time) == 8 else datetime.strptime(source_time, "%H:%M").time()
            kickoff_utc = datetime.combine(parsed_date, parsed_time, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
        except ValueError:
            pass
    home = row.get("homeTeam")
    away = row.get("awayTeam")
    score = _score(row.get("score"))
    identity = {
        "league_code": league["code"],
        "season": SEASON,
        "date": source_date if isinstance(source_date, str) else None,
        "time": source_time if isinstance(source_time, str) else None,
        "home_team": home.strip() if isinstance(home, str) else None,
        "away_team": away.strip() if isinstance(away, str) else None,
    }
    identity_bytes = json.dumps(identity, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "identity_candidate": identity,
        "identity_candidate_sha256": hashlib.sha256(identity_bytes).hexdigest(),
        "kickoff_utc_derived_from_documented_api_contract": kickoff_utc,
        "score": row.get("score"),
        "score_parsed": {"home": score[0], "away": score[1]} if score else None,
        "half_time_score": row.get("ht_result"),
        "first_goal_time": row.get("first_goal_time"),
        "first_goal_time_extra": row.get("first_goal_time_extra"),
        "goalless": row.get("goalless"),
        "valid_minimum_identity": all(identity[key] for key in ("date", "time", "home_team", "away_team")),
        "valid_final_score": score is not None,
    }


def probe_results(
    output_dir: str | Path,
    *,
    run_id: str | None = None,
    now: datetime | None = None,
    opener: Any | None = None,
    sleep_fn: Any = time.sleep,
    delay_seconds: int = 4,
    fixture_report_path: str | Path | None = None,
    source_controls_path: str | Path | None = None,
) -> dict[str, Any]:
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    retrieved = now or datetime.now(timezone.utc)
    if retrieved.tzinfo is None:
        retrieved = retrieved.replace(tzinfo=timezone.utc)
    retrieved = retrieved.astimezone(timezone.utc)
    retrieval_date = retrieved.date()
    selected = select_results_leagues(retrieval_date)
    skip_reason = None
    if fixture_report_path and Path(fixture_report_path).exists():
        fixture_report = json.loads(Path(fixture_report_path).read_text(encoding="utf-8"))
        stop_reason = fixture_report.get("source", {}).get("stop_reason")
        if stop_reason in {"RATE_LIMITED", "ACCESS_RESTRICTED", "UPSTREAM_ERROR", "NETWORK_ERROR", "REDIRECT_NOT_FOLLOWED"}:
            skip_reason = f"Fixture probe stopped on {stop_reason}; results calls skipped to avoid exceeding/evading the shared-IP limit or access restriction."

    try:
        switch_state = source_status(SOURCE_ID, path=source_controls_path)
        require_source_operation(SOURCE_ID, "quarantine_collection", path=source_controls_path)
    except SourceControlError as error:
        switch_state = {"enabled": False, "global_enabled": False, "status": error.status}
        skip_reason = str(error)

    if opener is None:
        opener = build_opener(_NoRedirectHandler())

    results: dict[str, Any] = {}
    raw_responses: dict[str, Any] = {}
    requests_attempted = 0
    requests_succeeded = 0
    stopped_reason = None
    total_rows = 0
    valid_score_rows = 0
    valid_identity_rows = 0
    derived_utc_rows = 0
    if skip_reason is None:
        for index, league in enumerate(selected):
            code = league["code"]
            url = f"{BASE_URL}/leagues/{code}/results/?{urlencode({'season': SEASON})}"
            request_time = datetime.now(timezone.utc).isoformat()
            request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            requests_attempted += 1
            status = None
            headers: dict[str, str] = {}
            body = b""
            network_error = None
            try:
                with opener.open(request, timeout=30) as response:
                    status = getattr(response, "status", response.getcode())
                    headers = dict(response.headers.items())
                    body = response.read()
            except HTTPError as error:
                status = error.code
                headers = dict(error.headers.items()) if error.headers else {}
                body = error.read()
            except (URLError, TimeoutError, OSError) as error:
                network_error = str(error)

            raw_path = raw_dir / f"{code}.json"
            headers_path = raw_dir / f"{code}.headers.json"
            meta = _response_meta(
                league_code=code, url=url, status=status, headers=headers, body=body,
                retrieved_at=request_time, raw_path=raw_path, headers_path=headers_path,
            )
            raw_responses[code] = meta
            if network_error:
                results[code] = {"target": league["target"], "request_status": "NETWORK_ERROR", "message": network_error, "response": meta}
                stopped_reason = "NETWORK_ERROR"
                break
            if status != 200:
                error_type = (
                    "RATE_LIMITED" if status == 429 else
                    "ACCESS_RESTRICTED" if status in (401, 403) else
                    "REDIRECT_NOT_FOLLOWED" if status is not None and 300 <= status < 400 else
                    "UPSTREAM_ERROR" if status is not None and status >= 500 else "HTTP_ERROR"
                )
                results[code] = {"target": league["target"], "request_status": error_type, "response": meta}
                if error_type in {"RATE_LIMITED", "ACCESS_RESTRICTED", "REDIRECT_NOT_FOLLOWED", "UPSTREAM_ERROR"}:
                    stopped_reason = error_type
                    break
                if index < len(selected) - 1:
                    sleep_fn(delay_seconds)
                continue
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                results[code] = {"target": league["target"], "request_status": "INVALID_JSON", "message": str(error), "response": meta}
                stopped_reason = "INVALID_JSON"
                break
            rows = payload.get("matches") if isinstance(payload, dict) else None
            if not isinstance(rows, list):
                results[code] = {"target": league["target"], "request_status": "INVALID_RESPONSE_SCHEMA", "response": meta}
                stopped_reason = "INVALID_RESPONSE_SCHEMA"
                break
            requests_succeeded += 1
            summaries = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                summary = _result_summary(row, league)
                summaries.append(summary)
                total_rows += 1
                valid_score_rows += int(summary["valid_final_score"])
                valid_identity_rows += int(summary["valid_minimum_identity"])
                derived_utc_rows += int(summary["kickoff_utc_derived_from_documented_api_contract"] is not None)
            results[code] = {
                "target": league["target"],
                "request_status": "OK",
                "reported_count": payload.get("count"),
                "matches_received": len(rows),
                "valid_identity_rows": sum(item["valid_minimum_identity"] for item in summaries),
                "valid_final_score_rows": sum(item["valid_final_score"] for item in summaries),
                "kickoff_utc_derived_rows": sum(item["kickoff_utc_derived_from_documented_api_contract"] is not None for item in summaries),
                "results": summaries,
                "source_url": payload.get("source_url"),
                "attribution": payload.get("attribution"),
                "response": meta,
            }
            if index < len(selected) - 1:
                sleep_fn(delay_seconds)

    report = {
        "schema_version": 1,
        "report_type": "football_charts_results_quarantine_probe",
        "retrieved_at_utc": retrieved.isoformat(),
        "run_id": run_id,
        "source_switch": switch_state,
        "source": {
            "source_id": SOURCE_ID,
            "publisher": "Football Charts / Damir Devetak",
            "endpoint": f"{BASE_URL}/leagues/{{league}}/results/?season={SEASON}",
            "season": SEASON,
            "api_key_used": False,
            "daily_no_key_budget": DAILY_NO_KEY_BUDGET,
            "fixture_probe_budget": FIXTURE_REQUEST_BUDGET,
            "results_probe_budget": RESULTS_REQUEST_BUDGET,
            "planned_requests_per_run": len(selected),
            "requests_attempted": requests_attempted,
            "requests_succeeded": requests_succeeded,
            "delay_between_requests_seconds": delay_seconds,
            "retry_count": 0,
            "stop_reason": stopped_reason,
            "selection_rotation": {
                "group_count": ROTATION_GROUPS,
                "group_size": 5,
                "omitted_group": retrieval_date.toordinal() % ROTATION_GROUPS,
                "selected_leagues": [league["code"] for league in selected],
            },
            "attribution": "Data by football-charts.com",
        },
        "summary": {
            "leagues_requested": len(selected),
            "leagues_successful": requests_succeeded,
            "leagues_not_attempted": len(selected) - requests_attempted,
            "total_result_rows": total_rows,
            "rows_with_valid_identity": valid_identity_rows,
            "rows_with_valid_final_score": valid_score_rows,
            "rows_with_kickoff_utc_derived": derived_utc_rows,
        },
        "raw_responses": raw_responses,
        "league_results": results,
        "qualification": {
            "status": "SKIPPED_AFTER_FIXTURE_STOP" if skip_reason else ("RATE_LIMITED" if stopped_reason == "RATE_LIMITED" else ("PARTIAL" if stopped_reason else ("CANDIDATE_ONLY" if requests_succeeded else "NO_DATA"))),
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "provider_model_predictions_used": False,
            "reason": skip_reason or "Rotating results snapshot is retained as raw evidence only; exact fixture identity joins, score adjudication, freshness and result completeness remain to be qualified.",
        },
        "known_limits": [
            "The combined daily collector budget is 15 fixture requests plus 10 results requests = 25 no-key REST calls per IP.",
            "The 10 results calls rotate across three groups of five leagues; each competition is queried on two of every three days.",
            "The source's API-wide contract documents date/time as UTC; raw date/time are preserved and normalized kickoff UTC is separately recorded.",
            "Free results responses provide scores and first-goal timing, not per-match advanced statistics.",
            "The source's public model probabilities are not used as features or labels.",
            "No retries or access-control bypass; stop on rate limits, authentication denial, redirects or upstream failures.",
        ],
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--fixture-report")
    parser.add_argument("--run-id")
    parser.add_argument("--source-controls")
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    report = probe_results(
        output, run_id=args.run_id, fixture_report_path=args.fixture_report,
        source_controls_path=args.source_controls,
    )
    (output / "probe_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "probe_report.md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({"status": report["qualification"]["status"], "requests_attempted": report["source"]["requests_attempted"], "result_rows": report["summary"]["total_result_rows"]}))
    return 0


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Football Charts current-season results quarantine probe",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Status: **{report['qualification']['status']}**",
        f"- Requests: {report['source']['requests_attempted']}/{report['source']['planned_requests_per_run']}",
        f"- Result rows: {report['summary']['total_result_rows']}",
        f"- Valid identity rows: {report['summary']['rows_with_valid_identity']}",
        f"- Valid final scores: {report['summary']['rows_with_valid_final_score']}",
        f"- Kickoff UTC derived under the documented API contract: {report['summary']['rows_with_kickoff_utc_derived']}",
        "",
        "## Per-competition results",
        "",
        "| Competition | Status | Rows | Valid scores | UTC-derived |",
        "|---|---|---:|---:|---:|",
    ]
    for code, result in report["league_results"].items():
        lines.append(
            f"| {result['target']} ({code}) | {result['request_status']} | "
            f"{result.get('matches_received', 0)} | {result.get('valid_final_score_rows', 0)} | "
            f"{result.get('kickoff_utc_derived_rows', 0)} |"
        )
    lines.extend(["", "Raw payloads and headers are retained unchanged with SHA-256 hashes.", "", "Attribution: Data by football-charts.com.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
