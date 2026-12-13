"""Build an offline, name-free player availability timeline from retained FPL snapshots."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .adapters.fpl_availability import VALID_CHANCES, VALID_STATUSES


# Keep the offline timeline validator aligned with the source adapter vocabulary.
KNOWN_STATUS_CODES = VALID_STATUSES
CHANCE_VALUES = VALID_CHANCES


def _parse_utc(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, str):
        raise ValueError(f"Timestamp must be a string: {value!r}")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp must include a timezone: {value}")
    return parsed


def _read_snapshot(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    snapshot = json.loads(raw)
    if not isinstance(snapshot, dict):
        raise ValueError(f"Expected JSON object in {path}")
    digest = hashlib.sha256(raw).hexdigest()
    return snapshot, digest


def build_availability_timeline(
    snapshot_paths: Iterable[str | Path],
) -> dict[str, Any]:
    """Build a deterministic timeline; no names or free-text news are emitted."""
    loaded: list[tuple[Path, dict[str, Any], str, datetime]] = []
    for item in snapshot_paths:
        path = Path(item)
        snapshot, file_sha256 = _read_snapshot(path)
        retrieved_at = snapshot.get("retrieved_at_utc")
        try:
            retrieved_dt = _parse_utc(retrieved_at)
        except ValueError as err:
            raise ValueError(f"Invalid retrieved_at_utc in {path}: {err}") from err
        if retrieved_dt is None:
            raise ValueError(f"Missing retrieved_at_utc in {path}")
        if not isinstance(snapshot.get("players"), list):
            raise ValueError(f"Missing players array in {path}")
        loaded.append((path, snapshot, file_sha256, retrieved_dt))

    if not loaded:
        raise ValueError("At least one retained snapshot is required")

    loaded.sort(
        key=lambda row: (
            row[3],
            str(row[1].get("snapshot_id") or ""),
            str(row[0]),
        )
    )

    timeline: dict[str, list[dict[str, Any]]] = {}
    snapshot_manifest: list[dict[str, Any]] = []
    validation_errors: list[str] = []
    missing_news_total = 0
    invalid_news_total = 0
    future_news_total = 0
    missing_minutes_total = 0
    missing_starts_total = 0
    missing_chance_total = 0
    invalid_chance_total = 0
    unknown_status_total: dict[str, int] = {}
    player_record_count = 0
    valid_snapshot_players: list[dict[str, dict[str, Any]]] = []

    for path, snapshot, file_sha256, retrieved_dt in loaded:
        seen_ids: set[str] = set()
        raw_snapshot_id = snapshot.get("snapshot_id")
        if raw_snapshot_id is not None and not isinstance(raw_snapshot_id, bool) and str(raw_snapshot_id).strip():
            snapshot_id = str(raw_snapshot_id)
        else:
            snapshot_id = str(snapshot["retrieved_at_utc"])

        players = snapshot["players"]
        valid_players_map: dict[str, dict[str, Any]] = {}
        missing_news = 0
        future_news = 0
        invalid_news = 0
        missing_minutes = 0
        missing_starts = 0
        missing_chance = 0
        unknown_statuses: dict[str, int] = {}
        invalid_chance = 0
        for index, player in enumerate(players):
            if not isinstance(player, dict):
                validation_errors.append(f"malformed_player_row:{path.name}:{index}")
                continue

            element_id = player.get("element_id")
            if element_id is None:
                validation_errors.append(f"missing_element_id:{path.name}:{index}")
                continue
            if isinstance(element_id, bool) or not isinstance(element_id, (int, str)):
                validation_errors.append(f"invalid_element_id:{path.name}:{index}")
                continue

            player_id = str(element_id)
            if player_id in seen_ids:
                validation_errors.append(f"duplicate_element_id:{path.name}:{player_id}")
                continue
            seen_ids.add(player_id)
            valid_players_map[player_id] = player

            status = player.get("status")
            if status not in KNOWN_STATUS_CODES:
                code = str(status)
                unknown_statuses[code] = unknown_statuses.get(code, 0) + 1
                unknown_status_total[code] = unknown_status_total.get(code, 0) + 1

            for field in (
                "chance_of_playing_this_round",
                "chance_of_playing_next_round",
            ):
                value = player.get(field)
                if value is None:
                    missing_chance += 1
                elif isinstance(value, bool) or not isinstance(value, int) or value not in CHANCE_VALUES:
                    invalid_chance += 1
                    validation_errors.append(
                        f"invalid_{field}:{path.name}:{player_id}"
                    )

            if player.get("minutes") is None:
                missing_minutes += 1
            if player.get("starts") is None:
                missing_starts += 1

            news_at = player.get("news_added_utc")
            try:
                news_dt = _parse_utc(news_at)
            except ValueError:
                news_dt = None
                invalid_news += 1
                validation_errors.append(
                    f"invalid_news_timestamp:{path.name}:{player_id}"
                )
            if not news_at:
                missing_news += 1
            elif news_dt is not None and news_dt > retrieved_dt:
                future_news += 1
                validation_errors.append(
                    f"future_news_timestamp:{path.name}:{player_id}"
                )

            event = {
                "snapshot_id": snapshot_id,
                "retrieved_at_utc": snapshot["retrieved_at_utc"],
                "team_id": player.get("team_id"),
                "element_type": player.get("element_type"),
                "status_code": status,
                "chance_this_round": player.get("chance_of_playing_this_round"),
                "chance_next_round": player.get("chance_of_playing_next_round"),
                "news_added_utc": news_at,
                "news_age_seconds": (
                    int((retrieved_dt - news_dt).total_seconds())
                    if news_dt is not None and news_dt <= retrieved_dt
                    else None
                ),
                "minutes": player.get("minutes"),
                "starts": player.get("starts"),
            }
            timeline.setdefault(player_id, []).append(event)
            player_record_count += 1

        valid_snapshot_players.append(valid_players_map)
        missing_news_total += missing_news
        future_news_total += future_news
        team_summaries = snapshot.get("team_summaries")
        team_count = len(team_summaries) if isinstance(team_summaries, list) else 0

        snapshot_manifest.append(
            {
                "snapshot_id": snapshot_id,
                "file_name": path.name,
                "retrieved_at_utc": snapshot["retrieved_at_utc"],
                "snapshot_sha256": snapshot.get("snapshot_sha256"),
                "payload_sha256": snapshot.get("payload_sha256"),
                "file_sha256": file_sha256,
                "team_count": team_count,
                "player_count": len(players),
                "missing_news_timestamp_count": missing_news,
                "future_news_timestamp_count": future_news,
                "unknown_status_counts": unknown_statuses,
                "invalid_chance_value_count": invalid_chance,
                "missing_chance_value_count": missing_chance,
                "invalid_news_timestamp_count": invalid_news,
                "missing_minutes_count": missing_minutes,
                "missing_starts_count": missing_starts,
            }
        )
        invalid_news_total += invalid_news
        missing_minutes_total += missing_minutes
        missing_starts_total += missing_starts
        missing_chance_total += missing_chance
        invalid_chance_total += invalid_chance

    adjacent: list[dict[str, Any]] = []
    for index in range(1, len(loaded)):
        previous = loaded[index - 1][1]
        current = loaded[index][1]
        previous_players = valid_snapshot_players[index - 1]
        current_players = valid_snapshot_players[index]
        matched_ids = previous_players.keys() & current_players.keys()
        status_changes = 0
        this_chance_changes = 0
        next_chance_changes = 0
        news_timestamp_changes = 0
        minutes_changes = 0
        starts_changes = 0
        team_changes = 0
        element_type_changes = 0
        for player_id in matched_ids:
            before = previous_players[player_id]
            after = current_players[player_id]
            status_changes += before.get("status") != after.get("status")
            this_chance_changes += (
                before.get("chance_of_playing_this_round")
                != after.get("chance_of_playing_this_round")
            )
            next_chance_changes += (
                before.get("chance_of_playing_next_round")
                != after.get("chance_of_playing_next_round")
            )
            news_timestamp_changes += (
                before.get("news_added_utc") != after.get("news_added_utc")
            )
            minutes_changes += before.get("minutes") != after.get("minutes")
            starts_changes += before.get("starts") != after.get("starts")
            team_changes += before.get("team_id") != after.get("team_id")
            element_type_changes += (
                before.get("element_type") != after.get("element_type")
            )

        adjacent.append(
            {
                "from_snapshot_id": previous.get("snapshot_id"),
                "to_snapshot_id": current.get("snapshot_id"),
                "from_retrieved_at_utc": previous.get("retrieved_at_utc"),
                "to_retrieved_at_utc": current.get("retrieved_at_utc"),
                "matched_players": len(matched_ids),
                "added_players": len(current_players.keys() - previous_players.keys()),
                "removed_players": len(previous_players.keys() - current_players.keys()),
                "status_changed_players": status_changes,
                "chance_this_round_changed_players": this_chance_changes,
                "chance_next_round_changed_players": next_chance_changes,
                "news_timestamp_changed_players": news_timestamp_changes,
                "minutes_changed_players": minutes_changes,
                "starts_changed_players": starts_changes,
                "team_id_changed_players": team_changes,
                "element_type_changed_players": element_type_changes,
            }
        )

    timelines = [
        {"element_id": player_id, "events": events}
        for player_id, events in sorted(timeline.items())
    ]
    return {
        "schema_version": 1,
        "source": "fpl_public_bootstrap",
        "season_label": loaded[-1][1].get("season_label"),
        "snapshot_count": len(snapshot_manifest),
        "unique_player_count": len(timelines),
        "player_record_count": player_record_count,
        "missing_news_timestamp_count": missing_news_total,
        "invalid_news_timestamp_count": invalid_news_total,
        "future_news_timestamp_count": future_news_total,
        "missing_minutes_count": missing_minutes_total,
        "missing_starts_count": missing_starts_total,
        "missing_chance_value_count": missing_chance_total,
        "invalid_chance_value_count": invalid_chance_total,
        "unknown_status_counts": unknown_status_total,
        "validation_errors": sorted(validation_errors),
        "snapshots": snapshot_manifest,
        "adjacent_comparisons": adjacent,
        "player_timelines": timelines,
        "data_boundary": (
            "IDs, team IDs, position type, raw status code, chance fields, "
            "news timestamp, minutes and starts only. No player names, free-text "
            "news, injury descriptions, birth dates, prices, fantasy scores, "
            "ownership or transfers."
        ),
        "model_readiness": {
            "availability_feature_activated": False,
            "player_to_team_impact_validated": False,
            "prediction_eligible": False,
            "reason": (
                "Timeline is observational only. Missing/stale news and null "
                "chance remain unknown; no validated player-to-team impact model "
                "is produced."
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build_availability_timeline(sorted(args.snapshot_dir.glob("*.json")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "snapshot_count": result["snapshot_count"],
                "unique_player_count": result["unique_player_count"],
                "player_record_count": result["player_record_count"],
                "validation_error_count": len(result["validation_errors"]),
                "availability_feature_activated": False,
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
