from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openfooty.source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "statsbomb"
REPOSITORY = "hudl/open-data"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"
SOURCE_COMMIT = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
SOURCE_COMMIT_DATE = "2026-09-07T16:27:15Z"
GITHUB_TREE_URL = f"https://api.github.com/repos/{REPOSITORY}/git/trees/{SOURCE_COMMIT}?recursive=1"
RAW_BASE_URL = f"https://raw.githubusercontent.com/{REPOSITORY}/{SOURCE_COMMIT}/"
COMPETITIONS_FILE = "data/competitions.json"
COMPETITIONS_SIZE = 34887
COMPETITIONS_GIT_BLOB_SHA1 = "bd6defcc115c97094e12d07fea152da42e999151"
ATTRIBUTION_TEXT = "StatsBomb Open Data"
MEDIA_PACK_URL = "https://statsbomb.com/media-pack/"
TARGET_ALIASES = {
    "1 bundesliga": "Bundesliga",
    "fa women s super league": "Women's Super League",
    "major league soccer": "MLS",
    "europa league": "UEFA Europa League",
    "fifa world cup": "FIFA World Cup",
    "fifa u20 world cup": "FIFA U20 World Cup",
    "african cup of nations": "African Cup of Nations",
    "indian super league": "Indian Super League",
    "liga profesional": "Liga Profesional",
}
PROJECT_TARGETS = {
    "Premier League", "La Liga", "Bundesliga", "Ligue 1", "Serie A",
    "Champions League", "UEFA Europa League", "MLS", "NWSL",
    "Women's Super League", "Liga F", "Serie A Women", "FIFA World Cup",
    "Women's World Cup", "UEFA Euro", "UEFA Women's Euro", "Copa America",
    "African Cup of Nations", "Indian Super League", "Liga Profesional",
    "Copa del Rey",
}


class StatsBombAuditError(RuntimeError):
    """Safe failure for pinned public StatsBomb snapshot retrieval/validation."""


def git_blob_sha1_bytes(payload: bytes) -> str:
    header = f"blob {len(payload)}\0".encode("ascii")
    return hashlib.sha1(header + payload).hexdigest()


def normalize_competition_name(value: str | None) -> str | None:
    if not value:
        return None
    key = re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()
    mapped = TARGET_ALIASES.get(key, value)
    return mapped if mapped in PROJECT_TARGETS else None


