"""Bounded DataSportsAPI match-statistics snapshots from the latest qualified recent-results artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

from . import source_control
from .free_tier_provider_qualification import Client
from .observation_contract import normalize_status
from .provider_policy import provider_decision
from .provider_state import ProviderStateStore

API_ROOT = "https://api.datasportsapi.com/v2"
MAX_FIXTURES = 12
MAX_REQUESTS = 12
RATE_GAP_SECONDS = 6.1


def _parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(timezone.utc)


def _json_write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _scores(row: dict) -> tuple[object, object]:
    home = row.get("home_score", row.get("homeScore"))
    away = row.get("away_score", row.get("awayScore"))
    return home, away


def _missing_score(value: object) -> bool:
    return value is None or str(value).strip() == ""


def _competition(row: dict) -> str:
    return str(
        row.get("target_competition")
        or row.get("target_competition_name")
        or row.get("competition_name")
        or row.get("target_competition_id")
        or ""
    ).strip()


def select_recent_target_fixtures(report: dict, *, max_fixtures: int = MAX_FIXTURES) -> list[dict]:
    """Select the latest finished, scored fixture per target competition within the report's seven-day window."""
    generated = _parse_utc(report["generated_at_utc"])
    cutoff = generated - timedelta(days=7)
    provider = report.get("providers", {}).get("datasportsapi", {})
    by_competition: dict[str, dict] = {}
    for row in provider.get("records", []):
        if not isinstance(row, dict):
            continue
        if normalize_status(row.get("lifecycle_raw")) != "completed":
            continue
        home_score, away_score = _scores(row)
        if _missing_score(home_score) or _missing_score(away_score):
            continue
        competition = _competition(row)
        event_id = str(row.get("provider_event_id") or "").strip()
        kickoff_raw = row.get("kickoff_utc")
        if not competition or not event_id or not kickoff_raw:
            continue
        try:
            kickoff = _parse_utc(str(kickoff_raw))
        except (TypeError, ValueError):
            continue
        if not cutoff <= kickoff <= generated:
            continue
        candidate = {
            "competition": competition,
            "provider_event_id": event_id,
            "provider_competition_id": row.get("provider_competition_id"),
            "provider_season_id": row.get("provider_season_id"),
            "home_team_id": row.get("home_team_id"),
            "home_team": row.get("home_team"),
            "away_team_id": row.get("away_team_id"),
            "away_team": row.get("away_team"),
            "kickoff_utc": str(kickoff_raw),
            "lifecycle_raw": row.get("lifecycle_raw"),
            "home_score": home_score,
            "away_score": away_score,
        }
        previous = by_competition.get(competition)
        if previous is None or _parse_utc(candidate["kickoff_utc"]) > _parse_utc(previous["kickoff_utc"]):
            by_competition[competition] = candidate
    selected = sorted(by_competition.values(), key=lambda row: (row["competition"], row["provider_event_id"]))
    if len(selected) > max_fixtures:
        selected = sorted(selected, key=lambda row: row["kickoff_utc"], reverse=True)[:max_fixtures]
        selected.sort(key=lambda row: row["competition"])
    return selected


def explain_target_selection(report: dict, *, max_fixtures: int = MAX_FIXTURES) -> dict:
    """Explain why records were or were not eligible, instead of reporting a silent zero."""
    generated = _parse_utc(report["generated_at_utc"])
    cutoff = generated - timedelta(days=7)
    provider = report.get("providers", {}).get("datasportsapi", {})
    records = provider.get("records", []) if isinstance(provider, dict) else []
    counts = {
        "provider_records": len(records) if isinstance(records, list) else 0,
        "missing_competition_or_event": 0,
        "lifecycle_not_finished": 0,
        "missing_scores": 0,
        "missing_kickoff": 0,
        "invalid_kickoff": 0,
        "outside_seven_day_window": 0,
        "eligible": 0,
        "selected": 0,
        "eligible_by_competition": {},
    }
    for row in records if isinstance(records, list) else []:
        if not isinstance(row, dict):
            continue
        if normalize_status(row.get("lifecycle_raw")) != "completed":
            counts["lifecycle_not_finished"] += 1
            continue
        home_score, away_score = _scores(row)
        if _missing_score(home_score) or _missing_score(away_score):
            counts["missing_scores"] += 1
            continue
        competition = _competition(row)
        event_id = str(row.get("provider_event_id") or "").strip()
        if not competition or not event_id:
            counts["missing_competition_or_event"] += 1
            continue
        kickoff_raw = row.get("kickoff_utc")
        if not kickoff_raw:
            counts["missing_kickoff"] += 1
            continue
        try:
            kickoff = _parse_utc(str(kickoff_raw))
        except (TypeError, ValueError):
            counts["invalid_kickoff"] += 1
            continue
        if not cutoff <= kickoff <= generated:
            counts["outside_seven_day_window"] += 1
            continue
        counts["eligible"] += 1
        counts["eligible_by_competition"][competition] = (
            counts["eligible_by_competition"].get(competition, 0) + 1
        )
    counts["selected"] = len(select_recent_target_fixtures(report, max_fixtures=max_fixtures))
    return counts


