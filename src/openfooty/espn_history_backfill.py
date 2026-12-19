"""Bounded ESPN historical fixture and summary backfill for completed matches.

The scoreboard is read from an immutable local cache when present. Summary
responses are appended to the existing private ESPN team-summary archive. This
module never writes canonical fixtures, results or statistics.
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.request import Request, urlopen

from .adapters.espn import _status, _utc_timestamp, normalize_event
from .adapters.espn_summaries import (
    apply_observation,
    build_observation,
    fetch_summary,
    load_archive_index,
    rebuild_metric_coverage,
)
from .source_control import require_source_operation
from .team_aliases import TeamAliasIndex

SOURCE_ID = "espn"
API_ROOT = "https://site.api.espn.com/apis/site/v2/sports/soccer"
USER_AGENT = "OpenFooty-Data-Engine/0.1 ESPN historical backfill"
TIMEOUT_SECONDS = 45
BACKFILL_LEAGUES = {
    "eng.1": ("eng-pl", "Premier League"),
    "esp.1": ("es-laliga", "La Liga"),
    "ita.1": ("it-serie-a", "Serie A"),
    "eng.2": ("eng-championship", "EFL Championship"),
    "ned.1": ("nl-eredivisie", "Eredivisie"),
    "ger.1": ("de-bundesliga", "Bundesliga"),
    "fra.1": ("fr-ligue-1", "Ligue 1"),
    "por.1": ("pt-primeira-liga", "Primeira Liga"),
    "esp.2": ("esp-segunda-division", "Spanish Segunda División"),
    "ita.2": ("it-serie-b", "Italian Serie B"),
    "uefa.champions": ("uefa-champions-league", "UEFA Champions League"),
}
SEASON_YEARS = (2025, 2026)


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _season_label(year: int) -> str:
    return f"{year}-{str(year + 1)[-2:]}"


def fetch_scoreboard_raw(
    league_slug: str,
    season_year: int,
    *,
    opener: Callable[..., Any] = urlopen,
) -> tuple[dict[str, Any], bytes, str]:
    url = f"{API_ROOT}/{league_slug}/scoreboard?dates={season_year}&limit=1000"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    with opener(request, timeout=TIMEOUT_SECONDS) as response:
        status_code = getattr(response, "status", None) or response.getcode()
        if status_code != 200:
            raise RuntimeError(f"ESPN returned HTTP {status_code} for {url}")
        raw = response.read()
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ValueError(f"ESPN returned an invalid scoreboard payload for {url}")
    return payload, raw, _now()


def cache_scoreboards(
    cache_dir: str | Path,
    *,
    season_years: Iterable[int] = SEASON_YEARS,
    league_slugs: Iterable[str] = BACKFILL_LEAGUES,
    opener: Callable[..., Any] = urlopen,
    sleeper: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    root = Path(cache_dir)
    root.mkdir(parents=True, exist_ok=True)
    records = []
    for year in season_years:
        for slug in league_slugs:
            path = root / f"scoreboard_{year}_{slug.replace('.', '_')}.json"
            if path.is_file():
                raw = path.read_bytes()
                payload = json.loads(raw)
                retrieved_at = datetime.fromtimestamp(
                    path.stat().st_mtime, tz=timezone.utc
                ).isoformat().replace("+00:00", "Z")
                source = "cache"
            else:
                payload, raw, retrieved_at = fetch_scoreboard_raw(slug, year, opener=opener)
                path.write_bytes(raw)
                source = "network"
                sleeper(0.2)
            records.append({
                "season_year": year,
                "league_slug": slug,
                "path": path.as_posix(),
                "sha256": _sha256(raw),
                "event_count": len(payload.get("events") or []),
                "retrieved_at_utc": retrieved_at,
                "source": source,
            })
    report = {
        "schema_version": 1,
        "report_type": "espn_historical_scoreboard_cache",
        "generated_at_utc": _now(),
        "records": records,
        "request_count": sum(record["source"] == "network" for record in records),
        "total_event_count": sum(record["event_count"] for record in records),
    }
    (root / "scoreboard_manifest.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def load_cached_events(cache_dir: str | Path) -> list[dict[str, Any]]:
    root = Path(cache_dir)
    events = []
    for path in sorted(root.glob("scoreboard_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        parts = path.stem.split("_", 2)
        league_slug = parts[2].replace("_", ".") if len(parts) == 3 else ""
        for event in payload.get("events") or []:
            events.append({
                "event": {**event, "_league_slug": league_slug},
                "cache_path": path.as_posix(),
                "cache_sha256": _sha256(path.read_bytes()),
                "cache_retrieved_at_utc": datetime.fromtimestamp(
                    path.stat().st_mtime, tz=timezone.utc
                ).isoformat().replace("+00:00", "Z"),
            })
    return events


def normalize_backfill_event(
    event: Mapping[str, Any], *, league_slug: str, retrieved_at_utc: str
) -> dict[str, Any]:
    row = normalize_event(
        dict(event),
        league_slug=league_slug,
        retrieved_at_utc=retrieved_at_utc,
        leagues={slug: name for slug, (_, name) in BACKFILL_LEAGUES.items()},
    )
    year = int(row["season"])
    return {
        **row,
        "season_year": year,
        "season_label": _season_label(year),
    }


def _within_one_day(left: str, right: str) -> bool:
    try:
        return abs((date.fromisoformat(left) - date.fromisoformat(right)).days) <= 1
    except ValueError:
        return False


def match_event_to_fixture(
    event: Mapping[str, Any],
    *,
    fixtures: Iterable[Mapping[str, str]],
    aliases: TeamAliasIndex,
    competition_id: str,
) -> tuple[dict[str, str] | None, str]:
    home, home_basis = aliases.resolve(event["home_team"], competition_id=competition_id)
    away, away_basis = aliases.resolve(event["away_team"], competition_id=competition_id)
    if not home or not away:
        return None, f"IDENTITY_UNRESOLVED:{home_basis}:{away_basis}"
    season_id = f"{competition_id}:{event['season_label']}"
    home_ids = aliases.source_ids(home)
    away_ids = aliases.source_ids(away)
    candidates = [
        dict(fixture)
        for fixture in fixtures
        if str(fixture.get("competition_id")) == competition_id
        and str(fixture.get("season_id")) == season_id
        and _within_one_day(str(fixture.get("kickoff_date")), str(event["kickoff_utc"])[:10])
        and str(fixture.get("home_team_id")) in home_ids
        and str(fixture.get("away_team_id")) in away_ids
    ]
    if len(candidates) == 1:
        basis = "exact" if home_basis.startswith("exact") and away_basis.startswith("exact") else "alias"
        return candidates[0], f"FIXTURE_MATCHED:{basis}"
    if candidates:
        return None, "FIXTURE_AMBIGUOUS"
    return None, "NO_CANONICAL_FIXTURE"


def build_backfill_candidates(
    cached_events: Iterable[Mapping[str, Any]],
    *,
    fixtures: Iterable[Mapping[str, str]],
    aliases: TeamAliasIndex,
    season_years: Iterable[int] = SEASON_YEARS,
) -> dict[str, Any]:
    years = {int(year) for year in season_years}
    rows = []
    reason_counts: Counter[str] = Counter()
    for cached in cached_events:
        event = cached["event"]
        league_slug = str(event.get("_league_slug") or "")
        if not league_slug:
            league_slug = next(
                (
                    slug for slug in BACKFILL_LEAGUES
                    if f"scoreboard_" in str(cached["cache_path"])
                    and str(cached["cache_path"]).endswith(f"_{slug.replace('.', '_')}.json")
                ),
                "",
            )
        if league_slug not in BACKFILL_LEAGUES:
            continue
        competition_id, _ = BACKFILL_LEAGUES[league_slug]
        normalized = normalize_backfill_event(
            event,
            league_slug=league_slug,
            retrieved_at_utc=str(cached["cache_retrieved_at_utc"]),
        )
        if normalized["season_year"] not in years:
            continue
        if normalized["status"] != "completed" or normalized.get("status_completed") is not True:
            continue
        fixture, reason = match_event_to_fixture(
            normalized,
            fixtures=fixtures,
            aliases=aliases,
            competition_id=competition_id,
        )
        reason_counts[reason] += 1
        if fixture is None:
            continue
        rows.append({
            **normalized,
            "canonical_fixture_id": fixture["fixture_id"],
            "canonical_competition_id": competition_id,
            "canonical_home_team_id": fixture["home_team_id"],
            "canonical_away_team_id": fixture["away_team_id"],
            "match_reason": reason,
            "cache_path": cached["cache_path"],
            "cache_sha256": cached["cache_sha256"],
        })
    rows.sort(key=lambda item: (item["kickoff_utc"], item["competition_slug"], item["source_event_id"]))
    return {
        "schema_version": 1,
        "report_type": "espn_historical_backfill_candidates",
        "generated_at_utc": _now(),
        "season_years": sorted(years),
        "candidate_count": len(rows),
        "reason_counts": dict(sorted(reason_counts.items())),
        "candidates": rows,
    }


def collect_candidate_summaries(
    candidates: Iterable[Mapping[str, Any]],
    archive_dir: str | Path,
    *,
    output_dir: str | Path = "diagnostics",
    max_requests: int = 500,
    fetcher: Callable[[dict[str, Any]], tuple[dict[str, Any], bytes, str]] = fetch_summary,
    now: datetime | None = None,
) -> dict[str, Any]:
    if max_requests < 1:
        raise ValueError("max_requests must be positive")
    require_source_operation(SOURCE_ID, "quarantine_collection")
    archive = Path(archive_dir)
    archive.mkdir(parents=True, exist_ok=True)
    index = load_archive_index(archive)
    selected = list(candidates)[:max_requests]
    counts: Counter[str] = Counter()
    errors = []
    for candidate in selected:
        fixture = {
            "source_event_id": candidate["source_event_id"],
            "competition_slug": candidate["competition_slug"],
            "season_year": candidate["season_year"],
            "season_label": candidate["season_label"],
            "kickoff_utc": candidate["kickoff_utc"],
            "home_team_id": candidate["home_team_id"],
            "home_team": candidate["home_team"],
            "away_team_id": candidate["away_team_id"],
            "away_team": candidate["away_team"],
            "home_score": candidate.get("home_score"),
            "away_score": candidate.get("away_score"),
            "fixture_retrieved_at_utc": candidate["retrieved_at_utc"],
            "fixture_source_url": candidate["source_url"],
        }
        key = f"{fixture['season_label']}/{fixture['competition_slug']}/{fixture['source_event_id']}"
        if key in index["observations"]:
            counts["already_archived"] += 1
            continue
        try:
            summary, raw, retrieved_at = fetcher(fixture)
            observation = build_observation(fixture, summary, raw, retrieved_at)
            outcome = apply_observation(archive, index, fixture, observation)
            counts[outcome] += 1
        except Exception as error:  # noqa: BLE001 - reported per event
            errors.append(
                f"{fixture['competition_slug']} {fixture['source_event_id']}: "
                f"{type(error).__name__}: {error}"
            )
            counts["failed"] += 1
    index["metric_coverage_by_competition"] = rebuild_metric_coverage(archive, index)
    index["updated_at_utc"] = (now or datetime.now(timezone.utc)).isoformat().replace("+00:00", "Z")
    (archive / "archive_index.json").write_text(
        json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    report = {
        "schema_version": 1,
        "report_type": "espn_historical_summary_backfill",
        "generated_at_utc": _now(),
        "status": "OBSERVED" if counts["new"] + counts["revision"] else "NO_STATISTICS",
        "candidate_count": len(selected),
        "requests_attempted": len(selected) - counts["already_archived"],
        "counts": dict(sorted(counts.items())),
        "archive_observation_count": len(index["observations"]),
        "errors": errors,
        "metric_coverage_by_competition": index["metric_coverage_by_competition"],
    }
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = report["generated_at_utc"][:10]
    (output / f"espn_historical_summary_backfill_{stamp}.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report
