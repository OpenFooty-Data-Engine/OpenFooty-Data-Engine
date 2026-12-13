"""Read-only cross-competition provenance probe for an OpenLigaDB team ID."""

from __future__ import annotations

from .source_control import require_source_operation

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
SEASON = 2026
TARGET_TEAM_ID = 356
USER_AGENT = (
    "OpenFootyDataEngine/0.2 (read-only team-ID provenance probe; "
    "https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def fetch_json(path: str, *, opener=urlopen, sleeper=time.sleep) -> dict:
    """Fetch one public endpoint with bounded retry and retain the body hash."""
    require_source_operation("openligadb", "reconciliation")
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    for attempt in range(3):
        try:
            with opener(request, timeout=30) as response:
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


def _match_projection(match: dict) -> dict:
    team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
    team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
    results = match.get("matchResults")
    if not isinstance(results, list):
        results = []
    return {
        "match_id": match.get("matchID"),
        "kickoff_utc": match.get("matchDateTimeUTC"),
        "finished": match.get("matchIsFinished"),
        "team1": _team_projection(team1),
        "team2": _team_projection(team2),
        "match_results": results,
        "last_update_utc": match.get("lastUpdateDateTime"),
    }


def run_probe(
    *,
    season: int = SEASON,
    target_team_id: int = TARGET_TEAM_ID,
    fetcher=fetch_json,
    sleeper=time.sleep,
    delay_seconds: float = 1.2,
    include_match_details: bool = False,
) -> dict:
    """Enumerate all catalogue rosters for one season, then inspect target-ID matches."""
    if delay_seconds < 1.0:
        raise ValueError("delay_seconds must be at least 1.0 for provider fair use")

    catalogue_response = fetcher(f"/getavailableleagues/{season}")
    catalogue = catalogue_response.get("payload")
    if not isinstance(catalogue, list):
        raise TypeError("Available-leagues endpoint did not return a JSON array")

    roster_observations = []
    target_occurrences = []
    named_team_occurrences = []
    retrieval_errors = []
    seen = set()

    for league in catalogue:
        if not isinstance(league, dict):
            continue
        shortcut = str(league.get("leagueShortcut") or "")
        league_season = str(league.get("leagueSeason") or season)
        league_id = league.get("leagueId")
        key = (shortcut, league_season)
        if not shortcut or key in seen:
            continue
        seen.add(key)
        if delay_seconds:
            sleeper(delay_seconds)
        roster_path = (
            f"/getavailableteams/{quote(shortcut, safe='')}/"
            f"{quote(league_season, safe='')}"
        )
        try:
            response = fetcher(roster_path)
            teams = response.get("payload")
            if not isinstance(teams, list):
                raise TypeError("Team-roster endpoint did not return a JSON array")
        except Exception as error:  # keep the complete failure ledger
            retrieval_errors.append({
                "endpoint": roster_path,
                "error": f"{type(error).__name__}: {error}",
            })
            continue

        roster_observations.append({
            "league_id": league_id,
            "league_name": league.get("leagueName"),
            "league_shortcut": shortcut,
            "league_season": league_season,
            "team_count": len(teams),
            "team_roster_sha256": response.get("body_sha256"),
            "retrieved_at_utc": response.get("retrieved_at_utc"),
        })

        target_teams = [
            team for team in teams
            if isinstance(team, dict) and team.get("teamId") == target_team_id
        ]
        for team in teams:
            if not isinstance(team, dict):
                continue
            name = str(team.get("teamName") or "").casefold()
            if "barcelona" in name or "excelsior" in name:
                named_team_occurrences.append({
                    "league_id": league_id,
                    "league_name": league.get("leagueName"),
                    "league_shortcut": shortcut,
                    "league_season": league_season,
                    "team": _team_projection(team),
                })

        if not target_teams:
            continue

        occurrence = {
            "league_id": league_id,
            "league_name": league.get("leagueName"),
            "league_shortcut": shortcut,
            "league_season": league_season,
            "team_objects": [_team_projection(team) for team in target_teams],
            "match_endpoint": (
                f"/getmatchdata/{quote(shortcut, safe='')}/"
                f"{quote(league_season, safe='')}"
            ),
            "match_payload_sha256": None,
            "matches_involving_target_id": [],
            "match_retrieval_error": None,
        }
        if delay_seconds:
            sleeper(delay_seconds)
        try:
            match_response = fetcher(occurrence["match_endpoint"])
            matches = match_response.get("payload")
            if not isinstance(matches, list):
                raise TypeError("Season match endpoint did not return a JSON array")
            occurrence["match_payload_sha256"] = match_response.get("body_sha256")
            target_matches = [
                match for match in matches
                if isinstance(match, dict)
                and any(
                    isinstance(match.get(team_key), dict)
                    and match[team_key].get("teamId") == target_team_id
                    for team_key in ("team1", "team2")
                )
            ]
            occurrence["matches_involving_target_id"] = [
                _match_projection(match) for match in target_matches
            ]
            occurrence["match_details"] = []
            if include_match_details and shortcut in {"la1", "ucl", "ucl2026"}:
                for match in target_matches:
                    match_id = match.get("matchID")
                    if match_id is None:
                        continue
                    if delay_seconds:
                        sleeper(delay_seconds)
                    detail_endpoint = f"/getmatchdata/{quote(str(match_id), safe='')}"
                    try:
                        detail_response = fetcher(detail_endpoint)
                        detail_payload = detail_response.get("payload")
                        if isinstance(detail_payload, list):
                            detail_matches = [
                                item for item in detail_payload
                                if isinstance(item, dict)
                                and str(item.get("matchID")) == str(match_id)
                            ]
                            if len(detail_matches) != 1:
                                raise ValueError(
                                    f"Expected one detail row for {match_id}; "
                                    f"found {len(detail_matches)}"
                                )
                            detail_payload = detail_matches[0]
                        if (
                            not isinstance(detail_payload, dict)
                            or str(detail_payload.get("matchID")) != str(match_id)
                        ):
                            raise ValueError(
                                f"Single-match endpoint returned unexpected payload "
                                f"for {match_id}"
                            )
                        occurrence["match_details"].append({
                            "match_id": match_id,
                            "detail_body_sha256": detail_response.get("body_sha256"),
                            "retrieved_at_utc": detail_response.get("retrieved_at_utc"),
                            "payload": detail_payload,
                        })
                    except Exception as error:
                        detail_error = {
                            "endpoint": detail_endpoint,
                            "error": f"{type(error).__name__}: {error}",
                        }
                        retrieval_errors.append(detail_error)
                        occurrence.setdefault("detail_retrieval_errors", []).append(
                            detail_error
                        )
        except Exception as error:
            occurrence["match_retrieval_error"] = (
                f"{type(error).__name__}: {error}"
            )
            retrieval_errors.append({
                "endpoint": occurrence["match_endpoint"],
                "error": occurrence["match_retrieval_error"],
            })
        target_occurrences.append(occurrence)

    return {
        "probe": "openligadb_cross_competition_team_id_provenance",
        "observed_at_utc": utc_now(),
        "season_filter": season,
        "target_team_id": target_team_id,
        "catalogue_rows": len(catalogue),
        "unique_competition_seasons_checked": len(roster_observations),
        "roster_retrieval_errors": len(retrieval_errors),
        "target_team_id_occurrence_count": len(target_occurrences),
        "target_team_id_occurrences": target_occurrences,
        "match_details_requested": include_match_details,
        "match_details_retrieved": sum(
            len(item.get("match_details", [])) for item in target_occurrences
        ),
        "named_team_occurrences": named_team_occurrences,
        "roster_observations": roster_observations,
        "retrieval_errors": retrieval_errors,
        "interpretation_limit": (
            "This is a current-season catalogue/roster cross-check only. It can "
            "identify all current-season roster occurrences returned by the "
            "catalogue, but it cannot establish historical ID reuse, the "
            "provider's internal write history, or the original cause of any "
            "incorrect match-to-team association."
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
    parser.add_argument("--season", type=int, default=SEASON)
    parser.add_argument("--target-team-id", type=int, default=TARGET_TEAM_ID)
    parser.add_argument("--delay-seconds", type=float, default=1.2)
    parser.add_argument("--include-match-details", action="store_true")
    args = parser.parse_args()

    report = run_probe(
        season=args.season,
        target_team_id=args.target_team_id,
        delay_seconds=args.delay_seconds,
        include_match_details=args.include_match_details,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "report": str(output),
        "catalogue_rows": report["catalogue_rows"],
        "competition_seasons_checked": report["unique_competition_seasons_checked"],
        "target_team_id_occurrences": report["target_team_id_occurrence_count"],
        "match_details_retrieved": report["match_details_retrieved"],
        "retrieval_errors": report["roster_retrieval_errors"],
        "read_only": report["safety"]["read_only"],
    }, indent=2))
    return 0 if not report["retrieval_errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
