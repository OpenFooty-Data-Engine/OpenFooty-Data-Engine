"""Bounded daily DataSportsAPI standings and squad/availability snapshots."""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import source_control
from .free_tier_provider_qualification import Client, DATASPORTS_COMPETITION_IDS
from .provider_policy import provider_decision
from .provider_state import ProviderStateStore

MAX_REQUESTS = 54
RATE_GAP_SECONDS = 6.1


def load_team_targets(path: str | Path | None = None, *, teams_per_competition: int = 1) -> list[dict[str, str]]:
    """Select a deterministic sample from the evidence-only 2026/27 alias register."""
    if teams_per_competition < 1:
        raise ValueError("teams_per_competition must be at least 1")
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


def _json_write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def collect_feature_snapshots(
    output_dir: str | Path,
    api_key: str | None = None,
    *,
    league_ids: dict[str, str] | None = None,
    team_targets: list[dict[str, str]] | None = None,
    teams_per_competition: int = 2,
    opener=None,
    max_requests: int = MAX_REQUESTS,
    gap_seconds: float = RATE_GAP_SECONDS,
    now_fn=lambda: datetime.now(timezone.utc),
    state_path: str | Path | None = None,
) -> dict:
    """Collect current standings and sampled squads without retries or canonical ingestion."""
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    api_key = (api_key if api_key is not None else os.environ.get("DATASPORTSAPI_API_KEY", "")).strip()
    league_ids = dict(league_ids or {name: league_id for league_id, name in DATASPORTS_COMPETITION_IDS.items()})
    team_targets = list(team_targets if team_targets is not None else load_team_targets(teams_per_competition=teams_per_competition))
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
            "squad_teams_per_competition": teams_per_competition,
            "combined_qualification_and_feature_budget": 45 + max_requests,
            "statistics_snapshot_additional_request_budget": 12,
            "combined_with_statistics_snapshot_budget": 45 + max_requests + 12,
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
            "The squad sample is two teams per competition from the 2026/27 evidence-only alias register; it is not complete team coverage.",
            "A null injury field means no injury is listed by this source; it is not proof that a player is fit.",
            "An empty suspension list is not proof that no suspension exists outside provider coverage.",
            "Standings and squads are provider observations, not official validation or canonical ingestion.",
            "No player-to-team impact score, model feature activation, training or prediction is performed.",
        ],
    }
    decision = provider_decision("datasportsapi")
    if not decision["quarantine_allowed"]:
        report["provider_policy"] = decision
        report["status"] = "SKIPPED_PROVIDER_POLICY_BLOCKED"
        report["stop_reason"] = f"{decision['state']}: {decision['reason']}"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text(
            "# DataSportsAPI feature snapshots\n\n"
            f"Skipped by provider policy: `{report['stop_reason']}`. "
            "No provider request was sent; historical data remains retained.\n",
            encoding="utf-8",
        )
        return report
    if not api_key:
        report["status"] = "SKIPPED_SECRET_MISSING"
        _json_write(output / "report.json", report)
        (output / "report.md").write_text("# DataSportsAPI feature snapshots\n\nSkipped: API secret missing.\n", encoding="utf-8")
        return report
    try:
        source_control.require_source_operation("datasportsapi", "quarantine_collection")
        report["source_permission"] = source_control.source_permission_snapshot("datasportsapi")
    except source_control.SourceControlError as exc:
        report["status"] = "SKIPPED_SOURCE_SWITCH_OFF"
        report["stop_reason"] = str(exc)
        _json_write(output / "report.json", report)
        (output / "report.md").write_text("# DataSportsAPI feature snapshots\n\nSkipped: source switch is OFF; no request was sent.\n", encoding="utf-8")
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
                "# DataSportsAPI feature snapshots\n\n"
                f"Skipped by durable provider state: `{report['stop_reason']}`. "
                "No provider request was sent.\n",
                encoding="utf-8",
            )
            return report

    client_kwargs = {"gap": gap_seconds, "source_id": "datasportsapi", "state_store": state_store}
    if opener is not None:
        client_kwargs["opener"] = opener
    client = Client("datasportsapi", raw_dir, max_requests, **client_kwargs)
    selected_seasons: dict[str, dict] = {}

    def request(endpoint: str, name: str, url: str):
        before = client.calls
        payload = client.get(name, url, {"Authorization": f"Bearer {api_key}"})
        if client.calls > before:
            report["requests_by_endpoint"][endpoint] += 1
        return payload

    for competition, league_id in sorted(league_ids.items()):
        payload = request("seasons", f"seasons_{competition}_{league_id}",
                          f"https://api.datasportsapi.com/v2/leagues/{league_id}/seasons")
        if payload is None:
            break
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            report["season_results"].append({"competition": competition, "league_id": str(league_id),
                                              "status": "INVALID_SEASONS_RESPONSE"})
            continue
        candidates = [row for row in data if isinstance(row, dict)
                      and int(row.get("startYear") or 0) == 2026
                      and int(row.get("endYear") or 0) == 2027]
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
        if client.stop_reason:
            break
        league_id = str(league_ids[competition])
        season_id = str(season["id"])
        url = f"https://api.datasportsapi.com/v2/leagues/{league_id}/standings?season={season_id}&group=all"
        payload = request("standings", f"standings_{competition}_{season_id}", url)
        if payload is None:
            break
        data = payload.get("data") if isinstance(payload, dict) else None
        meta = payload.get("meta") if isinstance(payload, dict) else {}
        if not isinstance(meta, dict):
            meta = {}
        if not isinstance(data, list):
            report["standings_snapshots"].append({"competition": competition, "league_id": league_id,
                "season_id": season_id, "status": "NO_STANDINGS_DATA"})
            continue
        tables = [item for item in data if isinstance(item, dict)]

        def shared_table_value(field: str):
            values = [table.get(field) for table in tables]
            if not values or any(value != values[0] for value in values[1:]):
                return None
            return values[0]

        table_metadata = [
            {
                "name": table.get("name"),
                "primary": table.get("primary"),
                "overall": table.get("overall"),
                "tie_break_rule": table.get("tieBreakRule"),
                "score_unit": table.get("scoreUnit"),
                "notes": table.get("notes"),
                "standing_rows": _count_standing_rows(table.get("rows") or []),
            }
            for table in tables
        ]
        report["standings_snapshots"].append({
            "competition": competition, "league_id": league_id, "season_id": season_id,
            "status": "OBSERVED", "data_items": len(data), "standing_rows": _count_standing_rows(data),
            "source": meta.get("source"), "provider_table_type": meta.get("type"),
            "overall": shared_table_value("overall"), "primary": shared_table_value("primary"),
            "table_name": shared_table_value("name"),
            "group_count": meta.get("groupCount"), "reported_count": meta.get("count"),
            "tie_break_rule": shared_table_value("tieBreakRule"),
            "score_unit": shared_table_value("scoreUnit"), "table_metadata": table_metadata,
        })

    for team in sorted(team_targets, key=lambda row: (row["competition"], row["provider_team_id"])):
        if client.stop_reason:
            break
        team_id = str(team["provider_team_id"])
        payload = request("squad", f"squad_{team['competition']}_{team_id}",
                          f"https://api.datasportsapi.com/v2/teams/{team_id}/squad")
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
        "mapped_leagues": len(league_ids),
        "current_seasons_found": len(selected_seasons),
        "standings_snapshots_observed": sum(row.get("status") == "OBSERVED" for row in report["standings_snapshots"]),
        "squad_teams_requested": len(team_targets),
        "squad_teams_observed": sum(row.get("status") == "OBSERVED" for row in report["squad_snapshots"]),
        "players_observed": sum(row.get("player_count", 0) for row in report["squad_snapshots"]),
        "players_with_listed_injury": sum(row.get("players_with_listed_injury", 0) for row in report["squad_snapshots"]),
        "suspension_entries": sum(row.get("suspension_entries", 0) for row in report["squad_snapshots"]),
    }
    if client.stop_reason:
        report["status"] = (
            "PROVIDER_ACCESS_BLOCKED"
            if "402" in str(client.stop_reason)
            else "PARTIAL_STOPPED"
        )
        if "402" in str(client.stop_reason) and state_store is not None:
            state_store.set_state(
                "datasportsapi", "ENTITLEMENT_BLOCKED",
                reason="payment_required",
            )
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
        tie_break = (row.get("tie_break_rule") or "not exposed").replace(chr(10), " | ")
        lines.append(
            f"- {row['competition']}: {row['status']}; rows={row.get('standing_rows', 0)}; "
            f"source={row.get('source')}; overall={row.get('overall')}; "
            f"score_unit={row.get('score_unit')}; tie_break_rule={tie_break}"
        )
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
    parser.add_argument("--teams-per-competition", type=int, default=2)
    parser.add_argument("--state-path")
    args = parser.parse_args(argv)
    report = collect_feature_snapshots(
        args.output_dir, teams_per_competition=args.teams_per_competition,
        state_path=args.state_path,
    )
    print(json.dumps({key: report.get(key) for key in ("status", "requests_attempted", "stop_reason", "summary")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
