"""Bounded daily DataSportsAPI standings and squad/availability snapshots."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import source_control
from .free_tier_provider_qualification import DATASPORTS_COMPETITION_IDS

API_ROOT = "https://api.datasportsapi.com/v2"
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
MAX_REQUESTS = 40
RATE_GAP_SECONDS = 6.1
TIMEOUT_SECONDS = 25
RATE_HEADERS = ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset",
                "Retry-After", "Date", "Content-Type")


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value).casefold()).strip("-") or "item"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _json_write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_team_targets(path: str | Path | None = None, *, teams_per_competition: int = 1) -> list[dict[str, str]]:
    """Select a deterministic sample from the evidence-only 2026/27 alias register."""
    root = Path(__file__).resolve().parents[2]
    register_path = Path(path) if path else root / "data" / "identity" / "team_aliases_2026-27.json"
    register = json.loads(register_path.read_text(encoding="utf-8"))
    by_competition: dict[str, dict[str, dict[str, str]]] = {}
    for row in register.get("aliases", []):
        if row.get("provider") != "datasportsapi":
            continue
        team_id = str(row.get("provider_team_id") or "").strip()
        competition = str(row.get("competition") or "").strip()
        if not team_id or not competition:
            continue
        by_competition.setdefault(competition, {}).setdefault(team_id, {
            "competition": competition,
            "provider_team_id": team_id,
            "provider_name": str(row.get("provider_name") or ""),
            "canonical_display_name": str(row.get("canonical_display_name") or ""),
            "event_id": str(row.get("event_id") or ""),
            "kickoff_utc": str(row.get("kickoff_utc") or ""),
            "evidence_audit": str(row.get("evidence_audit") or ""),
        })
    selected = []
    for competition in sorted(by_competition):
        rows = sorted(by_competition[competition].values(),
                      key=lambda row: (row["kickoff_utc"], row["canonical_display_name"].casefold(),
                                       row["provider_team_id"]))
        selected.extend(rows[:teams_per_competition])
    return selected


def _count_standing_rows(value: object) -> int:
    if isinstance(value, list):
        return sum(_count_standing_rows(item) for item in value)
    if isinstance(value, dict):
        if "position" in value and "team" in value:
            return 1
        return sum(_count_standing_rows(item) for item in value.values())
    return 0


def _headers_subset(headers: object) -> dict[str, str]:
    result = {}
    for name in RATE_HEADERS:
        try:
            value = headers.get(name)
        except AttributeError:
            value = None
        if value is not None:
            result[name.lower()] = str(value)
    return result


def collect_feature_snapshots(
    output_dir: str | Path,
    api_key: str | None = None,
    *,
    league_ids: dict[str, str] | None = None,
    team_targets: list[dict[str, str]] | None = None,
    opener=urlopen,
    sleep_fn=time.sleep,
    now_fn=_utc_now,
    max_requests: int = MAX_REQUESTS,
    gap_seconds: float = RATE_GAP_SECONDS,
) -> dict:
    """Collect current standings and sampled squads without retries or canonical ingestion."""
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    api_key = (api_key if api_key is not None else os.environ.get("DATASPORTSAPI_API_KEY", "")).strip()
    league_ids = dict(league_ids or DATASPORTS_COMPETITION_IDS)
    team_targets = list(team_targets if team_targets is not None else load_team_targets())
    report = {
        "schema_version": 1,
        "generated_at_utc": now_fn().isoformat().replace("+00:00", "Z"),
        "provider": "datasportsapi",
        "target_season": "2026/2027",
        "status": "NOT_STARTED",
        "request_budget": {
            "max_requests": max_requests,
            "rate_gap_seconds": gap_seconds,
            "rate_limit_policy": "10 requests/minute maximum; 6.1-second spacing; no retries",
            "existing_fixture_qualification_local_cap": 45,
            "feature_snapshot_local_cap": max_requests,
            "combined_conservative_daily_budget": 45 + max_requests,
            "conservative_prior_daily_quota_reference": 100,
            "current_documented_free_daily_quota": 1000,
        },
        "source_permission": {},
        "requests_attempted": 0,
        "requests_by_endpoint": {"seasons": 0, "standings": 0, "squad": 0},
        "stop_reason": None,
        "season_results": [],
        "standings_snapshots": [],
        "squad_snapshots": [],
        "raw_response_manifest": [],
        "limitations": [
            "The squad sample is one team per competition from the 2026/27 evidence-only alias register; it is not complete team coverage.",
            "A null injury field means no injury is listed by this source; it is not proof that a player is fit.",
            "An empty suspension list is not proof that no suspension exists outside provider coverage.",
            "Standings and squads are provider observations, not official validation or canonical ingestion.",
            "No player-to-team impact score, model feature activation, training or prediction is performed.",
        ],
    }
    if not api_key:
        report["status"] = "SKIPPED_SECRET_MISSING"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text("# DataSportsAPI feature snapshots\n\nSkipped: API secret missing.\n", encoding="utf-8")
        return report
    try:
        source_control.require_source_enabled("datasportsapi")
        report["source_permission"] = source_control.source_permission_snapshot("datasportsapi")
    except source_control.SourceControlError as exc:
        report["status"] = "SKIPPED_SOURCE_SWITCH_OFF"
        report["stop_reason"] = str(exc)
        _json_write(output / "report.json", report)
        (output / "report.md").write_text("# DataSportsAPI feature snapshots\n\nSkipped: source switch is OFF; no request was sent.\n", encoding="utf-8")
        return report

    last_request_at = None

    def request(endpoint: str, request_name: str, url: str):
        nonlocal last_request_at
        if report["requests_attempted"] >= max_requests:
            report["stop_reason"] = "REQUEST_BUDGET_EXHAUSTED"
            return None
        if last_request_at is not None:
            sleep_fn(gap_seconds)
        last_request_at = now_fn()
        report["requests_attempted"] += 1
        report["requests_by_endpoint"][endpoint] += 1
        req = Request(url, headers={
            "Authorization": f"Bearer {api_key}",
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        })
        status, headers, body, error = 0, {}, b"", None
        try:
            response = opener(req, timeout=TIMEOUT_SECONDS)
            status = int(getattr(response, "status", getattr(response, "code", 200)))
            headers = getattr(response, "headers", {})
            body = response.read()
            close = getattr(response, "close", None)
            if callable(close):
                close()
        except HTTPError as exc:
            status, headers, body = int(exc.code), exc.headers or {}, exc.read()
            error = f"HTTP_{status}"
        except (URLError, TimeoutError, OSError) as exc:
            error = f"NETWORK_ERROR:{type(exc).__name__}"
            report["stop_reason"] = error

        retrieved_at = now_fn().isoformat().replace("+00:00", "Z")
        digest = hashlib.sha256(body).hexdigest()
        raw_name = f"{report['requests_attempted']:02d}_{_slug(request_name)}.json"
        (raw_dir / raw_name).write_bytes(body)
        manifest = {
            "endpoint": endpoint,
            "request_name": request_name,
            "request_url": url,
            "retrieved_at_utc": retrieved_at,
            "http_status": status,
            "body_bytes": len(body),
            "sha256": digest,
            "raw_file": f"raw/{raw_name}",
            "response_headers": _headers_subset(headers),
        }
        if error:
            manifest["error"] = error
        report["raw_response_manifest"].append(manifest)
        if status in (401, 403, 429):
            report["stop_reason"] = f"HTTP_{status}_NO_RETRY"
            return None
        if report["stop_reason"]:
            return None
        if not 200 <= status < 300:
            return {"_http_status": status, "_error": error or f"HTTP_{status}"}
        try:
            return json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            manifest["parse_error"] = "INVALID_JSON"
            return {"_http_status": status, "_error": "INVALID_JSON"}

    selected_seasons: dict[str, dict] = {}
    for competition, league_id in sorted(league_ids.items()):
        payload = request("seasons", f"seasons_{competition}_{league_id}",
                          f"{API_ROOT}/leagues/{league_id}/seasons")
        if payload is None:
            break
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            report["season_results"].append({"competition": competition, "league_id": str(league_id),
                                              "status": "INVALID_SEASONS_RESPONSE"})
            continue
        candidates = [row for row in data if isinstance(row, dict)
                      and row.get("startYear") == 2026 and row.get("endYear") == 2027]
        if len(candidates) == 1:
            season = candidates[0]
            selected_seasons[competition] = season
            report["season_results"].append({"competition": competition, "league_id": str(league_id),
                "season_id": str(season.get("id")), "season_name": season.get("name"),
                "status": "CURRENT_SEASON_FOUND"})
        elif not candidates:
            report["season_results"].append({"competition": competition, "league_id": str(league_id),
                                              "status": "NO_2026_27_SEASON"})
        else:
            report["season_results"].append({"competition": competition, "league_id": str(league_id),
                                              "status": "AMBIGUOUS_2026_27_SEASONS"})

    for competition, season in sorted(selected_seasons.items()):
        if report["stop_reason"]:
            break
        league_id = str(league_ids[competition])
        season_id = str(season["id"])
        url = f"{API_ROOT}/leagues/{league_id}/standings?season={season_id}&group=all"
        payload = request("standings", f"standings_{competition}_{season_id}", url)
        if payload is None:
            break
        data = payload.get("data") if isinstance(payload, dict) else None
        meta = payload.get("meta") if isinstance(payload, dict) else {}
        if not isinstance(data, list):
            report["standings_snapshots"].append({"competition": competition, "league_id": league_id,
                "season_id": season_id, "status": "NO_STANDINGS_DATA"})
            continue
        report["standings_snapshots"].append({
            "competition": competition, "league_id": league_id, "season_id": season_id,
            "status": "OBSERVED", "data_items": len(data), "standing_rows": _count_standing_rows(data),
            "source": (meta or {}).get("source"), "overall": (meta or {}).get("overall"),
            "group_count": (meta or {}).get("groupCount"), "reported_count": (meta or {}).get("count"),
            "tie_break_rule": (meta or {}).get("tieBreakRule"), "score_unit": (meta or {}).get("scoreUnit"),
        })

    for team in sorted(team_targets, key=lambda row: (row["competition"], row["provider_team_id"])):
        if report["stop_reason"]:
            break
        team_id = str(team["provider_team_id"])
        payload = request("squad", f"squad_{team['competition']}_{team_id}",
                          f"{API_ROOT}/teams/{team_id}/squad")
        if payload is None:
            break
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            report["squad_snapshots"].append({**team, "status": "NO_SQUAD_DATA", "player_count": 0,
                "players_with_listed_injury": 0, "players_without_listed_injury": 0, "suspension_entries": 0})
            continue
        injury_statuses = Counter()
        players_with_injury = players_without_injury = suspension_entries = 0
        players = []
        for player in data:
            if not isinstance(player, dict):
                continue
            injury = player.get("injury")
            if isinstance(injury, dict):
                players_with_injury += 1
                if injury.get("status"):
                    injury_statuses[str(injury["status"])] += 1
            else:
                players_without_injury += 1
            suspensions = player.get("suspensions")
            if isinstance(suspensions, list):
                suspension_entries += len(suspensions)
            players.append({
                "player_id": str(player.get("id")) if player.get("id") is not None else None,
                "player_name": player.get("name"), "position": player.get("position"),
                "injury": injury, "suspensions": suspensions if isinstance(suspensions, list) else None,
            })
        report["squad_snapshots"].append({**team, "status": "OBSERVED", "player_count": len(players),
            "players_with_listed_injury": players_with_injury, "players_without_listed_injury": players_without_injury,
            "injury_status_counts": dict(sorted(injury_statuses.items())),
            "suspension_entries": suspension_entries, "players": players})

    report["summary"] = {
        "mapped_leagues": len(league_ids),
        "current_seasons_found": len(selected_seasons),
        "standings_snapshots_observed": sum(row.get("status") == "OBSERVED" for row in report["standings_snapshots"]),
        "squad_teams_requested": len(team_targets),
        "squad_teams_observed": sum(row.get("status") == "OBSERVED" for row in report["squad_snapshots"]),
        "players_observed": sum(row.get("player_count", 0) for row in report["squad_snapshots"]),
        "players_with_listed_injury": sum(row.get("players_with_listed_injury", 0) for row in report["squad_snapshots"]),
        "suspension_entries": sum(row.get("suspension_entries", 0) for row in report["squad_snapshots"]),
    }
    if report["stop_reason"]:
        report["status"] = "PARTIAL_STOPPED"
    elif (report["summary"]["current_seasons_found"] < len(league_ids)
          or report["summary"]["standings_snapshots_observed"] < len(selected_seasons)
          or report["summary"]["squad_teams_observed"] < len(team_targets)):
        report["status"] = "COMPLETED_WITH_GAPS"
    else:
        report["status"] = "COMPLETED"

    _json_write(output / "snapshots.json", {
        "generated_at_utc": report["generated_at_utc"],
        "standings_snapshots": report["standings_snapshots"],
        "squad_snapshots": report["squad_snapshots"],
    })
    _json_write(output / "report.json", report)
    lines = [
        "# DataSportsAPI standings and squad snapshots", "",
        f"- Status: {report['status']}",
        f"- Requests: {report['requests_attempted']}/{max_requests}",
        f"- Standings observed: {report['summary']['standings_snapshots_observed']}/{len(league_ids)} mapped leagues",
        f"- Squad teams observed: {report['summary']['squad_teams_observed']}/{len(team_targets)} sampled teams",
        f"- Players observed: {report['summary']['players_observed']}",
        f"- Players with a listed injury: {report['summary']['players_with_listed_injury']}",
        f"- Suspension entries: {report['summary']['suspension_entries']}",
        f"- Stop reason: {report['stop_reason'] or 'none'}", "",
        "A null injury field means no injury is listed by the provider; it is not a fitness clearance.",
        "An empty suspension list is not proof that no suspension exists outside provider coverage.",
        "These are provider snapshots. No canonical ingestion, impact score, model activation or prediction is performed.",
        "", "## Standings", "",
    ]
    for row in report["standings_snapshots"]:
        lines.append(f"- {row['competition']}: {row['status']}; rows={row.get('standing_rows', 0)}; "
                     f"source={row.get('source')}; overall={row.get('overall')}")
    lines += ["", "## Sampled squads", ""]
    for row in report["squad_snapshots"]:
        lines.append(f"- {row['competition']} — {row['canonical_display_name']} "
                     f"(provider team {row['provider_team_id']}): {row['status']}; "
                     f"players={row.get('player_count', 0)}; listed injuries={row.get('players_with_listed_injury', 0)}; "
                     f"suspensions={row.get('suspension_entries', 0)}")
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/feature_snapshots/datasportsapi")
    args = parser.parse_args(argv)
    report = collect_feature_snapshots(args.output_dir)
    print(json.dumps({key: report.get(key) for key in ("status", "requests_attempted", "stop_reason", "summary")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
