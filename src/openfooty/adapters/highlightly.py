"""Bounded Highlightly match-data collector for quarantine ingestion.

Collects fixture/result observations plus match statistics, lineups and
standings for the configured target competitions. The collector never writes
canonical data. It stores normalized records, request provenance and raw
response hashes so a separate, fail-closed ingestion step can reconcile them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .. import source_control
from ..free_tier_provider_qualification import (
    load_target_definitions,
    normalize_fixture,
    target_for_competition,
)
from ..provider_policy import require_collection_allowed

SOURCE_ID = "highlightly"
BASE_URL = "https://soccer.highlightly.net"
PARSER_VERSION = "highlightly-quarantine-v1"
MAX_REQUESTS = 45
MAX_MATCHES = 12
MAX_STANDINGS = 5
MAX_COMPETITIONS = 20
DEFAULT_COMPETITIONS_PER_RUN = 5
REQUEST_GAP_SECONDS = 1.0
TIMEOUT_SECONDS = 30
USER_AGENT = "OpenFooty-Data-Engine/0.1 Highlightly quarantine collector"
COMPLETED_STATUSES = {"finished", "completed", "full time", "ft", "final"}
# Verified against Highlightly match payloads. A missing ID falls back to a
# league-name query, which costs the same one request per competition.
HIGHLIGHTLY_LEAGUE_IDS = {
    "eng-premier-league": "33973",
    "eng-championship": "34824",
    "esp-la-liga": "119924",
    "esp-segunda-division": "120775",
    "de-bundesliga": "67162",
    "de-2-bundesliga": "68013",
    "it-serie-a": "115669",
    "it-serie-b": "116520",
    "fr-ligue-1": "52695",
    "fr-ligue-2": "53546",
    "nl-eredivisie": "75672",
    "pt-primeira-liga": "80778",
    "sco-premiership": "153113",
}


class HighlightlyCollectionError(RuntimeError):
    """A bounded Highlightly collection could not complete safely."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _json_write(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _clean(value: Any) -> str:
    return str(value or "").strip()


def name_key(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())


def statistic_key(value: Any) -> str:
    text = name_key(value).replace(" ", "_")
    return text or "unknown_statistic"


def _numeric(value: Any) -> tuple[str, str]:
    raw = _clean(value)
    if not raw:
        return "", ""
    unit = "%" if raw.endswith("%") else ""
    candidate = raw[:-1].strip() if unit else raw
    candidate = candidate.replace(",", "")
    try:
        number = float(candidate)
    except ValueError:
        return raw, unit
    if number.is_integer():
        return str(int(number)), unit
    return f"{number:.6f}".rstrip("0").rstrip("."), unit


def _parse_score(value: Any) -> tuple[str, str]:
    text = _clean(value)
    match = re.match(r"^\s*(\d+)\s*[-:]\s*(\d+)\s*$", text)
    if not match:
        return "", ""
    return match.group(1), match.group(2)


def _status_text(row: dict[str, Any]) -> str:
    state = row.get("state")
    if isinstance(state, dict):
        return _clean(state.get("description"))
    return _clean(state)


def _is_completed(row: dict[str, Any]) -> bool:
    return name_key(_status_text(row)) in {name_key(item) for item in COMPLETED_STATUSES}


def load_target_competition_ids(path: str | Path | None = None) -> dict[str, str]:
    target_path = Path(path) if path is not None else (
        Path(__file__).resolve().parents[3] / "config" / "target_competitions.toml"
    )
    payload = tomllib.loads(target_path.read_text(encoding="utf-8"))
    return {
        name_key(item.get("name")): _clean(item.get("competition_id"))
        for item in payload.get("competitions", [])
        if _clean(item.get("name")) and _clean(item.get("competition_id"))
    }


def target_competition_id(row: dict[str, Any], targets: list[dict[str, Any]], ids: dict[str, str]) -> str:
    league = row.get("league") if isinstance(row.get("league"), dict) else {}
    country = row.get("country") if isinstance(row.get("country"), dict) else {}
    target_name = target_for_competition(
        league.get("name"),
        targets,
        country=country.get("name"),
        provider="highlightly",
        provider_competition_id=league.get("id"),
    )
    return ids.get(name_key(target_name), "") if target_name else ""


