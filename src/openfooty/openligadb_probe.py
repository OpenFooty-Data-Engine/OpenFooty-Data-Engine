"""Read-only qualification probe for OpenLigaDB's keyless public API.

This module does not ingest or normalize provider data. It inventories selected
2026/27 league-season payloads and reports source-native identifiers and
freshness indicators for human review before any adapter is approved.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
SEASON = 2026
CANDIDATE_SHORTCUTS = ("pl", "la1", "bl1", "it1", "fr1", "nl1", "pt1")
USER_AGENT = "OpenFootyDataEngine/0.1 (read-only source qualification; contact: project maintainers)"


def fetch_json(path: str, *, timeout: int = 20):
    """Fetch one public JSON endpoint with a descriptive User-Agent."""
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Unexpected HTTP status {response.status} for {path}")
        return json.loads(response.read().decode("utf-8"))


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def summarize_league(league: dict, matches: list, *, observed_at_utc: str) -> dict:
    """Summarize only explicit provider fields; never infer missing scores/times."""
    finished = [match for match in matches if match.get("MatchIsFinished") is True]
    finished_with_result_rows = [
        match for match in finished
        if isinstance(match.get("MatchResults"), list) and match["MatchResults"]
    ]
    dated_finished = [
        (parsed, match)
        for match in finished
        if (parsed := _parse_datetime(match.get("MatchDateTimeUTC"))) is not None
    ]
    latest_finished = max(dated_finished, key=lambda item: item[0]) if dated_finished else None
    future_utc = datetime.now(timezone.utc)
    upcoming = [
        match for match in matches
        if (kickoff := _parse_datetime(match.get("MatchDateTimeUTC"))) is not None
        and kickoff > future_utc
        and match.get("MatchIsFinished") is not True
    ]
    return {
        "league_id": league.get("LeagueId"),
        "league_name": league.get("LeagueName"),
        "league_shortcut": league.get("LeagueShortcut"),
        "league_season": league.get("LeagueSeason"),
        "match_rows": len(matches),
        "finished_flag_rows": len(finished),
        "finished_with_result_rows": len(finished_with_result_rows),
        "upcoming_rows_with_explicit_utc_kickoff": len(upcoming),
        "latest_finished_match_utc": (
            latest_finished[0].isoformat().replace("+00:00", "Z")
            if latest_finished else None
        ),
        "latest_finished_match_last_update": (
            latest_finished[1].get("LastUpdateDateTime") if latest_finished else None
        ),
        "sample_match_ids": [
            match.get("MatchID") for match in matches[:5]
            if match.get("MatchID") is not None
        ],
        "timezone_missing_or_unparseable_rows": sum(
            1 for match in matches
            if _parse_datetime(match.get("MatchDateTimeUTC")) is None
        ),
        "observed_at_utc": observed_at_utc,
        "status": "probe_only_not_validated",
    }


def run_probe(fetcher=fetch_json) -> dict:
    """Read the season catalogue and selected league payloads once each."""
    observed_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    catalogue = fetcher(f"/getavailableleagues/{SEASON}")
    if not isinstance(catalogue, list):
        raise TypeError("OpenLigaDB league catalogue must be a JSON array")

    by_shortcut = {
        str(item.get("LeagueShortcut", "")).casefold(): item
        for item in catalogue
        if isinstance(item, dict)
    }
    reports = []
    unavailable = []
    errors = []
    for shortcut in CANDIDATE_SHORTCUTS:
        league = by_shortcut.get(shortcut)
        if league is None:
            unavailable.append(shortcut)
            continue
        try:
            matches = fetcher(f"/getmatchdata/{shortcut}/{SEASON}")
            if not isinstance(matches, list):
                raise TypeError("match endpoint must return a JSON array")
            reports.append(
                summarize_league(league, matches, observed_at_utc=observed_at)
            )
        except (HTTPError, URLError, TimeoutError, RuntimeError, TypeError, ValueError) as error:
            errors.append({"league_shortcut": shortcut, "error": str(error)})

    return {
        "probe": "openligadb_read_only_qualification",
        "season_start_year": SEASON,
        "api_root": API_ROOT,
        "observed_at_utc": observed_at,
        "catalogue_rows": len(catalogue),
        "candidate_shortcuts": list(CANDIDATE_SHORTCUTS),
        "available_candidate_shortcuts": [
            row["league_shortcut"] for row in reports
        ],
        "unavailable_candidate_shortcuts": unavailable,
        "league_reports": reports,
        "errors": errors,
        "decision": "discovered_only_requires_independent_reconciliation",
        "limitations": [
            "Community-entered data is not editorially reviewed.",
            "Provider terms disclaim accuracy, completeness, and timeliness guarantees.",
            "A finished flag or result row is not an independently verified score.",
            "No source activation, canonical identity mapping, or prediction use is authorized by this probe.",
        ],
    }


def main() -> int:
    try:
        report = run_probe()
    except (HTTPError, URLError, TimeoutError, RuntimeError, TypeError, ValueError) as error:
        print(json.dumps({"probe": "openligadb_read_only_qualification", "error": str(error)}))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
