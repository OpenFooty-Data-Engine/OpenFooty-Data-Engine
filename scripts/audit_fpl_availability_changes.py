"""Compare adjacent verified FPL availability snapshots using aggregate-only output.

No player names, player IDs, raw injury text or availability score is emitted.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openfooty.adapters.fpl_availability import load_archive_index
from openfooty.fpl_pre_match_availability import _safe_path, _utc, _verify_snapshot


TRACKED_FIELDS = (
    "status",
    "chance_of_playing_this_round",
    "chance_of_playing_next_round",
    "news_added_utc",
    "minutes",
    "starts",
    "team_id",
    "element_type",
)


def _transition_key(before: Any, after: Any) -> str:
    return f"{before if before is not None else 'null'} -> {after if after is not None else 'null'}"


def build_change_report(older: dict[str, Any], newer: dict[str, Any]) -> dict[str, Any]:
    """Compare two already-verified snapshots; return aggregate counts only."""
    old_time = _utc(older.get("retrieved_at_utc"), "older retrieved_at_utc")
    new_time = _utc(newer.get("retrieved_at_utc"), "newer retrieved_at_utc")
    if new_time <= old_time:
        raise ValueError("Snapshots must be strictly chronological")
    if older.get("source_id") != "fpl" or newer.get("source_id") != "fpl":
        raise ValueError("Both snapshots must be official FPL snapshots")
    if older.get("season_label") != newer.get("season_label"):
        raise ValueError("Cannot compare snapshots from different seasons")

    old_players = {row["element_id"]: row for row in older["players"]}
    new_players = {row["element_id"]: row for row in newer["players"]}
    old_ids, new_ids = set(old_players), set(new_players)
    matched_ids = old_ids & new_ids
    changed_fields = Counter()
    status_transitions = Counter()
    next_chance_transitions = Counter()
    changed_rows = 0

    for player_id in matched_ids:
        before, after = old_players[player_id], new_players[player_id]
        row_changed = False
        for field in TRACKED_FIELDS:
            if before.get(field) != after.get(field):
                changed_fields[field] += 1
                row_changed = True
        if before.get("status") != after.get("status"):
            status_transitions[_transition_key(before.get("status"), after.get("status"))] += 1
        if before.get("chance_of_playing_next_round") != after.get("chance_of_playing_next_round"):
            next_chance_transitions[
                _transition_key(
                    before.get("chance_of_playing_next_round"),
                    after.get("chance_of_playing_next_round"),
                )
            ] += 1
        if row_changed:
            changed_rows += 1

    old_validation = older.get("validation", {})
    new_validation = newer.get("validation", {})
    old_count = len(older["players"])
    new_count = len(newer["players"])
    return {
        "schema_version": 1,
        "audit_type": "fpl_adjacent_snapshot_change_audit",
        "status": "COMPLETED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source": "official-fpl-public-api",
        "season_label": newer["season_label"],
        "snapshots": [
            {
                "snapshot_id": older["snapshot_id"],
                "retrieved_at_utc": older["retrieved_at_utc"],
                "payload_sha256": older["payload_sha256"],
                "snapshot_sha256": older["snapshot_sha256"],
            },
            {
                "snapshot_id": newer["snapshot_id"],
                "retrieved_at_utc": newer["retrieved_at_utc"],
                "payload_sha256": newer["payload_sha256"],
                "snapshot_sha256": newer["snapshot_sha256"],
            },
        ],
        "coverage": {
            "older_player_records": old_count,
            "newer_player_records": new_count,
            "matched_player_records": len(matched_ids),
            "player_records_added": len(new_ids - old_ids),
            "player_records_removed": len(old_ids - new_ids),
            "older_team_count": len(older["team_summaries"]),
            "newer_team_count": len(newer["team_summaries"]),
            "older_missing_news_timestamp_count": old_validation.get("missing_news_timestamp_count"),
            "newer_missing_news_timestamp_count": new_validation.get("missing_news_timestamp_count"),
            "older_news_timestamp_count": old_count - int(old_validation.get("missing_news_timestamp_count", 0)),
            "newer_news_timestamp_count": new_count - int(new_validation.get("missing_news_timestamp_count", 0)),
            "older_validation_error_count": len(old_validation.get("errors", [])),
            "newer_validation_error_count": len(new_validation.get("errors", [])),
            "older_future_news_timestamp_count": old_validation.get("future_news_timestamp_count"),
            "newer_future_news_timestamp_count": new_validation.get("future_news_timestamp_count"),
        },
        "changes": {
            "player_records_with_any_tracked_change": changed_rows,
            "field_change_counts": {field: changed_fields.get(field, 0) for field in TRACKED_FIELDS},
            "status_transition_counts": dict(sorted(status_transitions.items())),
            "chance_of_playing_next_round_transition_counts": dict(sorted(next_chance_transitions.items())),
        },
        "privacy_boundary": {
            "player_names_emitted": False,
            "player_ids_emitted": False,
            "free_text_news_emitted": False,
        },
        "interpretation": [
            "Status and chance transitions are source observations, not verified match availability or guarantees.",
            "A missing news timestamp is not evidence that a player is available.",
            "Season minutes and starts are descriptive historical context, not a player-quality or expected-minutes score.",
            "No team-impact score, canonical feature, training input or prediction value is produced.",
        ],
    }


def load_latest_verified_pair(
    archive_dir: str | Path, *, season_label: str = "2026/27"
) -> tuple[dict[str, Any], dict[str, Any]]:
    root = Path(archive_dir).resolve()
    index = load_archive_index(root)
    entries = sorted(
        index["snapshots"],
        key=lambda row: _utc(row.get("retrieved_at_utc"), "archive retrieved_at_utc"),
    )
    verified: list[dict[str, Any]] = []
    for entry in entries:
        snapshot_path = _safe_path(root, str(entry.get("path") or ""))
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        _verify_snapshot(snapshot, entry)
        if snapshot.get("season_label") == season_label:
            verified.append(snapshot)
    if len(verified) < 2:
        raise LookupError("At least two verified FPL snapshots are required")
    return verified[-2], verified[-1]


def write_report(report: dict[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = report["snapshots"][-1]["retrieved_at_utc"][:10]
    json_path = output / f"fpl_availability_change_audit_{stamp}.json"
    md_path = output / f"fpl_availability_change_audit_{stamp}.md"
    json_path.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    changes = report["changes"]
    coverage = report["coverage"]
    lines = [
        "# FPL adjacent-snapshot availability change audit",
        "",
        f"- Older snapshot: {report['snapshots'][0]['retrieved_at_utc']}",
        f"- Newer snapshot: {report['snapshots'][1]['retrieved_at_utc']}",
        f"- Matched player records: {coverage['matched_player_records']}",
        f"- Player records added/removed: {coverage['player_records_added']}/{coverage['player_records_removed']}",
        f"- Player records with tracked changes: {changes['player_records_with_any_tracked_change']}",
        f"- Field changes: {changes['field_change_counts']}",
        f"- Status transitions: {changes['status_transition_counts']}",
        f"- Next-round chance transitions: {changes['chance_of_playing_next_round_transition_counts']}",
        f"- Missing news timestamps (older/newer): {coverage['older_missing_news_timestamp_count']}/{coverage['newer_missing_news_timestamp_count']}",
        "",
        "Aggregate-only output. Player names, IDs and free-text news are not emitted.",
        "No availability score or prediction feature is produced.",
    ]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", required=True)
    parser.add_argument("--output-dir", default="diagnostics")
    parser.add_argument("--season-label", default="2026/27")
    args = parser.parse_args()
    older, newer = load_latest_verified_pair(
        args.archive_dir, season_label=args.season_label
    )
    report = build_change_report(older, newer)
    json_path, md_path = write_report(report, args.output_dir)
    print(json.dumps({
        "status": report["status"],
        "matched_player_records": report["coverage"]["matched_player_records"],
        "changed_player_records": report["changes"]["player_records_with_any_tracked_change"],
        "json_report": str(json_path),
        "markdown_report": str(md_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
