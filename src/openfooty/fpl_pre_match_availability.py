"""Select and aggregate pre-match FPL availability observations without scoring them."""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .adapters.fpl_availability import VALID_CHANCES, VALID_STATUSES

SOURCE_ID = "fpl"
SUPPORTED_COMPETITIONS = frozenset({"eng.1"})


def _utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def _canonical_sha256(payload: Any) -> str:
    raw = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _snapshot_digest(snapshot: Mapping[str, Any]) -> str:
    excluded = {"snapshot_sha256", "snapshot_id", "retrieved_at_utc", "payload_sha256"}
    return _canonical_sha256({
        key: value for key, value in snapshot.items() if key not in excluded
    })


def _safe_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"FPL archive path escapes root: {relative}")
    if not path.is_file():
        raise FileNotFoundError(f"FPL archive snapshot missing: {relative}")
    return path


def _verify_snapshot(snapshot: dict[str, Any], entry: dict[str, Any]) -> None:
    if snapshot.get("schema_version") != 1 or snapshot.get("source_id") != SOURCE_ID:
        raise ValueError("Invalid FPL snapshot identity/schema")
    if snapshot.get("snapshot_sha256") != _snapshot_digest(snapshot):
        raise ValueError("FPL snapshot SHA-256 mismatch")
    if entry.get("snapshot_sha256") != snapshot.get("snapshot_sha256"):
        raise ValueError("FPL archive index snapshot hash mismatch")
    if entry.get("payload_sha256") != snapshot.get("payload_sha256"):
        raise ValueError("FPL archive index payload hash mismatch")
    if entry.get("snapshot_id") != snapshot.get("snapshot_id"):
        raise ValueError("FPL archive index snapshot ID mismatch")
    if entry.get("retrieved_at_utc") != snapshot.get("retrieved_at_utc"):
        raise ValueError("FPL archive index retrieval timestamp mismatch")
    if not isinstance(snapshot.get("players"), list):
        raise ValueError("FPL snapshot players[] is missing")
    if not isinstance(snapshot.get("team_summaries"), list):
        raise ValueError("FPL snapshot team_summaries[] is missing")

    retrieved = _utc(snapshot.get("retrieved_at_utc"), "snapshot retrieved_at_utc")
    teams: set[int] = set()
    for team in snapshot["team_summaries"]:
        team_id = team.get("team_id")
        if not isinstance(team_id, int) or isinstance(team_id, bool) or team_id in teams:
            raise ValueError("FPL snapshot has invalid or duplicate team IDs")
        teams.add(team_id)

    players: set[int] = set()
    for player in snapshot["players"]:
        player_id = player.get("element_id")
        team_id = player.get("team_id")
        if not isinstance(player_id, int) or isinstance(player_id, bool) or player_id in players:
            raise ValueError("FPL snapshot has invalid or duplicate player IDs")
        players.add(player_id)
        if not isinstance(team_id, int) or isinstance(team_id, bool) or team_id not in teams:
            raise ValueError(f"FPL player {player_id} has an unmapped team ID")
        status = player.get("status")
        if status is not None and status not in VALID_STATUSES:
            raise ValueError(f"FPL player {player_id} has unknown status code {status!r}")
        for field in (
            "chance_of_playing_this_round",
            "chance_of_playing_next_round",
        ):
            chance = player.get(field)
            if chance is not None and (isinstance(chance, bool) or chance not in VALID_CHANCES):
                raise ValueError(f"FPL player {player_id} has invalid {field}")
        news_added = player.get("news_added_utc")
        if news_added is not None and _utc(news_added, "news_added_utc") > retrieved:
            raise ValueError(f"FPL player {player_id} has future-dated news_added")
        for field in ("minutes", "starts", "element_type"):
            value = player.get(field)
            if value is not None and (
                not isinstance(value, int) or isinstance(value, bool) or value < 0
            ):
                raise ValueError(f"FPL player {player_id} has invalid {field}")