def summarize_matches(
    competition_row: dict[str, Any],
    matches: list[dict[str, Any]],
    tree_paths: set[str],
) -> dict[str, Any]:
    match_ids = [str(row["match_id"]) for row in matches if row.get("match_id") is not None]
    event_count = sum(f"data/events/{match_id}.json" in tree_paths for match_id in match_ids)
    lineup_count = sum(f"data/lineups/{match_id}.json" in tree_paths for match_id in match_ids)
    three_sixty_count = sum(f"data/three-sixty/{match_id}.json" in tree_paths for match_id in match_ids)
    dates = sorted(row.get("match_date") for row in matches if isinstance(row.get("match_date"), str))
    home_ids = {
        str((row.get("home_team") or {}).get("home_team_id"))
        for row in matches if (row.get("home_team") or {}).get("home_team_id") is not None
    }
    away_ids = {
        str((row.get("away_team") or {}).get("away_team_id"))
        for row in matches if (row.get("away_team") or {}).get("away_team_id") is not None
    }
    duplicate_ids = sorted(key for key, count in Counter(match_ids).items() if count > 1)
    status_counts = Counter(str(row.get("match_status") or "UNKNOWN") for row in matches)
    status_360_counts = Counter(str(row.get("match_status_360") or "UNKNOWN") for row in matches)
    competition_name = competition_row.get("competition_name")
    return {
        "competition_id": competition_row.get("competition_id"),
        "season_id": competition_row.get("season_id"),
        "competition_name": competition_name,
        "competition_country": competition_row.get("country_name"),
        "competition_gender": competition_row.get("competition_gender"),
        "competition_youth": competition_row.get("competition_youth"),
        "season_name": competition_row.get("season_name"),
        "project_target_competition": normalize_competition_name(competition_name),
        "match_count": len(matches),
        "unique_match_ids": len(set(match_ids)),
        "duplicate_match_ids": duplicate_ids,
        "unique_team_ids": len(home_ids | away_ids),
        "match_date_min": dates[0] if dates else None,
        "match_date_max": dates[-1] if dates else None,
        "kick_off_values_present": sum(bool(row.get("kick_off")) for row in matches),
        "kickoff_timezone_status": "UNVERIFIED_SOURCE_CLOCK_NOT_CONVERTED_TO_UTC",
        "event_files_present": event_count,
        "lineup_files_present": lineup_count,
        "three_sixty_files_present": three_sixty_count,
        "event_file_coverage_ratio": round(event_count / len(matches), 4) if matches else None,
        "lineup_file_coverage_ratio": round(lineup_count / len(matches), 4) if matches else None,
        "three_sixty_file_coverage_ratio": round(three_sixty_count / len(matches), 4) if matches else None,
        "match_status_counts": dict(sorted(status_counts.items())),
        "match_status_360_counts": dict(sorted(status_360_counts.items())),
        "match_updated": competition_row.get("match_updated"),
        "match_available": competition_row.get("match_available"),
        "match_updated_360": competition_row.get("match_updated_360"),
        "match_available_360": competition_row.get("match_available_360"),
    }


def _timestamp_seconds(value: object) -> float | None:
    if not isinstance(value, str):
        return None
    parts = value.split(":")
    if len(parts) != 3:
        return None
    try:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except (TypeError, ValueError):
        return None


def summarize_events(events: list[dict[str, Any]], match_id: str, file_meta: dict[str, Any]) -> dict[str, Any]:
    event_ids = [str(row["id"]) for row in events if row.get("id") is not None]
    indexes = [row.get("index") for row in events if row.get("index") is not None]
    types = Counter(str((row.get("type") or {}).get("name") or "UNKNOWN") for row in events)
    shots = [row for row in events if (row.get("type") or {}).get("name") == "Shot"]
    shots_with_xg = [
        row for row in shots
        if isinstance(row.get("shot"), dict) and row["shot"].get("statsbomb_xg") is not None
    ]
    locations = [row.get("location") for row in events if isinstance(row.get("location"), list) and len(row["location"]) >= 2]
    out_of_bounds = sum(
        not (0 <= location[0] <= 120 and 0 <= location[1] <= 80)
        for location in locations
    )
    last_by_period: dict[object, float] = {}
    non_monotonic = 0
    for row in events:
        period = row.get("period")
        seconds = _timestamp_seconds(row.get("timestamp"))
        if seconds is None:
            continue
        if period in last_by_period and seconds < last_by_period[period]:
            non_monotonic += 1
        last_by_period[period] = seconds
    return {
        "match_id": str(match_id),
        "event_count": len(events),
        "unique_event_ids": len(set(event_ids)),
        "duplicate_event_ids": len(event_ids) - len(set(event_ids)),
        "unique_indexes": len(set(indexes)),
        "duplicate_indexes": len(indexes) - len(set(indexes)),
        "event_type_counts": dict(sorted(types.items())),
        "shot_events": len(shots),
        "shots_with_xg": len(shots_with_xg),
        "shot_xg_sum": round(sum(float(row["shot"]["statsbomb_xg"]) for row in shots_with_xg), 5),
        "pressure_events": types.get("Pressure", 0),
        "pass_events": types.get("Pass", 0),
        "carry_events": types.get("Carry", 0),
        "duel_events": types.get("Duel", 0),
        "interception_events": types.get("Interception", 0),
        "block_events": types.get("Block", 0),
        "ball_recovery_events": types.get("Ball Recovery", 0),
        "dribble_events": types.get("Dribble", 0),
        "events_without_player": sum(not row.get("player") for row in events),
        "events_without_team": sum(not row.get("team") for row in events),
        "events_with_location": len(locations),
        "out_of_bounds_locations": out_of_bounds,
        "non_monotonic_event_times_within_period": non_monotonic,
        "top_level_event_fields": sorted({key for row in events for key in row}),
        "file_integrity": file_meta,
    }


