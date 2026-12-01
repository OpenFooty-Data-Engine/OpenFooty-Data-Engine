"""Minimal-field, private FPL availability snapshot collector.

Only player IDs, team IDs, position type, availability status/chances, update
timestamps and season minutes/starts are retained. Names and free-text news are
never persisted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "fpl"
ENDPOINT = "https://fantasy.premierleague.com/api/bootstrap-static/"
PARSER_VERSION = "fpl-minimal-availability-v1"
VALID_STATUSES = frozenset({"a", "d", "i", "s", "u", "n"})
VALID_CHANCES = frozenset({0, 25, 50, 75, 100})
USER_AGENT = "OpenFooty-Data-Engine/0.1 FPL availability collector"


def iso_utc(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing timestamp: {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive timestamp in {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return sha256_bytes(encoded)


def optional_int(value: object, field: str, errors: list[str], player_id: int) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        errors.append(f"Player id {player_id}: {field} is boolean")
        return None
    try:
        result = int(value)
    except (TypeError, ValueError):
        errors.append(f"Player id {player_id}: invalid {field} value")
        return None
    if result < 0:
        errors.append(f"Player id {player_id}: negative {field} value")
        return None
    return result


def optional_chance(
    value: object, field: str, errors: list[str], player_id: int
) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        errors.append(f"Player id {player_id}: {field} is boolean")
        return None
    try:
        chance = int(value)
    except (TypeError, ValueError):
        errors.append(f"Player id {player_id}: invalid {field} value")
        return None
    if chance not in VALID_CHANCES:
        errors.append(f"Player id {player_id}: unexpected {field} value {chance}")
        return None
    return chance


def build_snapshot(
    payload: dict[str, Any],
    raw_bytes: bytes,
    retrieved_at: datetime,
    *,
    season_label: str = "2026/27",
) -> tuple[dict[str, Any], dict[str, Any]]:
    errors: list[str] = []
    teams = payload.get("teams")
    players = payload.get("elements")
    events = payload.get("events")
    if not isinstance(teams, list) or not isinstance(players, list):
        raise ValueError("FPL response must contain teams[] and elements[] arrays")
    if not isinstance(events, list) or not events:
        raise ValueError("FPL response must contain a non-empty events[] array")

    team_names: dict[int, str] = {}
    for team in teams:
        if (
            not isinstance(team, dict)
            or not isinstance(team.get("id"), int)
            or isinstance(team.get("id"), bool)
        ):
            errors.append("A team row is missing an integer id")
            continue
        team_id = team["id"]
        if team_id in team_names:
            errors.append(f"Duplicate team id: {team_id}")
        team_names[team_id] = str(team.get("name") or f"team-{team_id}")

    team_summaries: dict[int, dict[str, Any]] = {
        team_id: {
            "team_id": team_id,
            "team_name": name,
            "player_records": 0,
            "status_counts": {},
            "chance_this_round_counts": {},
            "chance_next_round_counts": {},
            "missing_news_timestamp_count": 0,
            "news_timestamp_count": 0,
            "latest_news_added_utc": None,
            "missing_minutes_count": 0,
            "missing_starts_count": 0,
        }
        for team_id, name in sorted(team_names.items())
    }

    seen_player_ids: set[int] = set()
    player_records: list[dict[str, Any]] = []
    unknown_status_counts: Counter[str] = Counter()
    future_news_timestamp_count = 0
    missing_news_timestamp_count = 0
    missing_minutes_count = 0
    missing_starts_count = 0

    retrieved_utc = retrieved_at.astimezone(timezone.utc)
    for index, player in enumerate(players):
        if not isinstance(player, dict):
            errors.append(f"Player row {index} is not an object")
            continue
        player_id = player.get("id")
        team_id = player.get("team")
        if not isinstance(player_id, int) or isinstance(player_id, bool):
            errors.append(f"Player row {index} has no integer id")
            continue
        if player_id in seen_player_ids:
            errors.append(f"Duplicate player id: {player_id}")
        seen_player_ids.add(player_id)
        if (
            not isinstance(team_id, int)
            or isinstance(team_id, bool)
            or team_id not in team_summaries
        ):
            errors.append(f"Player id {player_id} has unmapped team id")
            continue

        summary = team_summaries[team_id]
        summary["player_records"] += 1
        status = str(player.get("status") or "").strip().lower()
        if status not in VALID_STATUSES:
            unknown_status_counts[status or "<missing>"] += 1
        summary["status_counts"][status or "<missing>"] = (
            summary["status_counts"].get(status or "<missing>", 0) + 1
        )

        chance_this = optional_chance(
            player.get("chance_of_playing_this_round"),
            "chance_of_playing_this_round",
            errors,
            player_id,
        )
        chance_next = optional_chance(
            player.get("chance_of_playing_next_round"),
            "chance_of_playing_next_round",
            errors,
            player_id,
        )
        for field, value, key in (
            ("this", chance_this, "chance_this_round_counts"),
            ("next", chance_next, "chance_next_round_counts"),
        ):
            bucket = "null" if value is None else str(value)
            summary[key][bucket] = summary[key].get(bucket, 0) + 1

        news_added_utc: str | None = None
        news_added = player.get("news_added")
        if not news_added:
            missing_news_timestamp_count += 1
            summary["missing_news_timestamp_count"] += 1
        else:
            try:
                news_time = parse_utc(news_added, "news_added")
                news_added_utc = iso_utc(news_time)
                summary["news_timestamp_count"] += 1
                if news_time > retrieved_utc:
                    future_news_timestamp_count += 1
                latest = summary["latest_news_added_utc"]
                if latest is None or news_time > parse_utc(latest, "latest_news_added_utc"):
                    summary["latest_news_added_utc"] = news_added_utc
            except ValueError as exc:
                errors.append(f"Player id {player_id}: {exc}")

        minutes = optional_int(player.get("minutes"), "minutes", errors, player_id)
        starts = optional_int(player.get("starts"), "starts", errors, player_id)
        if minutes is None:
            missing_minutes_count += 1
            summary["missing_minutes_count"] += 1
        if starts is None:
            missing_starts_count += 1
            summary["missing_starts_count"] += 1

        element_type = optional_int(
            player.get("element_type"), "element_type", errors, player_id
        )
        player_records.append({
            "element_id": player_id,
            "team_id": team_id,
            "team_name": team_names[team_id],
            "element_type": element_type,
            "status": status or None,
            "chance_of_playing_this_round": chance_this,
            "chance_of_playing_next_round": chance_next,
            "news_added_utc": news_added_utc,
            "minutes": minutes,
            "starts": starts,
        })

    event_rows = []
    for event in events:
        if not isinstance(event, dict):
            continue
        event_rows.append({
            "id": event.get("id"),
            "deadline_time": event.get("deadline_time"),
            "finished": event.get("finished"),
            "is_current": event.get("is_current"),
            "is_next": event.get("is_next"),
        })

    snapshot_id = iso_utc(retrieved_utc)
    team_rows = list(team_summaries.values())
    minimal_payload = {
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "source": "official-fpl-public-api",
        "endpoint": ENDPOINT,
        "season_label": season_label,
        "snapshot_id": snapshot_id,
        "retrieved_at_utc": snapshot_id,
        "payload_sha256": sha256_bytes(raw_bytes),
        "parser_version": PARSER_VERSION,
        "events": event_rows,
        "team_summaries": team_rows,
        "players": sorted(player_records, key=lambda row: row["element_id"]),
        "validation": {
            "unknown_status_counts": dict(sorted(unknown_status_counts.items())),
            "missing_news_timestamp_count": missing_news_timestamp_count,
            "future_news_timestamp_count": future_news_timestamp_count,
            "missing_minutes_count": missing_minutes_count,
            "missing_starts_count": missing_starts_count,
            "errors": errors,
        },
        "data_boundary": (
            "Minimal player availability metadata only: IDs, team, position type, status, "
            "chance, news timestamp, season minutes and starts. No player names, free-text "
            "news, birth dates, prices, fantasy scores, ownership, transfers or raw payload."
        ),
    }
    minimal_payload["snapshot_sha256"] = canonical_sha256({
        key: value for key, value in minimal_payload.items()
        if key not in {"snapshot_sha256", "snapshot_id", "retrieved_at_utc", "payload_sha256"}
    })

    report = {
        "schema_version": "fpl-availability-collection-v1",
        "parser_version": PARSER_VERSION,
        "source_id": SOURCE_ID,
        "endpoint": ENDPOINT,
        "season_label": season_label,
        "snapshot_id": snapshot_id,
        "retrieved_at_utc": snapshot_id,
        "payload_sha256": minimal_payload["payload_sha256"],
        "snapshot_sha256": minimal_payload["snapshot_sha256"],
        "team_count": len(team_names),
        "event_count": len(event_rows),
        "player_record_count": len(player_records),
        "unique_player_id_count": len(seen_player_ids),
        "status_counts": dict(sorted(
            sum_status_counts(team_rows).items()
        )),
        "unknown_status_counts": dict(sorted(unknown_status_counts.items())),
        "missing_news_timestamp_count": missing_news_timestamp_count,
        "future_news_timestamp_count": future_news_timestamp_count,
        "missing_minutes_count": missing_minutes_count,
        "missing_starts_count": missing_starts_count,
        "errors": errors,
        "teams": team_rows,
        "source_permissions": None,
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
        "overall_pass": (
            len(team_names) == 20
            and len(event_rows) > 0
            and len(player_records) == len(players)
            and len(seen_player_ids) == len(players)
            and not unknown_status_counts
            and future_news_timestamp_count == 0
            and not errors
        ),
        "data_boundary": "Aggregate team-level diagnostics only; no player IDs or names are emitted in this report.",
    }
    return minimal_payload, report


def sum_status_counts(team_rows: list[dict[str, Any]]) -> Counter[str]:
    total: Counter[str] = Counter()
    for team in team_rows:
        total.update(team["status_counts"])
    return total


def load_archive_index(archive_dir: Path) -> dict[str, Any]:
    path = archive_dir / "archive_index.json"
    if not path.exists():
        return {
            "schema_version": 1,
            "archive_type": "fpl_private_minimal_availability_archive",
            "snapshots": [],
        }
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("snapshots"), list):
        raise ValueError("Invalid FPL availability archive_index.json")
    return payload


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def append_snapshot(
    archive_dir: Path, index: dict[str, Any], snapshot: dict[str, Any]
) -> str:
    safe_id = (
        snapshot["snapshot_id"]
        .replace(":", "")
        .replace("-", "")
        .replace(".", "")
    )
    path = (
        archive_dir
        / "snapshots"
        / snapshot["season_label"].replace("/", "-")
        / f"{safe_id}.json"
    )
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite FPL snapshot: {path}")
    write_json(path, snapshot)
    index["snapshots"].append({
        "snapshot_id": snapshot["snapshot_id"],
        "path": path.relative_to(archive_dir).as_posix(),
        "retrieved_at_utc": snapshot["retrieved_at_utc"],
        "payload_sha256": snapshot["payload_sha256"],
        "snapshot_sha256": snapshot["snapshot_sha256"],
        "team_count": len(snapshot["team_summaries"]),
        "player_record_count": len(snapshot["players"]),
    })
    index["updated_at_utc"] = snapshot["retrieved_at_utc"]
    write_json(archive_dir / "archive_index.json", index)
    return path.relative_to(archive_dir).as_posix()


def fetch_payload(
    *,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    attempts: int = 2,
) -> tuple[dict[str, Any], bytes, datetime]:
    request = urllib.request.Request(
        ENDPOINT,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    for attempt in range(attempts):
        try:
            with opener(request, timeout=60) as response:
                status = getattr(response, "status", None)
                if status is None:
                    status = response.getcode()
                if status != 200:
                    raise RuntimeError(f"FPL returned HTTP {status}")
                raw = response.read()
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError("FPL response is not a JSON object")
            return payload, raw, datetime.now(timezone.utc)
        except urllib.error.HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504} or attempt == attempts - 1:
                raise
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            sleeper(min(delay, 30))
        except urllib.error.URLError:
            if attempt == attempts - 1:
                raise
            sleeper(2 ** attempt)
    raise RuntimeError("Unable to retrieve FPL bootstrap-static snapshot")


def collect_snapshot(
    archive_dir: str | Path,
    *,
    output_dir: str | Path = "diagnostics",
    season_label: str = "2026/27",
    control_path: str | Path | None = None,
    fetcher: Callable[[], tuple[dict[str, Any], bytes, datetime]] = fetch_payload,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "quarantine_collection", path=control_path)
    payload, raw_bytes, retrieved_at = fetcher()
    snapshot, report = build_snapshot(
        payload, raw_bytes, retrieved_at, season_label=season_label
    )
    archive = Path(archive_dir)
    archive.mkdir(parents=True, exist_ok=True)
    index = load_archive_index(archive)
    report["snapshot_path"] = append_snapshot(archive, index, snapshot)
    report["archive_snapshot_count"] = len(index["snapshots"])
    report["source_permissions"] = source_permission_snapshot(SOURCE_ID, path=control_path)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = retrieved_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
    write_json(output / f"fpl_availability_collection_{stamp}.json", report)
    lines = [
        "# FPL minimal availability snapshot collection",
        "",
        f"- Retrieved UTC: {report['retrieved_at_utc']}",
        f"- Teams: {report['team_count']}",
        f"- Player records archived: {report['player_record_count']}",
        f"- Unique player IDs: {report['unique_player_id_count']}",
        f"- Status distribution: {report['status_counts']}",
        f"- Missing news timestamps: {report['missing_news_timestamp_count']}",
        f"- Future news timestamps: {report['future_news_timestamp_count']}",
        f"- Missing minutes/starts: {report['missing_minutes_count']}/{report['missing_starts_count']}",
        f"- Archive snapshots: {report['archive_snapshot_count']}",
        f"- Overall pass: {report['overall_pass']}",
        "",
        report["data_boundary"],
    ]
    if report["errors"]:
        lines.extend(["", "## Validation errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    (output / f"fpl_availability_collection_{stamp}.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("diagnostics"))
    parser.add_argument("--season-label", default="2026/27")
    args = parser.parse_args()
    report = collect_snapshot(
        args.archive_dir,
        output_dir=args.output_dir,
        season_label=args.season_label,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    # Persist the quarantined snapshot even when validation flags are present;
    # the workflow evaluates overall_pass after the archive commit.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
