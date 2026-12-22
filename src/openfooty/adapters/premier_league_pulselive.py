"""Bounded Premier League Pulselive deep-statistics collector.

The public Premier League match-stats endpoint exposes a much larger metric
family than general-purpose providers. This collector writes normalized
quarantine records only; canonical ingestion uses the same exact fixture/team
matching as the other statistics providers.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .. import source_control
from ..provider_policy import require_collection_allowed

SOURCE_ID = "premier-league-pulselive"
COMPETITION_ID = "eng-pl"
SEASON_ID = "eng-pl:2026-27"
COMP_SEASON_ID = 841
BASE_URL = "https://footballapi.pulselive.com/football"
PARSER_VERSION = "premier-league-pulselive-v1"
MAX_REQUESTS = 41
MAX_FIXTURES = 40
REQUEST_GAP_SECONDS = 1.0
TIMEOUT_SECONDS = 30
USER_AGENT = "Mozilla/5.0 OpenFooty-Data-Engine/0.1"


class PulseliveCollectionError(RuntimeError):
    """A bounded Pulselive collection could not complete safely."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _id(value: Any) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = _clean(value)
    if text.endswith(".0") and text[:-2].lstrip("-").isdigit():
        return text[:-2]
    return text


def _json_write(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _metric_key(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9]+", "_", text.casefold()).strip("_")
    return text or "unknown_metric"


def _number(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(int(value)) if float(value).is_integer() else f"{value:.6f}".rstrip("0").rstrip(".")
    return _clean(value)


def _kickoff_utc(fixture: dict[str, Any]) -> str:
    kickoff = fixture.get("kickoff") if isinstance(fixture.get("kickoff"), dict) else {}
    millis = kickoff.get("millis")
    if not isinstance(millis, (int, float)):
        return ""
    return datetime.fromtimestamp(millis / 1000, tz=timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")


def _team_rows(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    teams = fixture.get("teams") if isinstance(fixture.get("teams"), list) else []
    if len(teams) != 2:
        raise PulseliveCollectionError("fixture must contain exactly two teams")
    output = []
    for row in teams:
        team = row.get("team") if isinstance(row.get("team"), dict) else {}
        output.append({
            "team_id": _id(team.get("id")),
            "team_name": _clean(team.get("name")),
            "score": _number(row.get("score")),
        })
    return output


class Client:
    def __init__(
        self,
        output_dir: Path,
        max_requests: int,
        *,
        opener: Callable[..., Any] = urllib.request.urlopen,
        sleeper: Callable[[float], None] = time.sleep,
    ):
        self.output_dir = output_dir
        self.raw_dir = output_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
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
                "Origin": "https://www.premierleague.com",
                "Referer": "https://www.premierleague.com/",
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
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            self.last_error = {
                "name": name,
                "url": url,
                "http_status": exc.code,
                "body_sha256": hashlib.sha256(raw).hexdigest(),
                "body_preview": raw[:300].decode("utf-8", "replace"),
            }
            if exc.code in {401, 402, 403, 429} or exc.code >= 500:
                self.stop_reason = f"HTTP_{exc.code}"
            return None
        except urllib.error.URLError as exc:
            self.last_error = {"name": name, "url": url, "transport_error": str(exc)}
            self.stop_reason = "TRANSPORT_ERROR"
            return None
        digest = hashlib.sha256(raw).hexdigest()
        raw_path = self.raw_dir / f"{self.requests:03d}_{name}_{digest[:12]}.json"
        raw_path.write_bytes(raw)
        retrieved = utc_now()
        self.manifest.append({
            "request_number": self.requests,
            "name": name,
            "url": url,
            "http_status": status_code,
            "retrieved_at_utc": retrieved,
            "response_sha256": digest,
            "bytes": len(raw),
            "raw_file": raw_path.relative_to(self.output_dir).as_posix(),
        })
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.last_error = {"name": name, "url": url, "error": "INVALID_JSON"}
            self.stop_reason = "INVALID_JSON"
            return None
        return {
            "payload": payload,
            "url": url,
            "retrieved_at_utc": retrieved,
            "sha256": digest,
        }


def _fixture_record(
    fixture: dict[str, Any],
    teams: list[dict[str, Any]],
    *,
    source_url: str,
    retrieved_at_utc: str,
    source_sha256: str,
) -> dict[str, Any]:
    kickoff = _kickoff_utc(fixture)
    if not kickoff:
        raise PulseliveCollectionError("fixture has no timezone-aware kickoff")
    return {
        "source_id": SOURCE_ID,
        "provider_event_id": _id(fixture.get("id")),
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team": {"name": teams[0]["team_name"], "id": teams[0]["team_id"]},
        "away_team": {"name": teams[1]["team_name"], "id": teams[1]["team_id"]},
        "kickoff_utc": kickoff,
        "kickoff_date": kickoff[:10],
        "status": "Finished",
        "home_score": teams[0]["score"],
        "away_score": teams[1]["score"],
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
        "raw_payload_sha256": source_sha256,
    }


def _statistics_record(
    payload: dict[str, Any],
    fixture: dict[str, Any],
    teams: list[dict[str, Any]],
    *,
    source_url: str,
    retrieved_at_utc: str,
    source_sha256: str,
) -> dict[str, Any]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        raise PulseliveCollectionError("statistics payload has no data map")
    team_records = []
    for team in teams:
        team_data = data.get(team["team_id"])
        if not isinstance(team_data, dict):
            raise PulseliveCollectionError(f"statistics missing team {team['team_id']}")
        metrics: dict[str, dict[str, str]] = {}
        for section in team_data.values():
            if not isinstance(section, list):
                continue
            for item in section:
                if not isinstance(item, dict):
                    continue
                name = _metric_key(item.get("name"))
                value = _number(item.get("value"))
                if not value:
                    continue
                metrics[name] = {"value": value, "unit": ""}
        team_records.append({
            "team_id": team["team_id"],
            "team_name": team["team_name"],
            "metrics": metrics,
        })
    return {
        "source_id": SOURCE_ID,
        "provider_event_id": _id(fixture.get("id")),
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "kickoff_utc": _kickoff_utc(fixture),
        "home_team": {"name": teams[0]["team_name"], "id": teams[0]["team_id"]},
        "away_team": {"name": teams[1]["team_name"], "id": teams[1]["team_id"]},
        "teams": team_records,
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
        "raw_payload_sha256": source_sha256,
    }


def collect_premier_league_stats(
    output_dir: str | Path,
    *,
    days: int = 7,
    page: int = 0,
    max_fixtures: int = MAX_FIXTURES,
    max_requests: int = MAX_REQUESTS,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    if days < 1 or days > 365:
        raise ValueError("days must be between 1 and 365")
    if page < 0 or page > 9:
        raise ValueError("page must be between 0 and 9")
    if max_fixtures < 1 or max_fixtures > MAX_FIXTURES:
        raise ValueError(f"max_fixtures must be between 1 and {MAX_FIXTURES}")
    if max_requests < 2 or max_requests > MAX_REQUESTS:
        raise ValueError(f"max_requests must be between 2 and {MAX_REQUESTS}")
    source_control.require_source_operation(
        SOURCE_ID, "quarantine_collection", path=control_path
    )
    require_collection_allowed(SOURCE_ID, path=control_path)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    client = Client(output, max_requests, opener=opener, sleeper=sleeper)
    fixtures_result = client.get(
        "fixtures",
        "/fixtures",
        {
            "comps": 1,
            "compSeasons": COMP_SEASON_ID,
            "page": page,
            "pageSize": MAX_FIXTURES,
            "sort": "desc",
            "statuses": "C",
            "altIds": "true",
        },
    )
    if fixtures_result is None:
        raise PulseliveCollectionError(client.stop_reason or "fixture request failed")
    content = fixtures_result["payload"].get("content") if isinstance(fixtures_result["payload"], dict) else None
    if not isinstance(content, list):
        raise PulseliveCollectionError("fixture payload has no content")

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    selected = []
    for fixture in content:
        if not isinstance(fixture, dict):
            continue
        kickoff = _kickoff_utc(fixture)
        if not kickoff:
            continue
        if datetime.fromisoformat(kickoff.replace("Z", "+00:00")) < cutoff:
            continue
        try:
            teams = _team_rows(fixture)
        except PulseliveCollectionError:
            continue
        selected.append((fixture, teams))
    selected.sort(key=lambda item: _kickoff_utc(item[0]), reverse=True)
    selected = selected[:max_fixtures]

    fixtures: list[dict[str, Any]] = []
    statistics: list[dict[str, Any]] = []
    errors: list[str] = []
    for fixture, teams in selected:
        try:
            fixtures.append(_fixture_record(
                fixture,
                teams,
                source_url=fixtures_result["url"],
                retrieved_at_utc=fixtures_result["retrieved_at_utc"],
                source_sha256=fixtures_result["sha256"],
            ))
        except PulseliveCollectionError as exc:
            errors.append(f"fixture {fixture.get('id')}: {exc}")
            continue
        if client.stop_reason:
            break
        stats_result = client.get("stats", f"/stats/match/{_id(fixture.get('id'))}")
        if stats_result is None:
            break
        try:
            statistics.append(_statistics_record(
                stats_result["payload"],
                fixture,
                teams,
                source_url=stats_result["url"],
                retrieved_at_utc=stats_result["retrieved_at_utc"],
                source_sha256=stats_result["sha256"],
            ))
        except PulseliveCollectionError as exc:
            errors.append(f"stats {fixture.get('id')}: {exc}")

    report = {
        "schema_version": 1,
        "report_version": PARSER_VERSION,
        "generated_at_utc": utc_now(),
        "source_id": SOURCE_ID,
        "status": "COMPLETED" if not client.stop_reason and not errors else "COMPLETED_WITH_GAPS",
        "days": days,
        "page": page,
        "request_budget": max_requests,
        "requests_attempted": client.requests,
        "stop_reason": client.stop_reason,
        "provider_error": client.last_error,
        "fixtures_selected": len(selected),
        "fixture_observations": len(fixtures),
        "statistics_responses": len(statistics),
        "metric_count": sum(len(team["metrics"]) for record in statistics for team in record["teams"]),
        "errors": errors,
        "request_manifest": client.manifest,
        "canonical_ingestion": False,
        "prediction_use": False,
        "training_use": False,
    }
    _json_write(output / "fixtures.json", fixtures)
    _json_write(output / "statistics.json", statistics)
    _json_write(output / "report.json", report)
    lines = [
        "# Premier League Pulselive deep statistics",
        "",
        f"- Status: {report['status']}",
        f"- Requests: {client.requests}/{max_requests}",
        f"- Fixtures selected: {len(selected)}",
        f"- Fixture observations: {len(fixtures)}",
        f"- Statistics responses: {len(statistics)}",
        f"- Metric values: {report['metric_count']}",
        f"- Stop reason: {client.stop_reason or 'none'}",
        "",
        "No canonical data was written by this collector.",
    ]
    if errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in errors)
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/quarantine/premier-league-pulselive")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--page", type=int, default=0)
    parser.add_argument("--max-fixtures", type=int, default=MAX_FIXTURES)
    parser.add_argument("--max-requests", type=int, default=MAX_REQUESTS)
    args = parser.parse_args()
    report = collect_premier_league_stats(
        args.output_dir,
        days=args.days,
        page=args.page,
        max_fixtures=args.max_fixtures,
        max_requests=args.max_requests,
    )
    print(json.dumps({
        "status": report["status"],
        "requests_attempted": report["requests_attempted"],
        "fixtures_selected": report["fixtures_selected"],
        "statistics_responses": report["statistics_responses"],
        "metric_count": report["metric_count"],
        "stop_reason": report["stop_reason"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
