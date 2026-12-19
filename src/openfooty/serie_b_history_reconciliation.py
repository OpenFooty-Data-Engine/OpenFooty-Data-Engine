"""Reconcile the pinned Football Charts Serie B history against canonical rows.

The output is an evidence overlay and quarantine report. It never writes
fixtures, results or team identities. Unresolved names, score conflicts and
kickoff conflicts remain explicit.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping
from zoneinfo import ZoneInfo

from .csv_store import CsvStore

SOURCE_ID = "football-charts-historical-results"
SOURCE_REVISION = "58fb2c95c88635843e68639cad13d20d6f4b315d"
SOURCE_URL = (
    "https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing/"
    f"resolve/{SOURCE_REVISION}/football_charts_matches.csv"
)
SOURCE_SHA256 = "08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10"
REPORT_VERSION = "serie-b-history-reconciliation-v1"
GENERIC_CLUB_TOKENS = {
    "fc", "cf", "sc", "sv", "ac", "afc", "cfc", "ssc", "ss", "as", "us",
    "cd", "ud", "rc", "rcd", "club", "calcio", "football", "soccer", "fk",
    "sk", "bk", "if", "ik", "fsv", "vfl", "vfb", "tsg", "spvgg", "bv",
    "ssd", "asd", "delfino", "virtus",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _clean(value: object) -> str:
    return str(value or "").strip()


def _name_key(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())


def _identity_key(value: object) -> str:
    return " ".join(
        token for token in _name_key(value).split()
        if token not in GENERIC_CLUB_TOKENS and not token.isdigit()
    )


def _season_key(value: object) -> str:
    parts = re.findall(r"\d+", str(value or ""))
    if len(parts) < 2:
        return _name_key(value)
    start = int(parts[0])
    end = int(parts[1])
    if end < 100:
        end += 2000
    return f"{start}-{end}"


def _parse_utc(value: object) -> datetime | None:
    text = _clean(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _iso(value: datetime | None) -> str:
    return value.isoformat(timespec="seconds").replace("+00:00", "Z") if value else ""


def _integer(value: object) -> int | None:
    text = _clean(value)
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _canonical_kickoff_utc(fixture: Mapping[str, str]) -> datetime | None:
    date = _clean(fixture.get("kickoff_date"))
    local = _clean(fixture.get("kickoff_time_local"))
    zone = _clean(fixture.get("kickoff_timezone"))
    if not date or not local or not zone:
        return None
    try:
        naive = datetime.fromisoformat(f"{date}T{local}")
        return naive.replace(tzinfo=ZoneInfo(zone)).astimezone(timezone.utc)
    except (ValueError, KeyError):
        return None


def _team_names(store: CsvStore, observations_dir: Path | None) -> dict[str, str]:
    names = {
        _clean(row.get("team_id")): _clean(row.get("name"))
        for row in store.read("teams")
        if _clean(row.get("team_id")) and _clean(row.get("name"))
    }
    if observations_dir and observations_dir.is_dir():
        for path in sorted(observations_dir.rglob("*.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            records = payload.get("normalized_records") if isinstance(payload, dict) else None
            if not isinstance(records, dict):
                continue
            for team in records.get("teams") or []:
                if not isinstance(team, dict):
                    continue
                team_id = _clean(team.get("team_id"))
                name = _clean(team.get("name"))
                if team_id and name:
                    names.setdefault(team_id, name)
    return names


def _team_match(canonical_name: str, source_name: str) -> bool:
    canonical = _identity_key(canonical_name)
    source = _identity_key(source_name)
    if not canonical or not source:
        return False
    if canonical == source:
        return True
    canonical_tokens = set(canonical.split())
    source_tokens = set(source.split())
    return bool(
        canonical_tokens
        and source_tokens
        and (canonical_tokens <= source_tokens or source_tokens <= canonical_tokens)
    )


def _fixture_context(
    store: CsvStore,
    names: Mapping[str, str],
    *,
    competition_id: str,
    season_id: str,
) -> tuple[list[dict[str, Any]], set[str]]:
    results = {
        _clean(row.get("fixture_id")): row for row in store.read("results")
    }
    fixtures: list[dict[str, Any]] = []
    missing_names: set[str] = set()
    for row in store.read("fixtures"):
        if _clean(row.get("competition_id")) != competition_id:
            continue
        if _clean(row.get("season_id")) != season_id:
            continue
        fixture = dict(row)
        fixture["_home_name"] = names.get(_clean(row.get("home_team_id")), "")
        fixture["_away_name"] = names.get(_clean(row.get("away_team_id")), "")
        for side in ("home", "away"):
            if not fixture[f"_{side}_name"]:
                missing_names.add(_clean(row.get(f"{side}_team_id")))
        fixture["_result"] = results.get(_clean(row.get("fixture_id")))
        fixture["_kickoff_utc"] = _canonical_kickoff_utc(row)
        fixtures.append(fixture)
    return fixtures, missing_names


def _football_charts_rows(
    csv_path: Path,
    *,
    country: str,
    league: str,
    season: str,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if _name_key(row.get("country")) != _name_key(country):
                continue
            if _name_key(row.get("league_name")) != _name_key(league):
                continue
            if _season_key(row.get("season")) != _season_key(season):
                continue
            rows.append(dict(row))
    return rows


def _match_fixture(
    row: Mapping[str, str],
    fixtures: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, str]:
    date = _clean(row.get("match_date"))
    home = _clean(row.get("home_team"))
    away = _clean(row.get("away_team"))
    if not date or not home or not away:
        return None, "INCOMPLETE_SOURCE_IDENTITY"
    same_day = [
        fixture for fixture in fixtures
        if _clean(fixture.get("kickoff_date")) == date
        and fixture["_home_name"] and fixture["_away_name"]
        and _team_match(fixture["_home_name"], home)
        and _team_match(fixture["_away_name"], away)
    ]
    if len(same_day) == 1:
        return same_day[0], "EXACT_DATE_AND_TEAMS"
    if len(same_day) > 1:
        return None, "AMBIGUOUS_CANONICAL_FIXTURE"
    try:
        match_date = datetime.fromisoformat(date).date()
    except ValueError:
        return None, "INVALID_SOURCE_DATE"
    nearby = []
    for fixture in fixtures:
        fixture_date = _clean(fixture.get("kickoff_date"))
        if not fixture_date or not fixture["_home_name"] or not fixture["_away_name"]:
            continue
        try:
            delta = abs((datetime.fromisoformat(fixture_date).date() - match_date).days)
        except ValueError:
            continue
        if delta <= 1 and _team_match(fixture["_home_name"], home) and _team_match(fixture["_away_name"], away):
            nearby.append(fixture)
    if len(nearby) == 1:
        return nearby[0], "ADJACENT_DATE_AND_TEAMS"
    if len(nearby) > 1:
        return None, "AMBIGUOUS_CANONICAL_FIXTURE"
    return None, "NO_CANONICAL_FIXTURE"


def _classify(
    row: Mapping[str, str],
    fixture: dict[str, Any] | None,
    match_reason: str,
    *,
    duplicate: bool,
    missing_names: set[str],
) -> tuple[str, list[str]]:
    if duplicate:
        return "DUPLICATE_FIXTURE", ["source_duplicate_key"]
    if fixture is None:
        if missing_names and match_reason == "NO_CANONICAL_FIXTURE":
            return "MISSING_CANONICAL_TEAM_MAPPING", [match_reason, "canonical_team_name_unresolved"]
        return "UNRESOLVED", [match_reason]
    source_kickoff = _parse_utc(row.get("kickoff_utc"))
    if source_kickoff is None:
        return "MISSING_KICKOFF", ["source_kickoff_missing"]
    source_home = _integer(row.get("home_goals"))
    source_away = _integer(row.get("away_goals"))
    if source_home is None or source_away is None:
        return "MISSING_SCORE", ["source_score_missing"]
    result = fixture.get("_result") or {}
    canonical_home = _integer(result.get("home_score"))
    canonical_away = _integer(result.get("away_score"))
    reasons: list[str] = []
    if canonical_home is not None and canonical_away is not None and (
        canonical_home, canonical_away
    ) != (source_home, source_away):
        reasons.append("score_conflict")
    canonical_kickoff = fixture.get("_kickoff_utc")
    if canonical_kickoff is not None and canonical_kickoff != source_kickoff:
        reasons.append("kickoff_conflict")
    if reasons:
        return ("SCORE_CONFLICT" if "score_conflict" in reasons else "KICKOFF_CONFLICT"), reasons
    return "ELIGIBLE_CANDIDATE", []


def reconcile_serie_b_history(
    store: CsvStore,
    football_charts_csv: str | Path,
    *,
    competition_id: str = "it-serie-b",
    season_id: str = "it-serie-b:2025-26",
    country: str = "Italy",
    league: str = "Serie B",
    observations_dir: str | Path | None = "data/quarantine/openfootball_2025_26_all/observations",
    expected_sha256: str | None = SOURCE_SHA256,
) -> dict[str, Any]:
    csv_path = Path(football_charts_csv)
    raw = csv_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError(f"Unexpected Football Charts file SHA-256: {digest}")
    names = _team_names(store, Path(observations_dir) if observations_dir else None)
    fixtures, missing_names = _fixture_context(
        store, names, competition_id=competition_id, season_id=season_id
    )
    source_rows = _football_charts_rows(
        csv_path, country=country, league=league, season=season_id
    )
    duplicate_keys = Counter(
        (
            _season_key(row.get("season")),
            _clean(row.get("match_date")),
            _name_key(row.get("home_team")),
            _name_key(row.get("away_team")),
        )
        for row in source_rows
    )
    classifications: dict[str, list[dict[str, Any]]] = defaultdict(list)
    overlay: list[dict[str, Any]] = []
    kickoff_review: list[dict[str, Any]] = []
    unresolved_names: Counter[str] = Counter()
    for row in source_rows:
        key = (
            _season_key(row.get("season")),
            _clean(row.get("match_date")),
            _name_key(row.get("home_team")),
            _name_key(row.get("away_team")),
        )
        fixture, match_reason = _match_fixture(row, fixtures)
        classification, reasons = _classify(
            row,
            fixture,
            match_reason,
            duplicate=duplicate_keys[key] > 1,
            missing_names=missing_names,
        )
        source_home = _integer(row.get("home_goals"))
        source_away = _integer(row.get("away_goals"))
        source_kickoff = _parse_utc(row.get("kickoff_utc"))
        item = {
            "classification": classification,
            "reasons": reasons,
            "source_match": {
                "season": _clean(row.get("season")),
                "match_date": _clean(row.get("match_date")),
                "kickoff_utc": _iso(source_kickoff),
                "home_team": _clean(row.get("home_team")),
                "away_team": _clean(row.get("away_team")),
                "home_goals": source_home,
                "away_goals": source_away,
                "ft_result": _clean(row.get("ft_result")),
            },
            "canonical_fixture": None,
        }
        if fixture is not None:
            result = fixture.get("_result") or {}
            item["canonical_fixture"] = {
                "fixture_id": _clean(fixture.get("fixture_id")),
                "home_team_id": _clean(fixture.get("home_team_id")),
                "away_team_id": _clean(fixture.get("away_team_id")),
                "home_team_name": fixture["_home_name"],
                "away_team_name": fixture["_away_name"],
                "kickoff_utc": _iso(fixture.get("_kickoff_utc")),
                "home_score": _integer(result.get("home_score")),
                "away_score": _integer(result.get("away_score")),
            }
        else:
            unresolved_names[_clean(row.get("home_team"))] += 1
            unresolved_names[_clean(row.get("away_team"))] += 1
        classifications[classification].append(item)
        if classification == "ELIGIBLE_CANDIDATE" and fixture is not None:
            result = fixture.get("_result") or {}
            overlay.append({
                "fixture_id": _clean(fixture.get("fixture_id")),
                "competition_id": competition_id,
                "season_id": season_id,
                "home_team_id": _clean(fixture.get("home_team_id")),
                "away_team_id": _clean(fixture.get("away_team_id")),
                "home_team_name": fixture["_home_name"],
                "away_team_name": fixture["_away_name"],
                "proposed_kickoff_utc": _iso(source_kickoff),
                "proposed_home_score": source_home,
                "proposed_away_score": source_away,
                "canonical_kickoff_utc": _iso(fixture.get("_kickoff_utc")),
                "canonical_home_score": _integer(result.get("home_score")),
                "canonical_away_score": _integer(result.get("away_score")),
                "source_match_date": _clean(row.get("match_date")),
                "source_home_team": _clean(row.get("home_team")),
                "source_away_team": _clean(row.get("away_team")),
                "promotion_status": "CANDIDATE_ONLY",
            })
        if classification == "KICKOFF_CONFLICT" and fixture is not None:
            result = fixture.get("_result") or {}
            kickoff_review.append({
                "fixture_id": _clean(fixture.get("fixture_id")),
                "competition_id": competition_id,
                "season_id": season_id,
                "home_team_id": _clean(fixture.get("home_team_id")),
                "away_team_id": _clean(fixture.get("away_team_id")),
                "home_team_name": fixture["_home_name"],
                "away_team_name": fixture["_away_name"],
                "canonical_kickoff_utc": _iso(fixture.get("_kickoff_utc")),
                "football_charts_kickoff_utc": _iso(source_kickoff),
                "canonical_home_score": _integer(result.get("home_score")),
                "canonical_away_score": _integer(result.get("away_score")),
                "football_charts_home_score": source_home,
                "football_charts_away_score": source_away,
                "promotion_status": "OWNER_REVIEW_REQUIRED",
            })
    candidate_names = sorted({
        _clean(row.get("home_team")) for row in source_rows
    } | {
        _clean(row.get("away_team")) for row in source_rows
    })
    canonical_names = sorted({
        fixture["_home_name"] for fixture in fixtures if fixture["_home_name"]
    } | {
        fixture["_away_name"] for fixture in fixtures if fixture["_away_name"]
    })
    summary = {
        "source_rows": len(source_rows),
        "canonical_fixtures": len(fixtures),
        "eligible_candidates": len(classifications.get("ELIGIBLE_CANDIDATE", [])),
        "kickoff_review_candidates": len(kickoff_review),
        "classifications": {name: len(items) for name, items in sorted(classifications.items())},
        "unresolved_source_team_names": len(unresolved_names),
        "canonical_team_names_missing": len(missing_names),
        "canonical_writes": 0,
    }
    return {
        "schema_version": 1,
        "report_type": "serie_b_history_reconciliation",
        "report_version": REPORT_VERSION,
        "generated_at_utc": _now(),
        "source": {
            "source_id": SOURCE_ID,
            "revision": SOURCE_REVISION,
            "url": SOURCE_URL,
            "file_sha256": digest,
            "license": "CC BY 4.0",
            "attribution": "Data by football-charts.com",
        },
        "scope": {
            "competition_id": competition_id,
            "season_id": season_id,
            "country": country,
            "league": league,
        },
        "summary": summary,
        "classifications": dict(sorted(classifications.items())),
        "candidate_overlay": overlay,
        "kickoff_correction_candidates": kickoff_review,
        "unresolved_source_team_names": dict(sorted(unresolved_names.items())),
        "canonical_team_names_available": canonical_names,
        "candidate_team_name_count": len(candidate_names),
        "guardrails": {
            "offline_only": True,
            "provider_requests_attempted": 0,
            "canonical_writes_performed": 0,
            "identity_decisions_made": 0,
            "missing_values_imputed": False,
            "overlay_requires_owner_review": True,
        },
    }


def _fetch_espn_scoreboard(date: str, *, timeout: int = 30) -> dict[str, Any]:
    url = (
        "https://site.api.espn.com/apis/site/v2/sports/soccer/ita.2/"
        f"scoreboard?dates={date}"
    )
    request = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "OpenFooty-Data-Engine/1.0",
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def crosscheck_kickoff_candidates_with_espn(
    report: dict[str, Any],
    *,
    cache_dir: str | Path,
    fetch: Callable[[str], dict[str, Any]] | None = None,
    sleep_seconds: float = 0.2,
) -> dict[str, Any]:
    """Annotate kickoff review rows with an independent ESPN public fixture time."""
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    fetch = fetch or _fetch_espn_scoreboard
    by_date: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in report.get("kickoff_correction_candidates") or []:
        date = _clean(row.get("football_charts_kickoff_utc"))[:10].replace("-", "")
        if date:
            by_date[date].append(row)
    corroborated = 0
    contradicted = 0
    unavailable = 0
    for date, rows in sorted(by_date.items()):
        cache_path = cache / f"espn_ita2_{date}.json"
        payload: dict[str, Any] | None = None
        error = ""
        if cache_path.is_file():
            try:
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                payload = None
        if payload is None:
            try:
                payload = fetch(date)
                cache_path.write_text(
                    json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                time.sleep(sleep_seconds)
            except (OSError, ValueError, urllib.error.URLError) as exc:
                error = f"{type(exc).__name__}: {exc}"
        events = []
        if isinstance(payload, dict):
            events = [
                event for event in payload.get("events") or []
                if isinstance(event, dict) and _clean(event.get("date"))
            ]
        for row in rows:
            match = None
            for event in events:
                name = _clean(event.get("name"))
                if " at " not in name:
                    continue
                away, home = name.split(" at ", 1)
                if _team_match(row.get("home_team_name", ""), home) and _team_match(
                    row.get("away_team_name", ""), away
                ):
                    match = event
                    break
            if match is None:
                row["espn_crosscheck_status"] = "UNAVAILABLE"
                row["espn_error"] = error
                unavailable += 1
                continue
            espn_utc = _parse_utc(match.get("date"))
            football_charts_utc = _parse_utc(row.get("football_charts_kickoff_utc"))
            canonical_utc = _parse_utc(row.get("canonical_kickoff_utc"))
            row["espn_event_name"] = _clean(match.get("name"))
            row["espn_kickoff_utc"] = _iso(espn_utc)
            row["espn_agrees_with_football_charts"] = bool(
                espn_utc and football_charts_utc and espn_utc == football_charts_utc
            )
            row["espn_agrees_with_canonical"] = bool(
                espn_utc and canonical_utc and espn_utc == canonical_utc
            )
            if row["espn_agrees_with_football_charts"]:
                row["espn_crosscheck_status"] = "CORROBORATED"
                corroborated += 1
            elif row["espn_agrees_with_canonical"]:
                row["espn_crosscheck_status"] = "CONTRADICTED"
                contradicted += 1
            else:
                row["espn_crosscheck_status"] = "NEITHER_SOURCE_MATCHES"
                contradicted += 1
    report.setdefault("summary", {})["espn_kickoff_crosscheck"] = {
        "candidates": len(report.get("kickoff_correction_candidates") or []),
        "corroborated_football_charts": corroborated,
        "contradicted_or_other": contradicted,
        "unavailable": unavailable,
        "dates_queried": len(by_date),
    }
    report["espn_kickoff_crosscheck"] = {
        "source": "ESPN public scoreboard (ita.2)",
        "status": "COMPLETED" if not unavailable else "PARTIAL",
        "candidates": len(report.get("kickoff_correction_candidates") or []),
        "corroborated_football_charts": corroborated,
        "contradicted_or_other": contradicted,
        "unavailable": unavailable,
        "cache_dir": str(cache),
    }
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Serie B historical reconciliation",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Competition/season: {report['scope']['competition_id']} / {report['scope']['season_id']}",
        f"- Source rows: {summary['source_rows']}",
        f"- Canonical fixtures: {summary['canonical_fixtures']}",
        f"- Eligible candidates: {summary['eligible_candidates']}",
        f"- Canonical writes: {summary['canonical_writes']}",
        "",
        "## Classifications",
        "",
        "| Classification | Rows |",
        "|---|---:|",
    ]
    for name, count in summary["classifications"].items():
        lines.append(f"| {name} | {count} |")
    lines.extend([
        "",
        "## Guardrails",
        "",
        "This report is an evidence overlay. It does not write fixtures, results, teams or predictions. Unresolved identities, score conflicts and kickoff conflicts remain quarantined for owner review.",
        "",
        "## Attribution",
        "",
        "Data by football-charts.com (CC BY 4.0).",
        "",
    ])
    return "\n".join(lines)


def write_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = str(report["generated_at_utc"]).replace("-", "").replace(":", "").replace("+00:00", "Z")
    path = output / f"serie_b_history_reconciliation_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    overlay_path = output / f"serie_b_history_candidate_overlay_{stamp}.json"
    overlay_path.write_text(json.dumps({
        "schema_version": 1,
        "report_type": "serie_b_history_candidate_overlay",
        "generated_at_utc": report["generated_at_utc"],
        "source": report["source"],
        "scope": report["scope"],
        "promotion_status": "CANDIDATE_ONLY",
        "rows": report["candidate_overlay"],
    }, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    review_path = output / f"serie_b_history_kickoff_review_{stamp}.json"
    review_path.write_text(json.dumps({
        "schema_version": 1,
        "report_type": "serie_b_history_kickoff_review",
        "generated_at_utc": report["generated_at_utc"],
        "source": report["source"],
        "scope": report["scope"],
        "promotion_status": "OWNER_REVIEW_REQUIRED",
        "rows": report["kickoff_correction_candidates"],
    }, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--football-charts-csv", required=True)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--competition-id", default="it-serie-b")
    parser.add_argument("--season-id", default="it-serie-b:2025-26")
    parser.add_argument("--country", default="Italy")
    parser.add_argument("--league", default="Serie B")
    parser.add_argument(
        "--observations-dir",
        default="data/quarantine/openfootball_2025_26_all/observations",
    )
    parser.add_argument("--espn-crosscheck", action="store_true")
    parser.add_argument("--espn-cache-dir", default="diagnostics/espn_cache")
    args = parser.parse_args()
    report = reconcile_serie_b_history(
        CsvStore(args.data_dir),
        args.football_charts_csv,
        competition_id=args.competition_id,
        season_id=args.season_id,
        country=args.country,
        league=args.league,
        observations_dir=args.observations_dir,
    )
    if args.espn_crosscheck:
        report = crosscheck_kickoff_candidates_with_espn(
            report, cache_dir=args.espn_cache_dir
        )
    path = write_report(report, args.output)
    print(json.dumps({
        "status": "REPORT_WRITTEN",
        "report": str(path),
        "summary": report["summary"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
