"""Aggregate-only adjacent snapshot audit for DataSportsAPI squad evidence."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

INJURY_FIELDS = ("description", "status", "since", "expectedReturn", "updatedAt")


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _teams(snapshot: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result = {}
    for team in snapshot.get("squad_snapshots", []):
        team_id = str(team.get("provider_team_id") or "").strip()
        if not team_id:
            raise ValueError("Every squad snapshot must have provider_team_id")
        if team_id in result:
            raise ValueError(f"Duplicate team snapshot: {team_id}")
        result[team_id] = team
    return result


def _players(team: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result = {}
    for player in team.get("players", []):
        player_id = str(player.get("player_id") or "").strip()
        if not player_id:
            continue
        if player_id in result:
            raise ValueError("Duplicate player ID within team snapshot")
        result[player_id] = player
    return result


def audit_snapshots(older: dict[str, Any], newer: dict[str, Any]) -> dict[str, Any]:
    old_at = _parse_datetime(older.get("generated_at_utc"))
    new_at = _parse_datetime(newer.get("generated_at_utc"))
    if old_at is None or new_at is None:
        raise ValueError("Snapshot generated_at_utc values must be timezone-aware")
    if new_at <= old_at:
        raise ValueError("Newer snapshot must be later than older snapshot")

    old_teams, new_teams = _teams(older), _teams(newer)
    matched_teams = set(old_teams) & set(new_teams)
    old_player_count = sum(len(_players(team)) for team in old_teams.values())
    new_player_count = sum(len(_players(team)) for team in new_teams.values())
    players_in_removed_teams = sum(len(_players(old_teams[k])) for k in set(old_teams) - set(new_teams))
    players_in_new_teams = sum(len(_players(new_teams[k])) for k in set(new_teams) - set(old_teams))
    old_injuries = sum(sum(isinstance(p.get("injury"), dict) for p in _players(t).values()) for t in old_teams.values())
    new_injuries = sum(sum(isinstance(p.get("injury"), dict) for p in _players(t).values()) for t in new_teams.values())
    old_suspensions = sum(sum(len(p.get("suspensions") or []) for p in _players(t).values()) for t in old_teams.values())
    new_suspensions = sum(sum(len(p.get("suspensions") or []) for p in _players(t).values()) for t in new_teams.values())

    matched_players = added_players = removed_players = 0
    injury_changed = suspension_changed = 0
    presence, field_changes, status_changes = Counter(), Counter(), Counter()
    age_buckets = Counter()
    missing_updated = missing_return = future_updated = return_before = 0
    team_changes = []

    for team_id in sorted(matched_teams):
        old_team, new_team = old_teams[team_id], new_teams[team_id]
        before, after = _players(old_team), _players(new_team)
        matched = set(before) & set(after)
        added, removed = set(after) - set(before), set(before) - set(after)
        matched_players += len(matched)
        added_players += len(added)
        removed_players += len(removed)
        old_team_injuries = sum(isinstance(p.get("injury"), dict) for p in before.values())
        new_team_injuries = sum(isinstance(p.get("injury"), dict) for p in after.values())
        old_team_susp = sum(len(p.get("suspensions") or []) for p in before.values())
        new_team_susp = sum(len(p.get("suspensions") or []) for p in after.values())
        team_injury_changes = team_suspension_changes = 0

        for player_id in matched:
            old_player, new_player = before[player_id], after[player_id]
            old_injury = old_player.get("injury") if isinstance(old_player.get("injury"), dict) else None
            new_injury = new_player.get("injury") if isinstance(new_player.get("injury"), dict) else None
            if old_injury != new_injury:
                injury_changed += 1
                team_injury_changes += 1
                presence[f"{'listed' if old_injury else 'none'} -> {'listed' if new_injury else 'none'}"] += 1
                if old_injury and new_injury:
                    for field in INJURY_FIELDS:
                        if old_injury.get(field) != new_injury.get(field):
                            field_changes[field] += 1
                    old_status, new_status = old_injury.get("status"), new_injury.get("status")
                    if old_status != new_status:
                        status_changes[f"{old_status or 'null'} -> {new_status or 'null'}"] += 1
            if (old_player.get("suspensions") or []) != (new_player.get("suspensions") or []):
                suspension_changed += 1
                team_suspension_changes += 1

        team_changes.append({
            "competition": new_team.get("competition"),
            "team": new_team.get("canonical_display_name") or new_team.get("provider_name"),
            "older_player_count": len(before), "newer_player_count": len(after),
            "players_added": len(added), "players_removed": len(removed),
            "older_listed_injury_count": old_team_injuries,
            "newer_listed_injury_count": new_team_injuries,
            "older_suspension_entry_count": old_team_susp,
            "newer_suspension_entry_count": new_team_susp,
            "matched_players_with_injury_record_change": team_injury_changes,
            "matched_players_with_suspension_record_change": team_suspension_changes,
        })

    for team in new_teams.values():
        for player in team.get("players", []):
            injury = player.get("injury")
            if not isinstance(injury, dict):
                continue
            updated = _parse_datetime(injury.get("updatedAt"))
            if updated is None:
                missing_updated += 1
            elif updated > new_at:
                future_updated += 1
            else:
                days = (new_at - updated).total_seconds() / 86400
                age_buckets["up_to_7_days" if days <= 7 else "8_to_14_days" if days <= 14 else
                            "15_to_30_days" if days <= 30 else "over_30_days"] += 1
            expected = injury.get("expectedReturn")
            if not expected:
                missing_return += 1
            else:
                try:
                    if date.fromisoformat(str(expected)[:10]) < new_at.date():
                        return_before += 1
                except ValueError:
                    missing_return += 1

    return {
        "schema_version": 1,
        "audit_type": "datasportsapi_adjacent_squad_snapshot_change_audit",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "snapshots": {
            "older_generated_at_utc": old_at.isoformat().replace("+00:00", "Z"),
            "newer_generated_at_utc": new_at.isoformat().replace("+00:00", "Z"),
            "older_team_count": len(old_teams), "newer_team_count": len(new_teams),
            "matched_team_count": len(matched_teams),
            "teams_added": len(set(new_teams) - set(old_teams)),
            "teams_removed": len(set(old_teams) - set(new_teams)),
        },
        "coverage": {
            "older_player_records": old_player_count, "newer_player_records": new_player_count,
            "matched_player_records": matched_players, "player_records_added": added_players,
            "player_records_removed_within_matched_teams": removed_players,
            "player_records_in_newly_sampled_teams": players_in_new_teams,
            "player_records_in_removed_teams": players_in_removed_teams,
            "older_players_with_listed_injury": old_injuries,
            "newer_players_with_listed_injury": new_injuries,
            "older_suspension_entries": old_suspensions, "newer_suspension_entries": new_suspensions,
        },
        "changes": {
            "matched_players_with_injury_record_change": injury_changed,
            "injury_presence_transition_counts": dict(sorted(presence.items())),
            "injury_field_change_counts": dict(sorted(field_changes.items())),
            "injury_status_transition_counts": dict(sorted(status_changes.items())),
            "matched_players_with_suspension_record_change": suspension_changed,
        },
        "newer_snapshot_injury_timestamp_quality": {
            "updated_at_age_buckets": dict(sorted(age_buckets.items())),
            "missing_updated_at_count": missing_updated, "future_updated_at_count": future_updated,
            "missing_or_invalid_expected_return_count": missing_return,
            "expected_return_before_snapshot_count": return_before,
        },
        "team_changes": team_changes,
        "privacy_boundary": {
            "player_ids_emitted": False, "player_names_emitted": False,
            "free_text_injury_descriptions_emitted": False, "player_level_records_emitted": False,
        },
        "interpretation": [
            "Changes are provider observations, not verified injury/suspension truth or guarantees of availability.",
            "A missing injury object does not establish fitness; an empty suspension list does not establish that no suspension exists outside provider coverage.",
            "UpdatedAt age and expected-return dates are source metadata; they do not establish medical clearance or match availability.",
            "The sample covers only teams selected from the evidence-only alias register, not complete competition squads.",
            "No player-impact score, canonical feature, training input or prediction value is produced.",
        ],
        "canonical_ingestion": False, "prediction_use": False, "training_use": False,
    }



def render_markdown(report: dict[str, Any]) -> str:
    coverage = report["coverage"]
    changes = report["changes"]
    quality = report["newer_snapshot_injury_timestamp_quality"]
    lines = [
        "# DataSportsAPI adjacent squad snapshot audit", "",
        f"- Older snapshot: {report['snapshots']['older_generated_at_utc']}",
        f"- Newer snapshot: {report['snapshots']['newer_generated_at_utc']}",
        f"- Teams matched: {report['snapshots']['matched_team_count']}/{report['snapshots']['older_team_count']} older teams",
        f"- Player records: {coverage['older_player_records']} → {coverage['newer_player_records']}",
        f"- Matched player records: {coverage['matched_player_records']}",
        f"- Player records added/removed within matched teams: {coverage['player_records_added']}/{coverage['player_records_removed_within_matched_teams']}",
        f"- Listed injury records: {coverage['older_players_with_listed_injury']} → {coverage['newer_players_with_listed_injury']}",
        f"- Suspension entries: {coverage['older_suspension_entries']} → {coverage['newer_suspension_entries']}",
        f"- Matched players with injury-record changes: {changes['matched_players_with_injury_record_change']}",
        f"- Matched players with suspension-record changes: {changes['matched_players_with_suspension_record_change']}",
        "", "## Injury record changes", "",
        "| Transition | Count |", "|---|---:|",
    ]
    for name, count in changes["injury_presence_transition_counts"].items():
        lines.append(f"| {name} | {count} |")
    lines += ["", "## Injury timestamp quality", "",
              "| Check | Count |", "|---|---:|"]
    lines.extend([
        f"| Missing updatedAt | {quality['missing_updated_at_count']} |",
        f"| Future updatedAt | {quality['future_updated_at_count']} |",
        f"| Missing/invalid expectedReturn | {quality['missing_or_invalid_expected_return_count']} |",
        f"| expectedReturn before snapshot | {quality['expected_return_before_snapshot_count']} |",
    ])
    lines += ["", "## Team-level changes", "",
              "| Competition | Team | Squad size | Listed injuries | Suspension entries |",
              "|---|---|---:|---:|---:|"]
    for team in report["team_changes"]:
        if (team["players_added"] or team["players_removed"]
                or team["older_listed_injury_count"] != team["newer_listed_injury_count"]
                or team["older_suspension_entry_count"] != team["newer_suspension_entry_count"]):
            lines.append(
                f"| {team['competition']} | {team['team']} | "
                f"{team['older_player_count']} → {team['newer_player_count']} | "
                f"{team['older_listed_injury_count']} → {team['newer_listed_injury_count']} | "
                f"{team['older_suspension_entry_count']} → {team['newer_suspension_entry_count']} |"
            )
    lines += ["", "Aggregate-only diagnostics. Provider observations are not verified injury/suspension truth "
              "or guarantees of availability. Missing injury data is not fitness clearance; no player-level "
              "identifiers, names or free-text descriptions are emitted. No canonical ingestion, training "
              "or prediction use is enabled.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("older_snapshots_json")
    parser.add_argument("newer_snapshots_json")
    parser.add_argument("--output", default="diagnostics/datasportsapi_squad_change_audit.json")
    parser.add_argument("--markdown-output")
    args = parser.parse_args()
    older = json.loads(Path(args.older_snapshots_json).read_text(encoding="utf-8"))
    newer = json.loads(Path(args.newer_snapshots_json).read_text(encoding="utf-8"))
    report = audit_snapshots(older, newer)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_output = Path(args.markdown_output) if args.markdown_output else output.with_suffix(".md")
    markdown_output.parent.mkdir(parents=True, exist_ok=True)
    markdown_output.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({"coverage": report["coverage"], "changes": report["changes"],
                      "timestamp_quality": report["newer_snapshot_injury_timestamp_quality"]}, indent=2))


if __name__ == "__main__":
    main()