def load_recent_target_fixtures(report_path: str | Path, *, max_fixtures: int = MAX_FIXTURES) -> tuple[dict, list[dict]]:
    """Load a qualification report and select eligible recent fixtures."""
    path = Path(report_path)
    report = json.loads(path.read_text(encoding="utf-8"))
    return report, select_recent_target_fixtures(report, max_fixtures=max_fixtures)


def _discover_recent_target_fixtures(
    raw_dir: Path,
    *,
    max_requests: int,
    opener,
) -> tuple[dict, list[dict]]:
    """Fallback discovery when the qualification artifact has no usable records."""
    from .free_tier_provider_qualification import load_target_definitions, qualify_datasportsapi

    today = datetime.now(timezone.utc).date()
    recent_days = [today - timedelta(days=offset) for offset in range(1, 8)]
    discovery = qualify_datasportsapi(
        raw_dir,
        load_target_definitions(),
        opener=opener or urlopen,
        request_cap=max_requests,
        windows=[("recent", recent_days)],
    )
    discovery["generated_at_utc"] = datetime.now(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )
    return discovery, select_recent_target_fixtures(discovery)


def _walk_stat_entries(value: object, fields: Counter, team_ids: set[str]) -> int:
    """Count source-native statistics in both legacy lists and nested periods/groups/items."""
    count = 0
    if isinstance(value, list):
        for item in value:
            count += _walk_stat_entries(item, fields, team_ids)
    elif isinstance(value, dict):
        team_id = value.get("team_id", value.get("teamId"))
        if team_id is not None:
            team_ids.add(str(team_id))
        team = value.get("team")
        if isinstance(team, dict) and team.get("id") is not None:
            team_ids.add(str(team["id"]))

        # DataSportsAPI's current response shape stores each metric on an item
        # with provider-native key/name/kind and home/away value objects.
        is_side_metric = (
            ("home" in value or "away" in value)
            and (value.get("key") is not None or value.get("name") is not None)
        )
        if is_side_metric:
            metric_key = value.get("key") or value.get("name")
            fields[str(metric_key)] += 1
            count += 1
        elif "value" in value and ("type" in value or "name" in value):
            kind = value.get("type", value.get("name"))
            if isinstance(kind, dict):
                kind = kind.get("name", kind.get("id"))
            if kind is not None:
                fields[str(kind)] += 1
                count += 1

        for key in (
            "data", "statistics", "stats", "periods", "groups",
            "items", "home", "away",
        ):
            if key in value:
                count += _walk_stat_entries(value[key], fields, team_ids)
    return count


def _extract_stat_observations(data: object) -> list[dict]:
    """Preserve DataSportsAPI's native period/group/metric and home/away value structure."""
    if not isinstance(data, dict):
        return []
    observations = []
    periods = data.get("periods")
    if not isinstance(periods, list):
        return observations
    for period in periods:
        if not isinstance(period, dict):
            continue
        period_name = period.get("period")
        groups = period.get("groups")
        if not isinstance(groups, list):
            continue
        for group in groups:
            if not isinstance(group, dict):
                continue
            items = group.get("items")
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                if "home" not in item and "away" not in item:
                    continue
                observations.append({
                    "period": period_name,
                    "group_key": group.get("key"),
                    "group_name": group.get("name"),
                    "metric_key": item.get("key"),
                    "metric_name": item.get("name"),
                    "kind": item.get("kind"),
                    "higher_is": item.get("higherIs"),
                    "home": item.get("home"),
                    "away": item.get("away"),
                })
    return observations