def load_latest_pre_match_snapshot(
    archive_dir: str | Path,
    target_kickoff_utc: str,
    *,
    season_label: str = "2026/27",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Load the newest verified snapshot retrieved strictly before target kickoff."""
    root = Path(archive_dir).resolve()
    index_path = root / "archive_index.json"
    if not index_path.is_file():
        raise FileNotFoundError("FPL archive_index.json is missing")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    if (
        index.get("schema_version") != 1
        or not isinstance(index.get("snapshots"), list)
    ):
        raise ValueError("Invalid FPL availability archive index")

    target = _utc(target_kickoff_utc, "target kickoff")
    candidates: list[tuple[datetime, dict[str, Any], dict[str, Any]]] = []
    for entry in index["snapshots"]:
        relative = str(entry.get("path") or "")
        if not relative:
            raise ValueError("FPL archive index entry has no path")
        path = _safe_path(root, relative)
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        _verify_snapshot(snapshot, entry)
        if snapshot.get("season_label") != season_label:
            continue
        retrieved = _utc(snapshot["retrieved_at_utc"], "snapshot retrieved_at_utc")
        if retrieved < target:
            candidates.append((retrieved, snapshot, entry))

    if not candidates:
        raise LookupError("No verified FPL snapshot was retrieved before target kickoff")
    retrieved, snapshot, entry = max(candidates, key=lambda row: row[0])
    return snapshot, {
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_sha256": snapshot["snapshot_sha256"],
        "payload_sha256": snapshot["payload_sha256"],
        "retrieved_at_utc": snapshot["retrieved_at_utc"],
        "target_kickoff_utc": target.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "age_seconds_at_kickoff": int((target - retrieved).total_seconds()),
        "archive_path": entry["path"],
        "season_label": season_label,
    }


def _team_observation(
    snapshot: dict[str, Any],
    fpl_team_id: int,
    canonical_team_id: str,
) -> dict[str, Any]:
    team = next(
        (row for row in snapshot["team_summaries"] if row["team_id"] == fpl_team_id),
        None,
    )
    if team is None:
        return {
            "canonical_team_id": canonical_team_id,
            "fpl_team_id": fpl_team_id,
            "coverage_status": "unknown_team_not_in_snapshot",
            "player_record_count": 0,
            "status_counts": {},
            "position_status_counts": {},
            "chance_this_round_counts": {},
            "chance_next_round_counts": {},
            "missing_chance_count": 0,
            "missing_news_timestamp_count": 0,
            "season_minutes_by_status": {},
            "season_starts_by_status": {},
        }

    players = [row for row in snapshot["players"] if row["team_id"] == fpl_team_id]
    if len(players) != int(team["player_records"]):
        raise ValueError(
            f"FPL team {fpl_team_id} summary/player row count does not reconcile"
        )

    status_counts: Counter[str] = Counter()
    position_status: dict[str, Counter[str]] = defaultdict(Counter)
    chance_this: Counter[str] = Counter()
    chance_next: Counter[str] = Counter()
    minutes_by_status: Counter[str] = Counter()
    starts_by_status: Counter[str] = Counter()
    minutes_by_chance: Counter[str] = Counter()
    starts_by_chance: Counter[str] = Counter()
    minutes_by_position_and_chance: dict[str, Counter[str]] = defaultdict(Counter)
    starts_by_position_and_chance: dict[str, Counter[str]] = defaultdict(Counter)
    missing_minutes = 0
    missing_starts = 0
    missing_chance = 0
    missing_news = 0

    for player in players:
        status = str(player.get("status") or "<missing>")
        position = str(player.get("element_type") or "<missing>")
        status_counts[status] += 1
        position_status[position][status] += 1
        for field, counts in (
            ("chance_of_playing_this_round", chance_this),
            ("chance_of_playing_next_round", chance_next),
        ):
            chance = player.get(field)
            counts["null" if chance is None else str(chance)] += 1
            if chance is None:
                missing_chance += 1
        if player.get("news_added_utc") is None:
            missing_news += 1
        chance_next_value = player.get("chance_of_playing_next_round")
        chance_next_key = (
            "null" if chance_next_value is None else str(chance_next_value)
        )
        minutes = player.get("minutes")
        if minutes is not None:
            minutes_by_status[status] += minutes
            minutes_by_chance[chance_next_key] += minutes
            minutes_by_position_and_chance[position][chance_next_key] += minutes
        else:
            missing_minutes += 1
        starts = player.get("starts")
        if starts is not None:
            starts_by_status[status] += starts
            starts_by_chance[chance_next_key] += starts
            starts_by_position_and_chance[position][chance_next_key] += starts
        else:
            missing_starts += 1

    return {
        "canonical_team_id": canonical_team_id,
        "fpl_team_id": fpl_team_id,
        "fpl_team_name": team["team_name"],
        "coverage_status": "observed",
        "player_record_count": len(players),
        "status_counts": dict(sorted(status_counts.items())),
        "position_status_counts": {
            position: dict(sorted(counts.items()))
            for position, counts in sorted(position_status.items())
        },
        "chance_this_round_counts": dict(sorted(chance_this.items())),
        "chance_next_round_counts": dict(sorted(chance_next.items())),
        "missing_chance_count": missing_chance,
        "missing_news_timestamp_count": missing_news,
        "season_minutes_by_status": dict(sorted(minutes_by_status.items())),
        "season_starts_by_status": dict(sorted(starts_by_status.items())),
        "season_minutes_by_chance_next_round": dict(sorted(minutes_by_chance.items())),
        "season_starts_by_chance_next_round": dict(sorted(starts_by_chance.items())),
        "season_minutes_by_position_and_chance_next_round": {
            position: dict(sorted(counts.items()))
            for position, counts in sorted(minutes_by_position_and_chance.items())
        },
        "season_starts_by_position_and_chance_next_round": {
            position: dict(sorted(counts.items()))
            for position, counts in sorted(starts_by_position_and_chance.items())
        },
        "missing_season_minutes_count": missing_minutes,
        "missing_season_starts_count": missing_starts,
        "season_minutes_and_starts_are_context_only": True,
    }


def build_pre_match_availability_observations(
    archive_dir: str | Path,
    target_fixture: Mapping[str, Any],
    *,
    canonical_team_to_fpl_id: Mapping[str, int],
    max_age_seconds: int | None = None,
    season_label: str = "2026/27",
) -> dict[str, Any]:
    """Return aggregate EPL availability observations; never emit a team-impact score."""
    competition = str(target_fixture.get("competition_id") or "")
    fixture_id = str(target_fixture.get("fixture_id") or target_fixture.get("match_id") or "")
    home_id = str(target_fixture.get("home_team_id") or "")
    away_id = str(target_fixture.get("away_team_id") or "")
    if not fixture_id or not competition or not home_id or not away_id or home_id == away_id:
        raise ValueError("Target fixture has incomplete or conflicting team identity")
    kickoff = _utc(target_fixture.get("kickoff_utc"), "target kickoff")
    fixture_retrieved = _utc(
        target_fixture.get("retrieved_at_utc"), "target fixture retrieved_at_utc"
    )
    if fixture_retrieved >= kickoff:
        raise ValueError("Target fixture was not retrieved before kickoff")

    if competition not in SUPPORTED_COMPETITIONS:
        return {
            "schema_version": "fpl-pre-match-availability-observations-v1",
            "source_id": SOURCE_ID,
            "supported": False,
            "fixture_id": fixture_id,
            "competition_id": competition,
            "as_of_kickoff_utc": target_fixture["kickoff_utc"],
            "home_team_id": home_id,
            "away_team_id": away_id,
            "reason": "FPL availability source is qualified for Premier League only",
            "prediction_use": False,
            "training_use": False,
            "team_impact_score": None,
        }
    if max_age_seconds is not None and (
        isinstance(max_age_seconds, bool)
        or not isinstance(max_age_seconds, int)
        or max_age_seconds < 0
    ):
        raise ValueError("max_age_seconds must be a non-negative integer or None")

    mapping = {str(key): value for key, value in canonical_team_to_fpl_id.items()}
    if any(not isinstance(value, int) or isinstance(value, bool) for value in mapping.values()):
        raise ValueError("Canonical-to-FPL team map must contain integer FPL team IDs")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Canonical-to-FPL team map contains duplicate FPL team IDs")
    if home_id not in mapping or away_id not in mapping:
        raise ValueError("Target team identity is not mapped to the FPL catalogue")

    snapshot, provenance = load_latest_pre_match_snapshot(
        archive_dir, target_fixture["kickoff_utc"], season_label=season_label
    )
    stale = (
        max_age_seconds is not None
        and provenance["age_seconds_at_kickoff"] > max_age_seconds
    )
    home = _team_observation(snapshot, mapping[home_id], home_id)
    away = _team_observation(snapshot, mapping[away_id], away_id)
    return {
        "schema_version": "fpl-pre-match-availability-observations-v1",
        "source_id": SOURCE_ID,
        "fixture_id": fixture_id,
        "competition_id": competition,
        "as_of_kickoff_utc": target_fixture["kickoff_utc"],
        "snapshot": provenance,
        "freshness": {
            "max_age_seconds": max_age_seconds,
            "is_stale": stale,
            "freshness_policy": (
                "Caller-supplied; no implicit freshness threshold is invented"
            ),
        },
        "home_team": home,
        "away_team": away,
        "coverage_status": (
            "stale_snapshot" if stale else
            "partial_or_missing" if (
                home["coverage_status"] != "observed"
                or away["coverage_status"] != "observed"
                or home["missing_chance_count"] > 0
                or away["missing_chance_count"] > 0
                or home["missing_news_timestamp_count"] > 0
                or away["missing_news_timestamp_count"] > 0
            ) else "observed"
        ),
        "team_impact_score": None,
        "team_impact_score_status": "NOT_CALCULATED_PENDING_VALIDATED_ROLE_IMPORTANCE",
        "season_minutes_and_starts_are_context_only": True,
        "prediction_use": False,
        "training_use": False,
        "model_weight_activation": False,
    }