def summarize_lineups(lineups: list[dict[str, Any]], match_id: str, file_meta: dict[str, Any]) -> dict[str, Any]:
    players = [player for team in lineups for player in (team.get("lineup") or [])]
    return {
        "match_id": str(match_id),
        "team_count": len(lineups),
        "player_count": len(players),
        "position_entries": sum(len(player.get("positions") or []) for player in players),
        "card_entries": sum(len(player.get("cards") or []) for player in players),
        "file_integrity": file_meta,
    }


def summarize_three_sixty(payload: Any, match_id: str, file_meta: dict[str, Any]) -> dict[str, Any]:
    frames = payload if isinstance(payload, list) else []
    player_counts = [
        len(row.get("freeze_frame") or [])
        for row in frames if isinstance(row, dict)
    ]
    return {
        "match_id": str(match_id),
        "frame_count": len(frames),
        "average_players_per_frame": round(sum(player_counts) / len(player_counts), 2) if player_counts else None,
        "min_players_per_frame": min(player_counts) if player_counts else None,
        "max_players_per_frame": max(player_counts) if player_counts else None,
        "file_integrity": file_meta,
    }


class StatsBombOpenDataAuditor:
    def __init__(
        self,
        *,
        fetcher: Callable[[str], bytes] | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        source_controls_path: Path | None = None,
        request_gap_seconds: float = 0.1,
    ):
        self.fetcher = fetcher or self._fetch_bytes
        self.sleep_fn = sleep_fn
        self.source_controls_path = source_controls_path
        self.request_gap_seconds = request_gap_seconds
        self.file_manifest: dict[str, dict[str, Any]] = {}
        self.tree: dict[str, dict[str, Any]] = {}
        self._last_fetch_at: float | None = None

    def _require(self, operation: str) -> None:
        if self.source_controls_path is None:
            require_source_operation(SOURCE_ID, operation)
        else:
            require_source_operation(SOURCE_ID, operation, path=self.source_controls_path)

    @staticmethod
    def _fetch_bytes(url: str) -> bytes:
        request = Request(
            url,
            headers={
                "User-Agent": "OpenFooty-Data-Engine/1.0 (StatsBomb public-data audit)",
                "Accept": "application/json, application/vnd.github+json",
            },
        )
        try:
            with urlopen(request, timeout=90) as response:
                if response.status != 200:
                    raise StatsBombAuditError(f"StatsBomb source returned HTTP {response.status}.")
                return response.read()
        except HTTPError as exc:
            raise StatsBombAuditError(f"StatsBomb source returned HTTP {exc.code}; no automatic retry.") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise StatsBombAuditError("StatsBomb public repository request failed or timed out; no automatic retry.") from exc

    def _fetch(self, url: str) -> bytes:
        self._require("download")
        if self._last_fetch_at is not None and self.request_gap_seconds > 0:
            self.sleep_fn(self.request_gap_seconds)
        self._last_fetch_at = time.monotonic()
        return self.fetcher(url)

    def _fetch_verified(self, path: str) -> bytes:
        entry = self.tree.get(path)
        if entry is None:
            raise FileNotFoundError(f"StatsBomb repository tree does not contain {path}")
        payload = self._fetch(RAW_BASE_URL + path)
        expected_size = entry.get("size")
        if expected_size is not None and len(payload) != expected_size:
            raise StatsBombAuditError(f"{path} size mismatch: expected {expected_size}, got {len(payload)}")
        blob_sha = git_blob_sha1_bytes(payload)
        if blob_sha != entry.get("sha"):
            raise StatsBombAuditError(f"{path} Git blob SHA-1 mismatch.")
        metadata = {
            "size_bytes": len(payload),
            "git_blob_sha1": blob_sha,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "url": RAW_BASE_URL + path,
        }
        self.file_manifest[path] = metadata
        return payload

    def _load_tree(self) -> None:
        self._require("technical_evaluation")
        payload = json.loads(self._fetch(GITHUB_TREE_URL).decode("utf-8"))
        if payload.get("truncated"):
            raise StatsBombAuditError("GitHub recursive tree response was truncated; refusing partial inventory.")
        self.tree = {
            row["path"]: row
            for row in payload.get("tree", [])
            if row.get("type") == "blob"
        }

    def run(self, output_dir: Path) -> dict[str, Any]:
        self._require("download")
        self._load_tree()
        competitions_bytes = self._fetch_verified(COMPETITIONS_FILE)
        if len(competitions_bytes) != COMPETITIONS_SIZE:
            raise StatsBombAuditError("Pinned competitions.json size does not match the expected snapshot.")
        if self.file_manifest[COMPETITIONS_FILE]["git_blob_sha1"] != COMPETITIONS_GIT_BLOB_SHA1:
            raise StatsBombAuditError("Pinned competitions.json Git blob SHA-1 does not match the expected snapshot.")
        competition_rows = json.loads(competitions_bytes.decode("utf-8"))
        if not isinstance(competition_rows, list):
            raise StatsBombAuditError("StatsBomb competitions.json has an unexpected schema.")

        tree_paths = set(self.tree)
        season_summaries = []
        match_cache: dict[tuple[int, int], list[dict[str, Any]]] = {}
        for competition in competition_rows:
            comp_id = int(competition["competition_id"])
            season_id = int(competition["season_id"])
            path = f"data/matches/{comp_id}/{season_id}.json"
            if path not in self.tree:
                season_summaries.append({
                    "competition_id": comp_id,
                    "season_id": season_id,
                    "competition_name": competition.get("competition_name"),
                    "season_name": competition.get("season_name"),
                    "match_file_status": "MISSING_FROM_REPOSITORY_TREE",
                    "match_count": 0,
                })
                continue
            match_rows = json.loads(self._fetch_verified(path).decode("utf-8"))
            if not isinstance(match_rows, list):
                raise StatsBombAuditError(f"{path} has an unexpected schema.")
            match_cache[(comp_id, season_id)] = match_rows
            summary = summarize_matches(competition, match_rows, tree_paths)
            summary["match_file_path"] = path
            summary["match_file_integrity"] = self.file_manifest[path]
            summary["match_file_status"] = "VERIFIED"
            season_summaries.append(summary)

        latest_by_competition: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
        for row in competition_rows:
            name = row.get("competition_name") or "UNKNOWN"
            comp_id, season_id = int(row["competition_id"]), int(row["season_id"])
            matches = match_cache.get((comp_id, season_id))
            if matches is None:
                continue
            existing = latest_by_competition.get(name)
            year = max([int(value) for value in re.findall(r"\d{4}", str(row.get("season_name") or ""))] or [0])
            existing_year = max([int(value) for value in re.findall(r"\d{4}", str(existing[0].get("season_name") or ""))] or [0]) if existing else -1
            if existing is None or year >= existing_year:
                latest_by_competition[name] = (row, matches)

        sampled_events = []
        sample_match_for_lineup = None
        sample_match_for_360 = None
        for competition_name, (competition, matches) in sorted(latest_by_competition.items()):
            candidates = [
                match for match in matches
                if match.get("match_id") is not None
                and f"data/events/{match['match_id']}.json" in tree_paths
            ]
            if not candidates:
                sampled_events.append({
                    "competition_name": competition_name,
                    "season_name": competition.get("season_name"),
                    "status": "NO_EVENT_FILE_FOR_LATEST_SEASON",
                })
                continue
            selected = max(candidates, key=lambda row: (str(row.get("match_date") or ""), int(row.get("match_id") or 0)))
            match_id = str(selected["match_id"])
            event_path = f"data/events/{match_id}.json"
            event_payload = json.loads(self._fetch_verified(event_path).decode("utf-8"))
            if not isinstance(event_payload, list):
                raise StatsBombAuditError(f"{event_path} has an unexpected event schema.")
            event_summary = summarize_events(event_payload, match_id, self.file_manifest[event_path])
            event_summary.update({
                "competition_name": competition_name,
                "season_name": competition.get("season_name"),
                "match_date": selected.get("match_date"),
                "home_team": (selected.get("home_team") or {}).get("home_team_name"),
                "away_team": (selected.get("away_team") or {}).get("away_team_name"),
                "score": [selected.get("home_score"), selected.get("away_score")],
            })
            sampled_events.append(event_summary)
            if sample_match_for_lineup is None and f"data/lineups/{match_id}.json" in tree_paths:
                sample_match_for_lineup = match_id
            if sample_match_for_360 is None and f"data/three-sixty/{match_id}.json" in tree_paths:
                sample_match_for_360 = match_id

        sampled_lineup = None
        if sample_match_for_lineup:
            path = f"data/lineups/{sample_match_for_lineup}.json"
            payload = json.loads(self._fetch_verified(path).decode("utf-8"))
            if isinstance(payload, list):
                sampled_lineup = summarize_lineups(payload, sample_match_for_lineup, self.file_manifest[path])

        sampled_360 = None
        if sample_match_for_360:
            path = f"data/three-sixty/{sample_match_for_360}.json"
            payload = json.loads(self._fetch_verified(path).decode("utf-8"))
            sampled_360 = summarize_three_sixty(payload, sample_match_for_360, self.file_manifest[path])

        total_matches = sum(row.get("match_count", 0) for row in season_summaries)
        total_event_files = sum(row.get("event_files_present", 0) for row in season_summaries)
        total_lineup_files = sum(row.get("lineup_files_present", 0) for row in season_summaries)
        total_360_files = sum(row.get("three_sixty_files_present", 0) for row in season_summaries)
        target_competitions = sorted({
            row["project_target_competition"]
            for row in season_summaries if row.get("project_target_competition")
        })
        report = {
            "report_version": "statsbomb-open-data-pinned-audit-v1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source_id": SOURCE_ID,
            "source_repository": REPOSITORY_URL,
            "source_commit": SOURCE_COMMIT,
            "source_commit_date": SOURCE_COMMIT_DATE,
            "attribution": {
                "source_name": ATTRIBUTION_TEXT,
                "media_pack_url": MEDIA_PACK_URL,
                "readme_instruction": "When publishing, sharing or distributing research/analysis/insights based on this data, state StatsBomb as the source and use its logo from the Media Pack.",
            },
            "source_control": source_permission_snapshot(SOURCE_ID),
            "summary": {
                "competition_season_rows": len(competition_rows),
                "unique_competitions": len({row.get("competition_name") for row in competition_rows}),
                "match_count": total_matches,
                "event_files_present": total_event_files,
                "lineup_files_present": total_lineup_files,
                "three_sixty_files_present": total_360_files,
                "target_competitions_covered": target_competitions,
                "sampled_event_competitions": sum(row.get("event_count") is not None for row in sampled_events),
                "verified_source_files": len(self.file_manifest),
            },
            "freshness": {
                "status": "HISTORICAL_ONLY_NO_CURRENT_2026_27_LEAGUE_FIXTURE_FEED",
                "kickoff_timezone_status": "SOURCE_CLOCK_NOT_VERIFIED_AS_UTC",
            },
            "decision": "HISTORICAL_TACTICAL_RESEARCH_ONLY_NO_CANONICAL_INGESTION_OR_MODEL_INPUTS",
            "coverage_counted": False,
            "canonical_ingestion": False,
            "training_use": False,
            "prediction_use": False,
            "competition_seasons": season_summaries,
            "sampled_events": sampled_events,
            "sampled_lineup": sampled_lineup,
            "sampled_three_sixty": sampled_360,
            "source_files": self.file_manifest,
        }
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "statsbomb_open_data_audit.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (output_dir / "statsbomb_open_data_audit.md").write_text(
            render_markdown(report), encoding="utf-8"
        )
        return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# StatsBomb Open Data pinned inventory audit",
        "",
        f"- Repository: {report['source_repository']}",
        f"- Commit: {report['source_commit']} ({report['source_commit_date']})",
        f"- Generated: {report['generated_at_utc']}",
        f"- Decision: {report['decision']}",
        f"- Attribution: {report['attribution']['source_name']} — [Media Pack]({report['attribution']['media_pack_url']})",
        "",
        "## Coverage summary",
        "",
        "| Measure | Count |",
        "|---|---:|",
    ]
    for key, value in summary.items():
        if isinstance(value, int):
            lines.append(f"| {key} | {value} |")
    lines.extend([
        "",
        "## Competition-season coverage",
        "",
        "| Competition | Season | Matches | Event files | Lineups | 360 | Date range |",
        "|---|---|---:|---:|---:|---:|---|",
    ])
    for row in report["competition_seasons"]:
        lines.append(
            f"| {row.get('competition_name')} | {row.get('season_name')} | {row.get('match_count', 0)} | "
            f"{row.get('event_files_present', 0)} | {row.get('lineup_files_present', 0)} | "
            f"{row.get('three_sixty_files_present', 0)} | {row.get('match_date_min')} – {row.get('match_date_max')} |"
        )
    lines.extend(["", "## Event schema samples", ""])
    for row in report["sampled_events"]:
        if row.get("event_count") is None:
            lines.append(f"- {row.get('competition_name')}: {row.get('status')}")
            continue
        lines.append(
            f"- {row.get('competition_name')} {row.get('season_name')}: match {row.get('match_id')} "
            f"({row.get('home_team')} vs {row.get('away_team')}, {row.get('match_date')}), "
            f"{row.get('event_count')} events, {row.get('shot_events')} shots, "
            f"{row.get('shots_with_xg')} shots with xG, {row.get('pressure_events')} pressure events"
        )
    lines.extend([
        "",
        "## Quality and usage boundaries",
        "",
        "- Match date and kick-off clock values are retained as source fields; timezone is not inferred.",
        "- Event, lineup and 360 files are integrity-checked against the pinned GitHub tree and locally hashed.",
        "- This is historical and selectively covered data, not a current fixture feed.",
        "- Coverage is not credited and no canonical ingestion, training or prediction use is enabled.",
        "- Preserve StatsBomb attribution and the Media Pack logo instruction when publishing/sharing research.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Audit pinned StatsBomb Open Data competition, match and event coverage.")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/statsbomb"))
    parser.add_argument("--source-controls", type=Path, default=None)
    args = parser.parse_args()
    try:
        auditor = StatsBombOpenDataAuditor(source_controls_path=args.source_controls)
        report = auditor.run(args.output_dir)
    except Exception as exc:  # noqa: BLE001
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "run_status.json").write_text(
            json.dumps({"status": "FAILED", "source_id": SOURCE_ID, "error_type": type(exc).__name__, "error": str(exc)}, indent=2) + "\n",
            encoding="utf-8",
        )
        raise
    (args.output_dir / "run_status.json").write_text(
        json.dumps({"status": "SUCCESS", "source_id": SOURCE_ID, "summary": report["summary"]}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