def collect_fixture_statistics(
    qualification_report: str | Path,
    output_dir: str | Path,
    api_key: str | None = None,
    *,
    opener=None,
    max_requests: int = MAX_REQUESTS,
    gap_seconds: float = RATE_GAP_SECONDS,
    state_path: str | Path | None = None,
) -> dict:
    output = Path(output_dir)
    raw_dir = output / "raw"
    api_key = (api_key if api_key is not None else os.environ.get("DATASPORTSAPI_API_KEY", "")).strip()
    raw_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "provider": "datasportsapi",
        "status": "NOT_STARTED",
        "request_budget": {
            "max_requests": max_requests,
            "rate_gap_seconds": gap_seconds,
            "rate_limit_policy": "10 requests/minute maximum; 6.1-second spacing; no retries",
            "fixture_qualification_local_cap": 45,
            "standings_and_squad_snapshot_local_cap": 40,
            "fixture_statistics_local_cap": max_requests,
            "combined_conservative_daily_budget": 45 + 40 + max_requests,
            "conservative_prior_daily_quota_reference": 100,
            "current_documented_free_daily_quota": 1000,
        },
        "source_permission": {},
        "qualification_provenance": {},
        "requests_attempted": 0,
        "stop_reason": None,
        "selected_fixtures": [],
        "fixture_statistics": [],
        "raw_response_manifest": [],
        "limitations": [
            "One latest finished fixture per competition is sampled from the qualification report's recent seven-day window.",
            "Provider statistics are not official validation; field definitions and source provenance remain separate.",
            "Provider-native metric names, kinds, periods, home/away values and display strings are preserved; no official metric-definition validation is implied.",
            "No canonical ingestion, feature scoring, model activation, training or prediction is performed.",
        ],
    }
    path = Path(qualification_report)
    if not path.is_file():
        report["status"] = "SKIPPED_NO_QUALIFICATION_ARTIFACT"
        report["stop_reason"] = "QUALIFICATION_REPORT_NOT_FOUND"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text("# DataSportsAPI fixture statistics\n\nSkipped: recent qualification artifact unavailable; no provider calls sent.\n", encoding="utf-8")
        return report

    raw_report_bytes = path.read_bytes()
    report["qualification_provenance"] = {
        "run_id": os.environ.get("QUALIFICATION_RUN_ID"),
        "artifact_id": os.environ.get("QUALIFICATION_ARTIFACT_ID"),
        "report_sha256": hashlib.sha256(raw_report_bytes).hexdigest(),
    }
    try:
        qualification, fixtures = load_recent_target_fixtures(path)
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        report["status"] = "SKIPPED_INVALID_QUALIFICATION_ARTIFACT"
        report["stop_reason"] = type(exc).__name__
        _json_write(output / "report.json", report)
        return report
    report["qualification_provenance"]["generated_at_utc"] = qualification.get("generated_at_utc")
    report["selected_fixtures"] = fixtures
    report["target_selection"] = explain_target_selection(qualification)
    decision = provider_decision("datasportsapi")
    if not decision["quarantine_allowed"]:
        report["provider_policy"] = decision
        report["status"] = "SKIPPED_PROVIDER_POLICY_BLOCKED"
        report["stop_reason"] = f"{decision['state']}: {decision['reason']}"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text(
            "# DataSportsAPI fixture statistics\n\n"
            f"Skipped by provider policy: `{report['stop_reason']}`. "
            "No provider request was sent; historical data remains retained.\n",
            encoding="utf-8",
        )
        return report
    if not api_key:
        report["status"] = "SKIPPED_SECRET_MISSING"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text("# DataSportsAPI fixture statistics\n\nSkipped: API secret missing; no provider calls sent.\n", encoding="utf-8")
        return report
    try:
        source_control.require_source_operation("datasportsapi", "quarantine_collection")
        report["source_permission"] = source_control.source_permission_snapshot("datasportsapi")
    except source_control.SourceControlError as exc:
        report["status"] = "SKIPPED_SOURCE_SWITCH_OFF"
        report["stop_reason"] = str(exc)
        _json_write(output / "report.json", report)
        return report
    state_store = ProviderStateStore(state_path) if state_path else None
    if state_store is not None:
        available, state_record = state_store.is_available("datasportsapi")
        if not available:
            report["provider_state"] = state_record
            report["status"] = "SKIPPED_PROVIDER_STATE_BLOCKED"
            report["stop_reason"] = str((state_record or {}).get("reason") or "PROVIDER_STATE_BLOCKED")
            _json_write(output / "report.json", report)
            (output / "report.md").write_text(
                "# DataSportsAPI fixture statistics\n\n"
                f"Skipped by durable provider state: `{report['stop_reason']}`. "
                "No statistics request was sent.\n",
                encoding="utf-8",
            )
            return report
    if not fixtures:
        discovery_dir = raw_dir / "discovery"
        discovery_dir.mkdir(parents=True, exist_ok=True)
        try:
            discovery, fixtures = _discover_recent_target_fixtures(
                discovery_dir,
                max_requests=min(12, max_requests),
                opener=opener,
            )
        except Exception as exc:  # noqa: BLE001 - report the provider failure explicitly
            report["discovery_fallback"] = {
                "status": "FAILED",
                "error": type(exc).__name__,
                "requests_attempted": 0,
                "selected_fixtures": 0,
            }
            report["status"] = "PROVIDER_DISCOVERY_FAILED"
            report["stop_reason"] = type(exc).__name__
            _json_write(output / "report.json", report)
            (output / "report.md").write_text(
                "# DataSportsAPI fixture statistics\n\n"
                "The qualification artifact had no eligible fixtures and fallback "
                "provider discovery failed. No statistics requests were sent.\n",
                encoding="utf-8",
            )
            return report
        _json_write(discovery_dir / "discovery_report.json", discovery)
        qualification = discovery
        report["discovery_fallback"] = {
            "status": discovery.get("status"),
            "stop_reason": discovery.get("stop_reason"),
            "requests_attempted": discovery.get("requests_attempted", 0),
            "record_count": discovery.get("record_count", 0),
            "selected_fixtures": len(fixtures),
        }
        report["selected_fixtures"] = fixtures
        if not fixtures:
            stop_reason = str(discovery.get("stop_reason") or "")
            if "402" in stop_reason:
                report["status"] = "PROVIDER_ACCESS_BLOCKED"
                report["stop_reason"] = "HTTP_402_PAYMENT_REQUIRED"
                if state_store is not None:
                    state_store.set_state(
                        "datasportsapi", "ENTITLEMENT_BLOCKED",
                        reason="payment_required",
                    )
            elif discovery.get("status") == "FAILED":
                report["status"] = "PROVIDER_ACCESS_FAILED"
                report["stop_reason"] = stop_reason or "DISCOVERY_FAILED"
            else:
                # Zero eligible fixtures is not a successful collection: keep
                # the outcome explicit so operators do not read it as coverage.
                report["status"] = "BLOCKED_NO_ELIGIBLE_TARGETS"
                report["stop_reason"] = "QUALIFICATION_HAS_NO_ELIGIBLE_FIXTURES"
            _json_write(output / "report.json", report)
            (output / "report.md").write_text(
                "# DataSportsAPI fixture statistics\n\n"
                f"Fallback discovery status: `{report['status']}`. "
                f"Requests attempted: {report['discovery_fallback']['requests_attempted']}. "
                "No statistics requests were sent. "
                "Zero eligible fixtures is a blocked outcome, not completed coverage.\n",
                encoding="utf-8",
            )
            return report

    remaining_requests = max_requests - int(
        report.get("discovery_fallback", {}).get("requests_attempted", 0) or 0
    )
    if remaining_requests <= 0:
        report["status"] = "REQUEST_BUDGET_EXHAUSTED"
        report["stop_reason"] = "DISCOVERY_CONSUMED_THE_STATISTICS_BUDGET"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text(
            "# DataSportsAPI fixture statistics\n\n"
            "Fallback discovery consumed the configured request budget, so no "
            "statistics requests were sent.\n",
            encoding="utf-8",
        )
        return report

    client_kwargs = {"gap": gap_seconds, "source_id": "datasportsapi", "state_store": state_store}
    if opener is not None:
        client_kwargs["opener"] = opener
    client = Client("datasportsapi", raw_dir, remaining_requests, **client_kwargs)
    for fixture in fixtures[:remaining_requests]:
        if client.stop_reason:
            break
        event_id = str(fixture["provider_event_id"])
        payload = client.get(
            f"fixture_statistics_{event_id}",
            f"{API_ROOT}/fixtures/{event_id}/statistics",
            {"Authorization": f"Bearer {api_key}"},
        )
        if payload is None:
            break
        data = payload.get("data") if isinstance(payload, dict) else None
        meta = payload.get("meta") if isinstance(payload, dict) else {}
        fields, team_ids = Counter(), set()
        stat_rows = _walk_stat_entries(data, fields, team_ids)
        statistic_observations = _extract_stat_observations(data)
        period_count = len(data.get("periods", [])) if isinstance(data, dict) and isinstance(data.get("periods"), list) else 0
        group_count = sum(
            len(period.get("groups", []))
            for period in data.get("periods", [])
            if isinstance(period, dict) and isinstance(period.get("groups"), list)
        ) if isinstance(data, dict) and isinstance(data.get("periods"), list) else 0
        report["fixture_statistics"].append({
            **fixture,
            "status": "OBSERVED" if stat_rows else "NO_STATISTIC_ENTRIES",
            "data_items": len(data) if isinstance(data, list) else (1 if data is not None else 0),
            "periods_observed": period_count,
            "statistic_groups_observed": group_count,
            "statistic_entries": stat_rows,
            "unique_statistic_fields": len(fields),
            "statistic_field_counts": dict(sorted(fields.items())),
            "statistic_observations": statistic_observations,
            "team_ids_in_statistics": sorted(team_ids),
            "source": (meta or {}).get("source"),
        })

    report["requests_attempted"] = client.calls
    report["stop_reason"] = client.stop_reason
    report["provider_error"] = client.last_error
    if state_store is not None:
        report["provider_state"] = state_store.summary()
    report["raw_response_manifest"] = [
        {**row, "raw_file": f"raw/{row['raw_file']}" if row.get("raw_file") else None}
        for row in client.responses
    ]
    report["summary"] = {
        "recent_target_competitions_available": len({row["competition"] for row in fixtures}),
        "fixtures_selected": len(fixtures),
        "statistics_responses_observed": len(report["fixture_statistics"]),
        "fixtures_with_statistic_entries": sum(row["status"] == "OBSERVED" for row in report["fixture_statistics"]),
        "statistic_entries": sum(row["statistic_entries"] for row in report["fixture_statistics"]),
        "unique_statistic_fields": sorted({field for row in report["fixture_statistics"] for field in row["statistic_field_counts"]}),
    }
    if client.stop_reason:
        report["status"] = (
            "PROVIDER_ACCESS_BLOCKED"
            if "402" in str(client.stop_reason)
            else "PARTIAL_STOPPED"
        )
    elif report["summary"]["fixtures_with_statistic_entries"] < len(fixtures):
        report["status"] = "COMPLETED_WITH_GAPS"
    else:
        report["status"] = "COMPLETED"

    _json_write(output / "snapshots.json", {
        "generated_at_utc": report["generated_at_utc"],
        "qualification_provenance": report["qualification_provenance"],
        "fixture_statistics": report["fixture_statistics"],
    })
    _json_write(output / "report.json", report)
    lines = [
        "# DataSportsAPI fixture statistics snapshots", "",
        f"- Status: {report['status']}",
        f"- Requests: {report['requests_attempted']}/{max_requests}",
        f"- Fixtures selected: {report['summary']['fixtures_selected']}",
        f"- Statistics responses observed: {report['summary']['statistics_responses_observed']}",
        f"- Fixtures with statistic entries: {report['summary']['fixtures_with_statistic_entries']}",
        f"- Statistic entries: {report['summary']['statistic_entries']}",
        f"- Unique source statistic fields: {len(report['summary']['unique_statistic_fields'])}",
        f"- Stop reason: {report['stop_reason'] or 'none'}",
        f"- Target selection: {json.dumps(report.get('target_selection', {}), sort_keys=True)}", "",
        "These are provider observations only. No official validation, canonical ingestion or model use is implied.",
    ]
    for row in report["fixture_statistics"]:
        lines.append(
            f"- {row['competition']}: {row['home_team']} {row['home_score']}–{row['away_score']} {row['away_team']} "
            f"(fixture {row['provider_event_id']}): {row['status']}; "
            f"entries={row['statistic_entries']}; fields={row['unique_statistic_fields']}"
        )
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualification-report", default="provider-artifact/qualification_report.json")
    parser.add_argument("--output-dir", default="data/feature_snapshots/datasportsapi_statistics")
    parser.add_argument("--state-path")
    args = parser.parse_args(argv)
    report = collect_fixture_statistics(
        args.qualification_report, args.output_dir, state_path=args.state_path,
    )
    print(json.dumps({key: report.get(key) for key in ("status", "requests_attempted", "stop_reason", "summary")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
