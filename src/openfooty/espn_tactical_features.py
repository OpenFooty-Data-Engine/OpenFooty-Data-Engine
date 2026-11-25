"""Build leakage-safe tactical profiles from the private ESPN summary archive."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .tactical_features import build_tactical_features

SOURCE_ID = "espn"
FEATURE_VERSION = "espn-tactical-profiles-v1"
METRIC_MAP = {
    "totalShots": "shots",
    "shotsOnTarget": "shots_on_target",
    "blockedShots": "shots_blocked",
    "wonCorners": "corners",
    "foulsCommitted": "fouls",
    "offsides": "offsides",
    "yellowCards": "yellow_cards",
    "redCards": "red_cards",
    "possessionPct": "possession_percent",
    "totalPasses": "passes",
    "accuratePasses": "accurate_passes",
    "totalCrosses": "crosses",
    "accurateCrosses": "accurate_crosses",
    "totalLongBalls": "long_balls",
    "accurateLongBalls": "accurate_long_balls",
    "totalTackles": "tackles",
    "effectiveTackles": "effective_tackles",
    "interceptions": "interceptions",
    "totalClearance": "clearances",
    "effectiveClearance": "effective_clearances",
    "saves": "saves",
    "penaltyKickShots": "penalties_taken",
    "penaltyKickGoals": "penalties_scored",
}

def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _parse_utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def _safe_archive_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError(f"Archive path escapes root: {relative}")
    if not candidate.is_file():
        raise FileNotFoundError(f"Archive observation is missing: {relative}")
    return candidate


def _verify_observation(observation: dict[str, Any], entry: dict[str, Any]) -> None:
    if observation.get("source_id") != SOURCE_ID:
        raise ValueError("ESPN archive observation has the wrong source_id")
    if observation.get("status") != "completed":
        raise ValueError("ESPN archive contains a non-completed observation")
    teams = observation.get("teams")
    if not isinstance(teams, list) or len(teams) != 2:
        raise ValueError("ESPN archive observation must contain two team rows")
    if {row.get("home_away") for row in teams} != {"home", "away"}:
        raise ValueError("ESPN archive observation has invalid home/away team rows")

    team_hash = _canonical_sha256(teams)
    result_hash = _canonical_sha256({
        "home_score_raw": observation.get("home_score_raw"),
        "away_score_raw": observation.get("away_score_raw"),
        "home_goals": observation.get("home_goals"),
        "away_goals": observation.get("away_goals"),
    })
    record_hash = _canonical_sha256({
        "team_stats_sha256": team_hash,
        "match_result_sha256": result_hash,
    })
    if team_hash != observation.get("team_stats_sha256"):
        raise ValueError("ESPN team statistics hash mismatch")
    if result_hash != observation.get("match_result_sha256"):
        raise ValueError("ESPN match-result hash mismatch")
    if record_hash != observation.get("record_sha256"):
        raise ValueError("ESPN combined record hash mismatch")
    if entry.get("record_sha256") != record_hash:
        raise ValueError("ESPN archive index record hash mismatch")
    if str(entry.get("source_event_id")) != str(observation.get("source_event_id")):
        raise ValueError("ESPN archive index event ID mismatch")
    if str(entry.get("competition_slug")) != str(observation.get("competition_slug")):
        raise ValueError("ESPN archive index competition mismatch")
    if int(entry.get("season_year")) != int(observation.get("season_year")):
        raise ValueError("ESPN archive index season mismatch")


def load_espn_summary_archive(
    archive_dir: str | Path,
    *,
    current_season_id: str = "2026",
    previous_season_id: str = "2025",
) -> dict[str, Any]:
    root = Path(archive_dir).resolve()
    index_path = root / "archive_index.json"
    if not index_path.is_file():
        raise FileNotFoundError("ESPN archive_index.json is missing")
    index_bytes = index_path.read_bytes()
    index = json.loads(index_bytes)
    if (
        index.get("schema_version") != 1
        or not isinstance(index.get("observations"), dict)
        or not isinstance(index.get("revisions"), dict)
    ):
        raise ValueError("Invalid ESPN summary archive index")

    active_seasons = {str(current_season_id), str(previous_season_id)}
    history_matches: list[dict[str, Any]] = []
    team_statistics: list[dict[str, Any]] = []
    digest_rows: list[dict[str, str]] = []
    missing_score_count = 0
    metric_missing_counts: dict[str, int] = {}
    excluded_season_count = 0

    for key, entry in sorted(index["observations"].items()):
        season_id = str(entry.get("season_year") or "")
        if season_id not in active_seasons:
            excluded_season_count += 1
            continue
        relative_path = entry.get("latest_revision_path") or entry.get("path")
        if not relative_path:
            raise ValueError(f"ESPN archive index entry {key} has no observation path")
        observation_path = _safe_archive_path(root, str(relative_path))
        observation_bytes = observation_path.read_bytes()
        observation = json.loads(observation_bytes)
        _verify_observation(observation, entry)

        event_id = str(observation["source_event_id"])
        slug = str(observation["competition_slug"])
        match_id = f"{slug}:{event_id}"
        kickoff = str(observation["kickoff_utc"])
        retrieved = str(observation["source_retrieved_at_utc"])
        _parse_utc(kickoff, "kickoff_utc")
        _parse_utc(retrieved, "source_retrieved_at_utc")
        if observation.get("home_goals") is None or observation.get("away_goals") is None:
            missing_score_count += 1

        history_matches.append({
            "match_id": match_id,
            "source_id": SOURCE_ID,
            "source_record_id": event_id,
            "record_hash": observation["record_sha256"],
            "source_url": observation["summary_source_url"],
            "retrieved_at_utc": retrieved,
            "season_id": season_id,
            "competition_id": slug,
            "home_team_id": str(observation["home_team_id"]),
            "away_team_id": str(observation["away_team_id"]),
            "kickoff_utc": kickoff,
            "status": "completed",
            "home_goals": observation.get("home_goals"),
            "away_goals": observation.get("away_goals"),
        })

        for team in observation["teams"]:
            row: dict[str, Any] = {
                "match_id": match_id,
                "team_id": str(team["team_id"]),
                "layer": "feed",
            }
            metrics = team.get("metrics") or {}
            for espn_name, tactical_name in METRIC_MAP.items():
                value = metrics.get(espn_name)
                if value is None:
                    metric_missing_counts[espn_name] = metric_missing_counts.get(espn_name, 0) + 1
                else:
                    row[tactical_name] = float(value)
            team_statistics.append(row)

        digest_rows.append({
            "event_key": key,
            "record_sha256": observation["record_sha256"],
            "file_sha256": _sha256_bytes(observation_bytes),
        })

    archive_digest = _canonical_sha256({
        "index_sha256": _sha256_bytes(index_bytes),
        "records": digest_rows,
    })
    return {
        "source_id": SOURCE_ID,
        "archive_sha256": archive_digest,
        "current_season_id": str(current_season_id),
        "previous_season_id": str(previous_season_id),
        "history_matches": history_matches,
        "team_statistics": team_statistics,
        "shots": [],
        "events": [],
        "team_sheets": [],
        "scope_counts": {
            "archive_index_observations": len(index["observations"]),
            "active_season_observations": len(history_matches),
            "older_season_observations_excluded": excluded_season_count,
            "history_matches_missing_scores": missing_score_count,
            "team_statistics_rows": len(team_statistics),
            "team_statistics_metric_missing_counts": dict(sorted(metric_missing_counts.items())),
        },
    }


def normalize_target_fixtures(
    fixture_report: dict[str, Any], *, current_season_id: str = "2026"
) -> tuple[list[dict[str, Any]], int]:
    if fixture_report.get("source_id") != SOURCE_ID:
        raise ValueError("Target fixture report is not from ESPN")
    rows = fixture_report.get("fixtures")
    if not isinstance(rows, list):
        raise ValueError("Target fixture report must contain fixtures[]")

    targets: list[dict[str, Any]] = []
    seen: set[str] = set()
    skipped = 0
    for row in rows:
        if str(row.get("season") or "") != str(current_season_id):
            skipped += 1
            continue
        if row.get("status") != "scheduled" or row.get("status_completed") is True:
            skipped += 1
            continue
        event_id = str(row.get("source_event_id") or "")
        slug = str(row.get("competition_slug") or "")
        match_id = f"{slug}:{event_id}"
        home_id = str(row.get("home_team_id") or "")
        away_id = str(row.get("away_team_id") or "")
        if not event_id or not slug or not home_id or not away_id or home_id == away_id:
            raise ValueError("Scheduled ESPN target has incomplete event/team identity")
        if match_id in seen:
            raise ValueError(f"Duplicate ESPN target event ID: {match_id}")
        seen.add(match_id)
        kickoff = str(row.get("kickoff_utc") or "")
        retrieved = str(row.get("retrieved_at_utc") or "")
        kickoff_dt = _parse_utc(kickoff, "target kickoff_utc")
        retrieved_dt = _parse_utc(retrieved, "target retrieved_at_utc")
        if retrieved_dt >= kickoff_dt:
            raise ValueError(f"Target fixture {event_id} was retrieved at/after kickoff")
        normalized = {
            "match_id": match_id,
            "fixture_id": match_id,
            "source_id": SOURCE_ID,
            "source_record_id": event_id,
            "season_id": str(current_season_id),
            "competition_id": slug,
            "home_team_id": home_id,
            "away_team_id": away_id,
            "kickoff_utc": kickoff,
            "retrieved_at_utc": retrieved,
            "source_url": str(row.get("source_url") or ""),
        }
        if not normalized["source_url"]:
            raise ValueError(f"Target fixture {event_id} is missing source_url")
        normalized["record_hash"] = _canonical_sha256(normalized)
        targets.append(normalized)
    return targets, skipped


def build_espn_tactical_features(
    archive_dir: str | Path,
    fixture_report: dict[str, Any],
    *,
    current_season_id: str = "2026",
    previous_season_id: str = "2025",
    same_competition_only: bool = True,
) -> dict[str, Any]:
    inputs = load_espn_summary_archive(
        archive_dir,
        current_season_id=current_season_id,
        previous_season_id=previous_season_id,
    )
    targets, skipped_targets = normalize_target_fixtures(
        fixture_report, current_season_id=current_season_id
    )
    features = build_tactical_features(
        inputs["history_matches"],
        inputs["team_statistics"],
        inputs["shots"],
        inputs["events"],
        inputs["team_sheets"],
        targets,
        current_season_id=current_season_id,
        previous_season_id=previous_season_id,
        archive_sha256=inputs["archive_sha256"],
        same_competition_only=same_competition_only,
    )

    history_by_id = {row["match_id"]: row for row in inputs["history_matches"]}
    for feature in features:
        feature["feature_version"] = FEATURE_VERSION
        source = feature["source"]
        source["source_id"] = SOURCE_ID
        source["archive_sha256"] = inputs["archive_sha256"]
        source["team_statistics_layer_used"] = "boxscore.teams"
        source["event_layer_used"] = None
        source["shot_layer_used"] = None
        source["lineup_layer_used"] = None
        source["report_rows_preserved_not_merged"] = 0
        source["summary_rows_preserved_not_merged"] = 0
        source["commentary_rows_preserved_not_merged"] = 0
        source["lineage_note"] = (
            "ESPN/11footy overlap is exact on the sampled EPL metrics; upstream lineage "
            "may be shared and must not be counted as independent."
        )
        selected_ids = set(
            feature["home_team"]["history_match_ids"]
            + feature["away_team"]["history_match_ids"]
        )
        selected = [history_by_id[item] for item in selected_ids if item in history_by_id]
        latest_kickoff = max(
            (row["kickoff_utc"] for row in selected), default=None
        )
        latest_retrieval = max(
            (row["retrieved_at_utc"] for row in selected), default=None
        )
        feature["readiness"] = {
            "prediction_ready": False,
            "reason": (
                "Feature engineering output only. Caller must verify history completeness, "
                "freshness, metric coverage and target identity. ESPN summary does not provide "
                "tracked xG, shot locations, play-by-play or formation data."
            ),
            "current_season_data_last_played_kickoff_utc": latest_kickoff,
            "latest_selected_source_retrieval_utc": latest_retrieval,
            "missing_xg_and_tracked_shot_context": True,
            "missing_play_by_play_context": True,
            "missing_formation_context": True,
            "player_availability_integrated": False,
        }

    complete_history_count = sum(
        feature["home_team"]["history_complete"]
        and feature["away_team"]["history_complete"]
        for feature in features
    )
    return {
        "schema_version": "espn-tactical-feature-report-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_id": SOURCE_ID,
        "archive_sha256": inputs["archive_sha256"],
        "source_scope": inputs["scope_counts"],
        "target_fixture_count": len(targets),
        "skipped_target_fixture_count": skipped_targets,
        "feature_count": len(features),
        "complete_two_team_history_count": complete_history_count,
        "prediction_ready_count": 0,
        "prediction_ready": False,
        "features": features,
    }


def write_report(report: dict[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = (
        report["generated_at_utc"]
        .replace("-", "")
        .replace(":", "")
        .replace("T", "_")
        .replace("Z", "")
    )
    json_path = output / f"espn_tactical_features_{stamp}.json"
    md_path = output / f"espn_tactical_features_{stamp}.md"
    if json_path.exists() or md_path.exists():
        raise FileExistsError(f"Refusing to overwrite an existing ESPN feature report: {stamp}")
    json_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    lines = [
        "# ESPN pre-match tactical feature report",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Archive SHA-256: {report['archive_sha256']}",
        f"- Target fixtures: {report['target_fixture_count']}",
        f"- Features built: {report['feature_count']}",
        f"- Two-team complete last-10 histories: {report['complete_two_team_history_count']}",
        "- Prediction ready: false",
        "",
        "## Source scope",
        "",
    ]
    lines.extend(
        f"- {key}: {value}" for key, value in report["source_scope"].items()
    )
    lines.extend([
        "",
        "ESPN summary profiles do not include tracked xG, shot locations, play-by-play or formation data. "
        "Missing values remain missing; tactical compatibility is descriptive only.",
        "",
    ])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", required=True, type=Path)
    parser.add_argument("--fixture-report", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("diagnostics"))
    parser.add_argument("--current-season-id", default="2026")
    parser.add_argument("--previous-season-id", default="2025")
    parser.add_argument("--allow-cross-competition-history", action="store_true")
    args = parser.parse_args()
    fixture_report = json.loads(args.fixture_report.read_text(encoding="utf-8"))
    report = build_espn_tactical_features(
        args.archive_dir,
        fixture_report,
        current_season_id=args.current_season_id,
        previous_season_id=args.previous_season_id,
        same_competition_only=not args.allow_cross_competition_history,
    )
    write_report(report, args.output_dir)
    print(json.dumps({
        "archive_sha256": report["archive_sha256"],
        "target_fixture_count": report["target_fixture_count"],
        "feature_count": report["feature_count"],
        "complete_two_team_history_count": report["complete_two_team_history_count"],
        "prediction_ready": report["prediction_ready"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
