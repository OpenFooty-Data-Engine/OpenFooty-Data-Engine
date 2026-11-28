"""Privacy-conscious offline comparison of two retained DataSportsAPI squad snapshots."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def _utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _load_snapshot(path: str | Path) -> dict:
    path = Path(path)
    archive_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(path) as archive:
        report = json.loads(archive.read("report.json"))
        manifest = {item["raw_file"]: item for item in report.get("raw_response_manifest", []) if item.get("raw_file")}
        teams = {}
        hash_checks = []
        for raw_name in sorted(name for name in archive.namelist() if name.startswith("raw/squad_") and name.endswith(".raw")):
            raw_bytes = archive.read(raw_name)
            expected = manifest.get(raw_name, {}).get("sha256")
            actual = hashlib.sha256(raw_bytes).hexdigest()
            hash_checks.append({"raw_file": raw_name, "verified": bool(expected) and expected == actual})
            payload = json.loads(raw_bytes)
            team_id = raw_name.rsplit("_", 1)[-1].removesuffix(".raw")
            players = {str(player["id"]): player for player in payload.get("data", []) if isinstance(player, dict) and player.get("id") is not None}
            teams[team_id] = players
        metadata = {str(row["provider_team_id"]): row for row in report.get("squad_snapshots", []) if row.get("provider_team_id") is not None}
    return {"path": path, "archive_sha256": archive_sha, "report": report, "teams": teams, "metadata": metadata, "hash_checks": hash_checks}


def _snapshot_quality(snapshot: dict) -> dict:
    at = _utc(snapshot["report"]["generated_at_utc"])
    counts = Counter()
    status_counts = Counter()
    player_count = injury_count = suspension_count = 0
    for players in snapshot["teams"].values():
        for player in players.values():
            player_count += 1
            injury = player.get("injury")
            suspension_count += len(player.get("suspensions") or [])
            if not injury:
                continue
            injury_count += 1
            status_counts[str(injury.get("status") or "UNKNOWN_STATUS")] += 1
            for field in ("since", "expectedReturn", "updatedAt"):
                value = injury.get(field)
                if not value:
                    counts[f"{field}_missing"] += 1
                    continue
                try:
                    parsed = _utc(value if "T" in value else f"{value}T00:00:00Z")
                except (TypeError, ValueError):
                    counts[f"{field}_invalid"] += 1
                    continue
                if field == "updatedAt":
                    if parsed > at:
                        counts["updatedAt_future"] += 1
                    else:
                        age_days = (at - parsed).total_seconds() / 86400
                        for limit in (7, 14, 30):
                            if age_days > limit:
                                counts[f"updatedAt_older_than_{limit}_days"] += 1
                elif field == "since" and parsed > at:
                    counts["since_future"] += 1
    pre_kickoff = after_kickoff = 0
    for row in snapshot["report"].get("squad_snapshots", []):
        try:
            kickoff = _utc(row["kickoff_utc"])
        except (KeyError, TypeError, ValueError):
            continue
        if at < kickoff:
            pre_kickoff += 1
        else:
            after_kickoff += 1
    return {
        "retrieved_at_utc": snapshot["report"]["generated_at_utc"],
        "archive_sha256": snapshot["archive_sha256"],
        "squad_team_count": len(snapshot["teams"]),
        "raw_squad_hashes_verified": sum(x["verified"] for x in snapshot["hash_checks"]),
        "raw_squad_hash_count": len(snapshot["hash_checks"]),
        "raw_squad_hash_failures": sum(not x["verified"] for x in snapshot["hash_checks"]),
        "player_record_count": player_count,
        "players_with_injury_object": injury_count,
        "players_without_injury_object_unknown_not_available": player_count - injury_count,
        "suspension_entry_count": suspension_count,
        "injury_status_counts": dict(sorted(status_counts.items())),
        "injury_timestamp_quality": dict(sorted(counts.items())),
        "squad_rows_pre_kickoff": pre_kickoff,
        "squad_rows_at_or_after_kickoff": after_kickoff,
    }


def compare_snapshots(older_path: str | Path, newer_path: str | Path) -> dict:
    older = _load_snapshot(older_path)
    newer = _load_snapshot(newer_path)
    old_at = _utc(older["report"]["generated_at_utc"])
    new_at = _utc(newer["report"]["generated_at_utc"])
    if new_at <= old_at:
        raise ValueError("newer snapshot must have a later retrieval timestamp")
    old_teams, new_teams = older["teams"], newer["teams"]
    team_rows = []
    totals = Counter()
    for team_id in sorted(set(old_teams) & set(new_teams)):
        old_players, new_players = old_teams[team_id], new_teams[team_id]
        matched = set(old_players) & set(new_players)
        added = set(new_players) - set(old_players)
        removed = set(old_players) - set(new_players)
        injury_added = injury_cleared = injury_updated = suspension_changed = 0
        for player_id in matched:
            old_injury, new_injury = old_players[player_id].get("injury"), new_players[player_id].get("injury")
            if old_injury != new_injury:
                if old_injury is None and new_injury is not None:
                    injury_added += 1
                elif old_injury is not None and new_injury is None:
                    injury_cleared += 1
                else:
                    injury_updated += 1
            if (old_players[player_id].get("suspensions") or []) != (new_players[player_id].get("suspensions") or []):
                suspension_changed += 1
        meta = newer["metadata"].get(team_id) or older["metadata"].get(team_id) or {}
        row = {
            "competition": meta.get("competition"),
            "team_label": meta.get("canonical_display_name") or meta.get("provider_name"),
            "older_player_count": len(old_players),
            "newer_player_count": len(new_players),
            "matched_player_records": len(matched),
            "player_records_added": len(added),
            "player_records_removed": len(removed),
            "injury_records_added": injury_added,
            "injury_records_cleared": injury_cleared,
            "injury_records_updated": injury_updated,
            "suspension_records_changed": suspension_changed,
        }
        team_rows.append(row)
        for key, value in row.items():
            if key not in {"competition", "team_label"} and isinstance(value, int):
                totals[key] += value
    older_quality, newer_quality = _snapshot_quality(older), _snapshot_quality(newer)
    hash_failures = older_quality["raw_squad_hash_failures"] + newer_quality["raw_squad_hash_failures"]
    return {
        "schema_version": 1,
        "audit_id": "datasportsapi-squad-adjacent-snapshot-comparison-2026-11-28",
        "source": {
            "provider": "DataSportsAPI",
            "season": "2026/27",
            "older_workflow_run_id": 45955383797,
            "older_artifact_id": 15179070900,
            "newer_workflow_run_id": 46109721054,
            "newer_artifact_id": 15248712565,
            "comparison_interval_hours": round((new_at - old_at).total_seconds() / 3600, 3),
        },
        "older_snapshot": older_quality,
        "newer_snapshot": newer_quality,
        "team_comparison": team_rows,
        "comparison_totals": dict(sorted(totals.items())),
        "limitations": [
            "Only 14 sampled teams are compared; this is not full competition or squad coverage.",
            "One sampled club per competition does not represent every club in that competition.",
            "Injury and suspension object changes are provider feed-state changes, not official confirmation.",
            "No injury object means UNKNOWN/NOT_REPORTED, not AVAILABLE.",
            "A squad row captured at or after its linked fixture kickoff is not pre-kickoff availability evidence for that fixture.",
            "No player names, player IDs or free-text injury descriptions are emitted.",
            "No role-impact score, team-impact score, prediction feature, training input or forecast is produced.",
        ],
        "decision": {
            "layer8_status": "PARTIAL",
            "availability_score_calculated": False,
            "canonical_ingestion": False,
            "feature_activation": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "model_weights_changed": False,
            "raw_provider_observations_modified": False,
            "all_raw_squad_hashes_verified": hash_failures == 0,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("older_snapshot", type=Path)
    parser.add_argument("newer_snapshot", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare_snapshots(args.older_snapshot, args.newer_snapshot)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not report["decision"]["all_raw_squad_hashes_verified"]:
        return 2
    if report["comparison_totals"]["matched_player_records"] != 403:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
