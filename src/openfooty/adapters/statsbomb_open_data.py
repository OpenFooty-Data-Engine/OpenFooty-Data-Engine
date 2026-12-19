"""Collect pinned StatsBomb Open Data matches and event-derived statistics.

StatsBomb Open Data is a historical, attribution-required snapshot. The adapter
does not use a mutable branch: every file is fetched from the pinned commit and
its SHA-256 is recorded. Canonical promotion remains a separate step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Iterable

from ..provider_fixture_contract import EXPORT_VERSION, clean, iso_now
from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "statsbomb"
REPOSITORY = "hudl/open-data"
RAW_BASE = "https://raw.githubusercontent.com/{repository}/{commit}/"
CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "statsbomb_open_data.json"
PARSER_VERSION = "statsbomb-open-data-fixture-export-v1"
USER_AGENT = "OpenFooty-Data-Engine/0.1 StatsBomb Open Data collector"
TIMEOUT_SECONDS = 45
DEFAULT_MAX_REQUESTS = 80
DEFAULT_MAX_MATCHES = 600
DEFAULT_MAX_EVENT_MATCHES = 20
ON_TARGET_OUTCOMES = {"Goal", "Saved", "Saved to Post"}


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_config(path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not a StatsBomb Open Data configuration")
    seasons = payload.get("seasons")
    if not isinstance(seasons, list) or not seasons:
        raise ValueError(f"{path} has no seasons")
    seen: set[tuple[int, int]] = set()
    for row in seasons:
        if not isinstance(row, dict):
            raise ValueError("StatsBomb season entry must be an object")
        for field in ("statsbomb_competition_id", "statsbomb_season_id", "competition_id", "season_id"):
            if row.get(field) in (None, ""):
                raise ValueError(f"StatsBomb season entry is missing {field}")
        key = (int(row["statsbomb_competition_id"]), int(row["statsbomb_season_id"]))
        if key in seen:
            raise ValueError(f"Duplicate StatsBomb season: {key}")
        seen.add(key)
    return payload


class Fetcher:
    def __init__(
        self,
        *,
        maximum: int,
        repository: str,
        commit: str,
        raw_dir: Path,
        opener: Callable[..., Any] = urllib.request.urlopen,
    ):
        self.maximum = maximum
        self.repository = repository
        self.commit = commit
        self.raw_dir = raw_dir
        self.opener = opener
        self.requests = 0
        self.responses: list[dict[str, Any]] = []

    def get_bytes(self, relative_path: str) -> tuple[bytes, str, str]:
        if self.requests >= self.maximum:
            raise RuntimeError(f"StatsBomb local request cap reached: {self.maximum}")
        self.requests += 1
        url = RAW_BASE.format(repository=self.repository, commit=self.commit) + relative_path
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        status_code = None
        body = b""
        try:
            with self.opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                body = response.read()
        except urllib.error.HTTPError as exc:
            status_code = exc.code
            body = exc.read()
            raise RuntimeError(f"StatsBomb returned HTTP {exc.code} for {relative_path}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"StatsBomb request failed for {relative_path}: {exc}") from exc
        if status_code != 200:
            raise RuntimeError(f"StatsBomb returned HTTP {status_code} for {relative_path}")
        raw_path = self.raw_dir / relative_path
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(body)
        retrieved_at = iso_now()
        self.responses.append({
            "path": relative_path,
            "url": url,
            "http_status": status_code,
            "retrieved_at_utc": retrieved_at,
            "body_bytes": len(body),
            "sha256": _sha256(body),
            "raw_file": str(raw_path),
        })
        return body, retrieved_at, url

    def get_json(self, relative_path: str) -> tuple[Any, str, str]:
        body, retrieved_at, url = self.get_bytes(relative_path)
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"StatsBomb returned invalid JSON for {relative_path}") from exc
        return payload, retrieved_at, url


def normalize_match(
    row: dict[str, Any],
    *,
    season: dict[str, Any],
    source_url: str,
    retrieved_at_utc: str,
    season_start_date: str,
    season_end_date: str,
) -> dict[str, Any]:
    match_date = clean(row.get("match_date"))
    if len(match_date) < 10:
        raise ValueError(f"StatsBomb match {row.get('match_id')} has no valid match_date")
    home = row.get("home_team") or {}
    away = row.get("away_team") or {}
    stadium = row.get("stadium") or {}
    stage = row.get("competition_stage") or {}
    home_score = row.get("home_score")
    away_score = row.get("away_score")
    status = "completed" if home_score is not None and away_score is not None else "scheduled"
    match_week = row.get("match_week")
    round_name = f"Matchday {match_week}" if match_week is not None else clean(stage.get("name"))
    return {
        "source_record_id": clean(row.get("match_id")),
        "competition_id": clean(season.get("competition_id")),
        "season_id": clean(season.get("season_id")),
        "competition_name": clean(season.get("competition_name")),
        "country": clean(season.get("country")),
        "competition_type": (
            "continental_cup"
            if "champions" in clean(season.get("competition_name")).casefold()
            else "domestic_league"
        ),
        "season_name": clean(season.get("season_name")),
        "season_start_date": season_start_date,
        "season_end_date": season_end_date,
        "kickoff_date": match_date[:10],
        "kickoff_time_local": clean(row.get("kick_off"))[:5],
        "kickoff_timezone": "",
        "home_team_id": clean(home.get("home_team_id")),
        "home_team": clean(home.get("home_team_name")),
        "away_team_id": clean(away.get("away_team_id")),
        "away_team": clean(away.get("away_team_name")),
        "status": status,
        "home_score": home_score,
        "away_score": away_score,
        "half_time_home_score": None,
        "half_time_away_score": None,
        "venue": clean(stadium.get("name")),
        "round": round_name,
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
    }


def event_statistics(
    events: Iterable[dict[str, Any]],
    *,
    match_id: str,
    source_url: str,
    retrieved_at_utc: str,
) -> list[dict[str, Any]]:
    counts: dict[str, dict[str, int]] = {}
    names: dict[str, str] = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        team = event.get("team") or {}
        team_id = clean(team.get("id"))
        if not team_id:
            continue
        names.setdefault(team_id, clean(team.get("name")))
        counter = counts.setdefault(team_id, {
            "shots": 0,
            "shots_on_target": 0,
            "passes": 0,
            "accurate_passes": 0,
            "interceptions": 0,
        })
        event_type = clean((event.get("type") or {}).get("name"))
        if event_type == "Shot":
            counter["shots"] += 1
            outcome = clean(((event.get("shot") or {}).get("outcome") or {}).get("name"))
            if outcome in ON_TARGET_OUTCOMES:
                counter["shots_on_target"] += 1
        elif event_type == "Pass":
            counter["passes"] += 1
            # StatsBomb omits pass.outcome on completed passes; any outcome is unsuccessful.
            if not (event.get("pass") or {}).get("outcome"):
                counter["accurate_passes"] += 1
        elif event_type == "Interception":
            counter["interceptions"] += 1
    rows: list[dict[str, Any]] = []
    for team_id, counter in counts.items():
        for metric, value in counter.items():
            rows.append({
                "source_record_id": match_id,
                "team_id": team_id,
                "team_name": names.get(team_id, ""),
                "statistic": metric,
                "value": str(value),
                "unit": "count",
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at_utc,
            })
    return rows


def collect(
    *,
    archive_dir: str | Path,
    export_path: str | Path,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    max_matches: int = DEFAULT_MAX_MATCHES,
    max_event_matches: int = DEFAULT_MAX_EVENT_MATCHES,
    opener: Callable[..., Any] = urllib.request.urlopen,
    config_path: str | Path = CONFIG_PATH,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "collection")
    config = _read_config(config_path)
    commit = clean(config.get("snapshot_commit"))
    if not commit:
        raise ValueError("StatsBomb snapshot_commit is required")
    archive = Path(archive_dir)
    raw_dir = archive / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    fetcher = Fetcher(
        maximum=max_requests,
        repository=REPOSITORY,
        commit=commit,
        raw_dir=raw_dir,
        opener=opener,
    )
    errors: list[dict[str, str]] = []
    observations: list[dict[str, Any]] = []
    statistics: list[dict[str, Any]] = []
    seasons_seen: list[dict[str, Any]] = []
    event_match_ids: list[str] = []

    for season in config["seasons"]:
        if len(observations) >= max_matches:
            break
        cid = int(season["statsbomb_competition_id"])
        sid = int(season["statsbomb_season_id"])
        try:
            matches, retrieved_at, matches_url = fetcher.get_json(f"data/matches/{cid}/{sid}.json")
            if not isinstance(matches, list):
                raise ValueError("matches file is not a list")
            normalized: list[dict[str, Any]] = []
            for row in matches:
                if not isinstance(row, dict):
                    continue
                normalized.append(normalize_match(
                    row,
                    season=season,
                    source_url=matches_url,
                    retrieved_at_utc=retrieved_at,
                    season_start_date="",
                    season_end_date="",
                ))
            dates = sorted(row["kickoff_date"] for row in normalized if row.get("kickoff_date"))
            for row in normalized:
                row["season_start_date"] = dates[0] if dates else ""
                row["season_end_date"] = dates[-1] if dates else ""
            remaining = max_matches - len(observations)
            observations.extend(normalized[:remaining])
            seasons_seen.append({
                "competition_id": season.get("competition_id"),
                "season_id": season.get("season_id"),
                "matches": len(normalized),
                "collected": min(len(normalized), remaining),
            })
        except Exception as exc:
            errors.append({"season_id": clean(season.get("season_id")), "error": str(exc)})
            continue

    for observation in observations:
        if len(event_match_ids) >= max_event_matches:
            break
        match_id = clean(observation.get("source_record_id"))
        if not match_id:
            continue
        try:
            events, retrieved_at, events_url = fetcher.get_json(f"data/events/{match_id}.json")
            if not isinstance(events, list):
                raise ValueError("events file is not a list")
            statistics.extend(event_statistics(
                events,
                match_id=match_id,
                source_url=events_url,
                retrieved_at_utc=retrieved_at,
            ))
            event_match_ids.append(match_id)
        except Exception as exc:
            errors.append({"match_id": match_id, "error": str(exc)})

    export = {
        "export_version": EXPORT_VERSION,
        "source_id": SOURCE_ID,
        "generated_at_utc": iso_now(),
        "parser_version": PARSER_VERSION,
        "snapshot_commit": commit,
        "create_missing_fixtures": True,
        "observations": observations,
        "statistics": statistics,
        "standings": [],
        "seasons": seasons_seen,
        "source_permission": source_permission_snapshot(SOURCE_ID),
    }
    export_file = Path(export_path)
    export_file.parent.mkdir(parents=True, exist_ok=True)
    export_file.write_text(json.dumps(export, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = {
        "source_id": SOURCE_ID,
        "status": "COMPLETED" if observations and not errors else "PARTIAL" if observations else "FAILED",
        "requests_attempted": fetcher.requests,
        "request_cap": max_requests,
        "fixture_observations": len(observations),
        "statistic_observations": len(statistics),
        "event_matches": len(event_match_ids),
        "seasons": seasons_seen,
        "errors": errors,
        "responses": fetcher.responses,
        "export": str(export_file),
        "export_sha256": _sha256(export_file.read_bytes()),
        "source_permission": source_permission_snapshot(SOURCE_ID),
        "attribution": "StatsBomb Open Data",
    }
    (archive / "collection_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", default="data/quarantine/statsbomb")
    parser.add_argument("--export-path", default="data/quarantine/statsbomb/statsbomb_fixture_export.json")
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    parser.add_argument("--max-matches", type=int, default=DEFAULT_MAX_MATCHES)
    parser.add_argument("--max-event-matches", type=int, default=DEFAULT_MAX_EVENT_MATCHES)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    args = parser.parse_args()
    report = collect(
        archive_dir=args.archive_dir,
        export_path=args.export_path,
        max_requests=args.max_requests,
        max_matches=args.max_matches,
        max_event_matches=args.max_event_matches,
        config_path=args.config,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("status") in {"COMPLETED", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