class Client:
    def __init__(
        self,
        output_dir: Path,
        api_key: str,
        max_requests: int,
        *,
        opener: Callable[..., Any] = urllib.request.urlopen,
        sleeper: Callable[[float], None] = time.sleep,
    ):
        self.output_dir = output_dir
        self.raw_dir = output_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = api_key
        self.max_requests = max_requests
        self.opener = opener
        self.sleeper = sleeper
        self.requests = 0
        self.stop_reason = ""
        self.last_error: dict[str, Any] | None = None
        self.manifest: list[dict[str, Any]] = []

    def get(self, name: str, path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if self.requests >= self.max_requests:
            self.stop_reason = "REQUEST_BUDGET_EXHAUSTED"
            return None
        query = urllib.parse.urlencode({key: value for key, value in (params or {}).items() if value not in (None, "")})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        request = urllib.request.Request(
            url,
            headers={
                "x-rapidapi-key": self.api_key,
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
        )
        self.requests += 1
        if self.requests > 1:
            self.sleeper(REQUEST_GAP_SECONDS)
        try:
            with self.opener(request, timeout=TIMEOUT_SECONDS) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                raw = response.read()
                headers = dict(getattr(response, "headers", {}) or {})
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            self.last_error = {
                "name": name,
                "url": url,
                "http_status": exc.code,
                "body_sha256": sha256_bytes(raw),
                "body_preview": raw[:300].decode("utf-8", "replace"),
            }
            if exc.code in {401, 402, 403, 429} or exc.code >= 500:
                self.stop_reason = f"HTTP_{exc.code}"
            else:
                self.stop_reason = self.stop_reason or f"HTTP_{exc.code}"
            return None
        except urllib.error.URLError as exc:
            self.last_error = {"name": name, "url": url, "transport_error": str(exc)}
            self.stop_reason = "TRANSPORT_ERROR"
            return None
        retrieved = utc_now()
        digest = sha256_bytes(raw)
        raw_path = self.raw_dir / f"{self.requests:03d}_{name}_{digest[:12]}.json"
        raw_path.write_bytes(raw)
        self.manifest.append({
            "request_number": self.requests,
            "name": name,
            "url": url,
            "http_status": status_code,
            "retrieved_at_utc": retrieved,
            "response_sha256": digest,
            "bytes": len(raw),
            "raw_file": raw_path.relative_to(self.output_dir).as_posix(),
            "plan_tier": headers.get("x-ratelimit-tier") or headers.get("x-rapidapi-tier"),
        })
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.last_error = {"name": name, "url": url, "error": "INVALID_JSON", "sha256": digest}
            self.stop_reason = "INVALID_JSON"
            return None
        if isinstance(payload, dict) and payload.get("status") in {401, 402, 403, 429}:
            self.last_error = {
                "name": name,
                "url": url,
                "http_status": payload.get("status"),
                "error": payload.get("error"),
            }
            self.stop_reason = f"HTTP_{payload.get('status')}"
            return None
        return {
            "payload": payload,
            "url": url,
            "retrieved_at_utc": retrieved,
            "sha256": digest,
        }


def _fixture_records(
    rows: list[dict[str, Any]],
    *,
    targets: list[dict[str, Any]],
    target_ids: dict[str, str],
    source_url: str,
    retrieved_at_utc: str,
    source_sha256: str,
    competition_id_override: str = "",
    expected_league_id: str = "",
) -> list[dict[str, Any]]:
    records = []
    for row in rows:
        league = row.get("league") if isinstance(row.get("league"), dict) else {}
        if expected_league_id and _clean(league.get("id")) != expected_league_id:
            continue
        normalized = normalize_fixture("highlightly", row)
        competition_id = competition_id_override or target_competition_id(row, targets, target_ids)
        if not competition_id:
            continue
        kickoff = _clean(normalized.get("kickoff_utc"))
        if not kickoff:
            continue
        home_score, away_score = _parse_score(
            (row.get("state") or {}).get("score", {}).get("current")
            if isinstance(row.get("state"), dict)
            else ""
        )
        records.append({
            "source_id": SOURCE_ID,
            "provider_event_id": normalized["provider_event_id"],
            "competition_id": competition_id,
            "season_id": f"{competition_id}:2026-27",
            "home_team": {"name": normalized["home_team"], "id": normalized["home_team_id"]},
            "away_team": {"name": normalized["away_team"], "id": normalized["away_team_id"]},
            "kickoff_utc": kickoff,
            "kickoff_date": kickoff[:10],
            "status": _status_text(row),
            "home_score": home_score,
            "away_score": away_score,
            "source_url": source_url,
            "retrieved_at_utc": retrieved_at_utc,
            "raw_payload_sha256": source_sha256,
            "provider_competition_id": normalized.get("provider_competition_id"),
            "provider_season_id": normalized.get("provider_season_id"),
        })
    return records


def _select_matches(records: list[dict[str, Any]], max_matches: int) -> list[dict[str, Any]]:
    by_competition: dict[str, dict[str, Any]] = {}
    for row in records:
        if not (_clean(row.get("home_score")) and _clean(row.get("away_score"))):
            continue
        if name_key(row.get("status")) not in {name_key(item) for item in COMPLETED_STATUSES}:
            continue
        competition = _clean(row.get("competition_id"))
        previous = by_competition.get(competition)
        if previous is None or _clean(row.get("kickoff_utc")) > _clean(previous.get("kickoff_utc")):
            by_competition[competition] = row
    selected = sorted(by_competition.values(), key=lambda item: (item["competition_id"], item["kickoff_utc"]))
    if len(selected) > max_matches:
        selected = sorted(selected, key=lambda item: item["kickoff_utc"], reverse=True)[:max_matches]
        selected.sort(key=lambda item: (item["competition_id"], item["kickoff_utc"]))
    return selected


def _team_stats(payload: Any, match: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(payload, list) or len(payload) != 2:
        raise HighlightlyCollectionError("statistics payload must contain exactly two teams")
    expected = {
        _clean((match.get("home_team") or {}).get("id")): "home",
        _clean((match.get("away_team") or {}).get("id")): "away",
    }
    teams: dict[str, dict[str, Any]] = {}
    for team_row in payload:
        if not isinstance(team_row, dict):
            raise HighlightlyCollectionError("statistics team row must be an object")
        team = team_row.get("team") if isinstance(team_row.get("team"), dict) else {}
        side = expected.get(_clean(team.get("id")))
        if not side or side in teams:
            raise HighlightlyCollectionError("statistics team identity does not match the fixture")
        metrics: dict[str, dict[str, str]] = {}
        for item in team_row.get("statistics") or []:
            if not isinstance(item, dict):
                continue
            key = statistic_key(item.get("displayName"))
            value, unit = _numeric(item.get("value"))
            if not value:
                continue
            if key in metrics:
                suffix = 2
                while f"{key}_{suffix}" in metrics:
                    suffix += 1
                key = f"{key}_{suffix}"
            metrics[key] = {"value": value, "unit": unit, "display_name": _clean(item.get("displayName"))}
        teams[side] = {"team_id": _clean(team.get("id")), "team_name": _clean(team.get("name")), "metrics": metrics}
    if set(teams) != {"home", "away"}:
        raise HighlightlyCollectionError("statistics payload is missing home or away team")
    return [teams["home"], teams["away"]]


def _lineup_team(team: Any) -> dict[str, Any]:
    if not isinstance(team, dict):
        raise HighlightlyCollectionError("lineup team must be an object")
    starters = []
    for row in team.get("initialLineup") or []:
        if not isinstance(row, list):
            continue
        for player in row:
            if isinstance(player, dict):
                starters.append({
                    "player_id": _clean(player.get("id")),
                    "player_name": _clean(player.get("name")),
                    "number": _clean(player.get("number")),
                    "position": _clean(player.get("position")),
                })
    substitutes = [
        {
            "player_id": _clean(player.get("id")),
            "player_name": _clean(player.get("name")),
            "number": _clean(player.get("number")),
            "position": _clean(player.get("position")),
        }
        for player in (team.get("substitutes") or [])
        if isinstance(player, dict)
    ]
    return {
        "team_id": _clean(team.get("id")),
        "team_name": _clean(team.get("name")),
        "formation": _clean(team.get("formation")),
        "starters": starters,
        "substitutes": substitutes,
    }


def _lineup_record(payload: Any, match: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise HighlightlyCollectionError("lineups payload must be an object")
    home = _lineup_team(payload.get("homeTeam"))
    away = _lineup_team(payload.get("awayTeam"))
    if home["team_id"] != _clean((match.get("home_team") or {}).get("id")):
        raise HighlightlyCollectionError("home lineup identity does not match the fixture")
    if away["team_id"] != _clean((match.get("away_team") or {}).get("id")):
        raise HighlightlyCollectionError("away lineup identity does not match the fixture")
    if len(home["starters"]) != 11 or len(away["starters"]) != 11:
        raise HighlightlyCollectionError("lineups must contain eleven starters per team")
    return {
        "source_id": SOURCE_ID,
        "provider_event_id": match["provider_event_id"],
        "competition_id": match["competition_id"],
        "season_id": match["season_id"],
        "kickoff_utc": match["kickoff_utc"],
        "home_team": match["home_team"],
        "away_team": match["away_team"],
        "home_lineup": home,
        "away_lineup": away,
        "source_url": source["url"],
        "retrieved_at_utc": source["retrieved_at_utc"],
        "raw_payload_sha256": source["sha256"],
    }


def _standings_record(
    payload: Any,
    *,
    league_id: str,
    season: str,
    competition_id: str,
    source: dict[str, Any],
) -> dict[str, Any]:
    groups = payload.get("groups") if isinstance(payload, dict) else None
    if not isinstance(groups, list):
        raise HighlightlyCollectionError("standings payload has no groups")
    rows = []
    for group in groups:
        if not isinstance(group, dict):
            continue
        for row in group.get("standings") or []:
            if not isinstance(row, dict):
                continue
            team = row.get("team") if isinstance(row.get("team"), dict) else {}
            total = row.get("total") if isinstance(row.get("total"), dict) else {}
            scored = _clean(total.get("scoredGoals"))
            received = _clean(total.get("receivedGoals"))
            goal_difference = ""
            if scored.isdigit() and received.isdigit():
                goal_difference = str(int(scored) - int(received))
            rows.append({
                "group": _clean(group.get("name")),
                "team_id": _clean(team.get("id")),
                "team_name": _clean(team.get("name")),
                "position": _clean(row.get("position")),
                "points": _clean(row.get("points")),
                "played": _clean(total.get("games")),
                "won": _clean(total.get("wins")),
                "drawn": _clean(total.get("draws")),
                "lost": _clean(total.get("loses")),
                "goals_for": scored,
                "goals_against": received,
                "goal_difference": goal_difference,
            })
    if not rows:
        raise HighlightlyCollectionError("standings payload has no rows")
    return {
        "source_id": SOURCE_ID,
        "competition_id": competition_id,
        "season_id": f"{competition_id}:2026-27",
        "league_id": league_id,
        "season": season,
        "rows": rows,
        "source_url": source["url"],
        "retrieved_at_utc": source["retrieved_at_utc"],
        "raw_payload_sha256": source["sha256"],
    }


def _select_competitions(
    targets: list[dict[str, Any]],
    *,
    requested: list[str] | None,
    run_date: str,
    max_competitions: int,
) -> list[dict[str, Any]]:
    by_id = {
        _clean(item.get("competition_id")): item
        for item in targets
        if _clean(item.get("competition_id"))
    }
    if requested:
        unknown = sorted(set(requested) - set(by_id))
        if unknown:
            raise ValueError(f"Unknown target competitions: {', '.join(unknown)}")
        selected = [by_id[item] for item in requested]
    else:
        selected = sorted(
            by_id.values(),
            key=lambda item: hashlib.sha256(
                f"{run_date}:{item['competition_id']}".encode("utf-8")
            ).hexdigest(),
        )
    return selected[:max_competitions] if max_competitions else selected


def collect_highlightly(
    output_dir: str | Path,
    *,
    dates: list[str] | None = None,
    max_requests: int = MAX_REQUESTS,
    max_matches: int = MAX_MATCHES,
    max_standings: int = MAX_STANDINGS,
    max_competitions: int = DEFAULT_COMPETITIONS_PER_RUN,
    competitions: list[str] | None = None,
    api_key: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    target_path: str | Path | None = None,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    if max_requests < 1 or max_requests > MAX_REQUESTS:
        raise ValueError(f"max_requests must be between 1 and {MAX_REQUESTS}")
    if max_matches < 1 or max_matches > MAX_MATCHES:
        raise ValueError(f"max_matches must be between 1 and {MAX_MATCHES}")
    if max_standings < 0 or max_standings > MAX_STANDINGS:
        raise ValueError(f"max_standings must be between 0 and {MAX_STANDINGS}")
    if max_competitions < 0 or max_competitions > MAX_COMPETITIONS:
        raise ValueError(f"max_competitions must be between 0 and {MAX_COMPETITIONS}")
    source_control.require_source_operation(
        SOURCE_ID, "quarantine_collection", path=control_path
    )
    require_collection_allowed(SOURCE_ID, path=control_path)

    key = (api_key if api_key is not None else os.environ.get("HIGHLIGHTLY_API_KEY", "")).strip()
    if not key:
        raise HighlightlyCollectionError("HIGHLIGHTLY_API_KEY is not configured; no request sent.")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    requested_dates = dates or [(date.today() - timedelta(days=1)).isoformat()]
    client = Client(output, key, max_requests, opener=opener, sleeper=sleeper)
    targets = load_target_definitions()
    target_ids = load_target_competition_ids(target_path)
    selected_targets = _select_competitions(
        targets,
        requested=competitions,
        run_date=requested_dates[0],
        max_competitions=max_competitions,
    )
    fixtures: list[dict[str, Any]] = []
    errors: list[str] = []

    for day in requested_dates:
        for target in selected_targets:
            if client.stop_reason:
                break
            competition_id = target["competition_id"]
            league_id = HIGHLIGHTLY_LEAGUE_IDS.get(competition_id, "")
            params: dict[str, Any] = {"date": day, "limit": 100, "offset": 0}
            if league_id:
                params["leagueId"] = league_id
            else:
                params["leagueName"] = target["name"]
            offset = 0
            while True:
                params["offset"] = offset
                result = client.get("matches", "/matches", params)
                if result is None:
                    break
                payload = result["payload"]
                rows = payload.get("data") if isinstance(payload, dict) else None
                if not isinstance(rows, list) or not rows:
                    break
                fixtures.extend(_fixture_records(
                    [row for row in rows if isinstance(row, dict)],
                    targets=targets,
                    target_ids=target_ids,
                    source_url=result["url"],
                    retrieved_at_utc=result["retrieved_at_utc"],
                    source_sha256=result["sha256"],
                    competition_id_override=competition_id,
                    expected_league_id=league_id,
                ))
                pagination = payload.get("pagination") if isinstance(payload, dict) else {}
                total = int((pagination or {}).get("totalCount") or 0)
                offset += len(rows)
                if offset >= total:
                    break
        if client.stop_reason:
            break

    deduped = {row["provider_event_id"]: row for row in fixtures}
    fixtures = list(deduped.values())
    selected = _select_matches(fixtures, max_matches)
    statistics: list[dict[str, Any]] = []
    lineups: list[dict[str, Any]] = []
    for match in selected:
        if client.stop_reason:
            break
        stats_source = client.get(
            "statistics", f"/statistics/{match['provider_event_id']}"
        )
        if stats_source is None:
            break
        try:
            teams = _team_stats(stats_source["payload"], match)
        except HighlightlyCollectionError as exc:
            errors.append(f"statistics {match['provider_event_id']}: {exc}")
            teams = []
        if teams:
            statistics.append({
                **match,
                "teams": teams,
                "source_url": stats_source["url"],
                "retrieved_at_utc": stats_source["retrieved_at_utc"],
                "raw_payload_sha256": stats_source["sha256"],
            })

        if client.stop_reason:
            break
        lineup_source = client.get("lineups", f"/lineups/{match['provider_event_id']}")
        if lineup_source is None:
            break
        try:
            lineups.append(_lineup_record(lineup_source["payload"], match, lineup_source))
        except HighlightlyCollectionError as exc:
            errors.append(f"lineups {match['provider_event_id']}: {exc}")

    standings: list[dict[str, Any]] = []
    if max_standings:
        league_seasons: dict[tuple[str, str], str] = {}
        for match in selected:
            league_id = _clean(match.get("provider_competition_id"))
            season = _clean(match.get("provider_season_id"))
            if league_id and season:
                league_seasons.setdefault((league_id, season), match["competition_id"])
        for (league_id, season), competition_id in sorted(league_seasons.items())[:max_standings]:
            if client.stop_reason:
                break
            result = client.get(
                "standings",
                "/standings",
                {"leagueId": league_id, "season": season},
            )
            if result is None:
                break
            try:
                standings.append(_standings_record(
                    result["payload"],
                    league_id=league_id,
                    season=season,
                    competition_id=competition_id,
                    source=result,
                ))
            except HighlightlyCollectionError as exc:
                errors.append(f"standings {league_id}/{season}: {exc}")

    by_competition = Counter(row["competition_id"] for row in fixtures)
    report = {
        "schema_version": 1,
        "report_version": PARSER_VERSION,
        "generated_at_utc": utc_now(),
        "source_id": SOURCE_ID,
        "status": "COMPLETED" if not client.stop_reason and not errors else "COMPLETED_WITH_GAPS",
        "dates_requested": requested_dates,
        "competition_selection": "REQUESTED" if competitions else "ROTATED",
        "competitions_requested": [item["competition_id"] for item in selected_targets],
        "request_budget": max_requests,
        "requests_attempted": client.requests,
        "stop_reason": client.stop_reason,
        "provider_error": client.last_error,
        "fixture_observation_count": len(fixtures),
        "fixtures_by_competition": dict(sorted(by_competition.items())),
        "selected_completed_matches": len(selected),
        "statistics_responses": len(statistics),
        "lineup_responses": len(lineups),
        "standings_responses": len(standings),
        "errors": errors,
        "request_manifest": client.manifest,
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
    }
    _json_write(output / "fixtures.json", fixtures)
    _json_write(output / "statistics.json", statistics)
    _json_write(output / "lineups.json", lineups)
    _json_write(output / "standings.json", standings)
    _json_write(output / "report.json", report)
    lines = [
        "# Highlightly quarantine collection",
        "",
        f"- Status: {report['status']}",
        f"- Requests: {client.requests}/{max_requests}",
        f"- Fixture observations: {len(fixtures)}",
        f"- Completed matches selected: {len(selected)}",
        f"- Statistics responses: {len(statistics)}",
        f"- Lineup responses: {len(lineups)}",
        f"- Standings responses: {len(standings)}",
        f"- Stop reason: {client.stop_reason or 'none'}",
        "",
        "No canonical fixture, result, statistic, lineup or standing was written.",
    ]
    if by_competition:
        lines.extend(["", "## Fixtures by competition", ""])
        lines.extend(f"- {key}: {value}" for key, value in sorted(by_competition.items()))
    if errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in errors)
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dates",
        default="",
        help="Comma-separated UTC dates; default is yesterday",
    )
    parser.add_argument("--output-dir", default="data/quarantine/highlightly")
    parser.add_argument("--max-requests", type=int, default=MAX_REQUESTS)
    parser.add_argument("--max-matches", type=int, default=MAX_MATCHES)
    parser.add_argument("--max-standings", type=int, default=MAX_STANDINGS)
    parser.add_argument(
        "--max-competitions",
        type=int,
        default=DEFAULT_COMPETITIONS_PER_RUN,
        help="Competitions per run (0 = all); rotated deterministically by date",
    )
    parser.add_argument(
        "--competitions",
        default="",
        help="Comma-separated target competition IDs; overrides rotation",
    )
    args = parser.parse_args()
    dates = [item.strip() for item in args.dates.split(",") if item.strip()]
    competitions = [item.strip() for item in args.competitions.split(",") if item.strip()]
    report = collect_highlightly(
        args.output_dir,
        dates=dates or None,
        max_requests=args.max_requests,
        max_matches=args.max_matches,
        max_standings=args.max_standings,
        max_competitions=args.max_competitions,
        competitions=competitions or None,
    )
    print(json.dumps({
        "status": report["status"],
        "requests_attempted": report["requests_attempted"],
        "fixture_observation_count": report["fixture_observation_count"],
        "statistics_responses": report["statistics_responses"],
        "lineup_responses": report["lineup_responses"],
        "standings_responses": report["standings_responses"],
        "stop_reason": report["stop_reason"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
