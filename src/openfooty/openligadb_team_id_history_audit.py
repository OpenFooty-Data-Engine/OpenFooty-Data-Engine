"""Read-only historical roster audit for OpenLigaDB team ID 356."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
YEARS = (2022, 2023, 2024, 2025, 2026)
TARGET_TEAM_ID = 356
TARGET_SHORTCUTS = {"la1", "ucl", "ere", "ned"}
USER_AGENT = (
    "OpenFootyDataEngine/0.2 (read-only historical team-ID audit; "
    "https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def fetch_json(path: str, *, opener=urlopen, sleeper=time.sleep) -> dict:
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    for attempt in range(3):
        try:
            with opener(request, timeout=25) as response:
                body = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status} for {path}")
                return {
                    "payload": json.loads(body.decode("utf-8")),
                    "body_sha256": hashlib.sha256(body).hexdigest(),
                    "retrieved_at_utc": utc_now(),
                    "http_status": response.status,
                }
        except HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            if attempt == 2:
                raise
            retry_after = error.headers.get("Retry-After")
            wait = (
                float(retry_after)
                if retry_after and retry_after.isdigit()
                else 2**attempt
            )
            sleeper(min(wait, 30))
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            sleeper(2**attempt)
    raise RuntimeError(f"Unable to retrieve {path}")


def _team_projection(team: dict) -> dict:
    return {
        "team_id": team.get("teamId"),
        "team_name": team.get("teamName"),
        "short_name": team.get("shortName"),
        "team_icon_url": team.get("teamIconUrl"),
        "team_group_name": team.get("teamGroupName"),
    }


def _is_target_competition(league: dict) -> bool:
    shortcut = str(league.get("leagueShortcut") or "").casefold()
    name = str(league.get("leagueName") or "").casefold()
    return (
        shortcut in TARGET_SHORTCUTS
        or "laliga" in name
        or "la liga" in name
        or "champions league" in name
        or "eredivisie" in name
    )


def run_history_audit(
    *,
    years=YEARS,
    target_team_id: int = TARGET_TEAM_ID,
    fetcher=fetch_json,
    sleeper=time.sleep,
    delay_seconds: float = 1.2,
) -> dict:
    if delay_seconds < 1.0:
        raise ValueError("delay_seconds must be at least 1.0 for provider fair use")

    year_reports = []
    retrieval_errors = []
    for year in years:
        catalogue_path = f"/getavailableleagues/{year}"
        if delay_seconds:
            sleeper(delay_seconds)
        try:
            catalogue_response = fetcher(catalogue_path)
            catalogue = catalogue_response.get("payload")
            if not isinstance(catalogue, list):
                raise TypeError("Available-leagues endpoint did not return a JSON array")
        except Exception as error:
            retrieval_errors.append({
                "year": year,
                "endpoint": catalogue_path,
                "error": f"{type(error).__name__}: {error}",
            })
            year_reports.append({
                "year": year,
                "catalogue_retrieval_error": f"{type(error).__name__}: {error}",
                "competitions_checked": [],
            })
            continue

        competitions = []
        seen = set()
        for league in catalogue:
            if not isinstance(league, dict) or not _is_target_competition(league):
                continue
            shortcut = str(league.get("leagueShortcut") or "")
            season = str(league.get("leagueSeason") or year)
            key = (shortcut, season)
            if not shortcut or key in seen:
                continue
            seen.add(key)
            roster_path = (
                f"/getavailableteams/{quote(shortcut, safe='')}/"
                f"{quote(season, safe='')}"
            )
            if delay_seconds:
                sleeper(delay_seconds)
            try:
                response = fetcher(roster_path)
                teams = response.get("payload")
                if not isinstance(teams, list):
                    raise TypeError("Team-roster endpoint did not return a JSON array")
                target_teams = [
                    team for team in teams
                    if isinstance(team, dict) and team.get("teamId") == target_team_id
                ]
                named_teams = [
                    team for team in teams
                    if isinstance(team, dict)
                    and any(
                        term in str(team.get("teamName") or "").casefold()
                        for term in ("barcelona", "excelsior")
                    )
                ]
                competitions.append({
                    "league_id": league.get("leagueId"),
                    "league_name": league.get("leagueName"),
                    "league_shortcut": shortcut,
                    "league_season": season,
                    "team_count": len(teams),
                    "roster_sha256": response.get("body_sha256"),
                    "target_team_id_found": bool(target_teams),
                    "target_team_objects": [
                        _team_projection(team) for team in target_teams
                    ],
                    "barcelona_excelsior_named_roster_entries": [
                        _team_projection(team) for team in named_teams
                    ],
                })
            except Exception as error:
                error_row = {
                    "year": year,
                    "league_shortcut": shortcut,
                    "league_season": season,
                    "endpoint": roster_path,
                    "error": f"{type(error).__name__}: {error}",
                }
                retrieval_errors.append(error_row)
                competitions.append({
                    "league_id": league.get("leagueId"),
                    "league_name": league.get("leagueName"),
                    "league_shortcut": shortcut,
                    "league_season": season,
                    "retrieval_error": error_row["error"],
                })
        year_reports.append({
            "year": year,
            "catalogue_rows": len(catalogue),
            "competitions_checked": competitions,
        })

    observations = [
        competition
        for year in year_reports
        for competition in year.get("competitions_checked", [])
        if "retrieval_error" not in competition
    ]
    target_observations = [
        observation for observation in observations
        if observation.get("target_team_id_found")
    ]
    return {
        "probe": "openligadb_team_id_356_historical_roster_audit",
        "observed_at_utc": utc_now(),
        "years_requested": list(years),
        "target_team_id": target_team_id,
        "competitions_checked": len(observations),
        "roster_retrieval_errors": len(retrieval_errors),
        "target_team_id_occurrences": len(target_observations),
        "target_team_id_history": target_observations,
        "year_reports": year_reports,
        "retrieval_errors": retrieval_errors,
        "interpretation_limit": (
            "Historical roster membership can show how OpenLigaDB labelled team "
            "ID 356 in each returned competition-season. It cannot prove the "
            "provider's internal ID creation/reuse history or explain why a "
            "fixture references a team object inconsistent with the official "
            "fixture identity."
        ),
        "safety": {
            "read_only": True,
            "provider_data_modified": False,
            "canonical_mapping_created": False,
            "quarantined_fixtures_released": False,
            "production_activation_authorized": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--delay-seconds", type=float, default=1.2)
    args = parser.parse_args()
    report = run_history_audit(delay_seconds=args.delay_seconds)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "report": str(output),
        "competitions_checked": report["competitions_checked"],
        "target_team_id_occurrences": report["target_team_id_occurrences"],
        "roster_retrieval_errors": report["roster_retrieval_errors"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
