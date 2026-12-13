"""Read-only OpenLigaDB result-type and FIFA penalty-match detail audit."""

from __future__ import annotations

from .source_control import require_source_operation

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
WORLD_CUP_SHORTCUT = "wm26"
WORLD_CUP_SEASON = 2026
PENALTY_MATCH_IDS = (82101, 82102, 82112, 82134)
USER_AGENT = (
    "OpenFootyDataEngine/0.2 (read-only FIFA penalty audit; "
    "https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def fetch_json(path: str, *, opener=urlopen) -> dict:
    require_source_operation("openligadb", "reconciliation")
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with opener(request, timeout=20) as response:
        body = response.read()
        return {
            "transport": {
                "http_status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "retrieved_at_utc": utc_now(),
                "body_sha256": hashlib.sha256(body).hexdigest(),
            },
            "payload": json.loads(body.decode("utf-8")),
        }


def run_audit(*, fetcher=fetch_json, sleeper=time.sleep, delay_seconds: float = 1.2) -> dict:
    result_types_response = fetcher("/getresulttypes")
    leagues_response = fetcher(f"/getavailableleagues/{WORLD_CUP_SEASON}")
    leagues = leagues_response["payload"]
    matching_leagues = [
        league for league in leagues
        if isinstance(league, dict)
        and league.get("leagueShortcut") == WORLD_CUP_SHORTCUT
    ]
    if len(matching_leagues) != 1:
        raise ValueError(
            f"Expected one {WORLD_CUP_SHORTCUT} league in {WORLD_CUP_SEASON}; "
            f"found {len(matching_leagues)}"
        )
    league = matching_leagues[0]
    league_id = league["leagueId"]

    if delay_seconds:
        sleeper(delay_seconds)
    result_info_response = fetcher(f"/getresultinfos/{league_id}")

    match_details = []
    retrieval_errors = []
    for index, match_id in enumerate(PENALTY_MATCH_IDS):
        if delay_seconds:
            sleeper(delay_seconds)
        endpoint = f"/getmatchdata/{match_id}"
        try:
            response = fetcher(endpoint)
            payload = response["payload"]
            if not isinstance(payload, dict) or payload.get("matchID") != match_id:
                raise ValueError(f"Unexpected single-match payload for {match_id}")
            match_details.append({
                "provider_match_id": match_id,
                "endpoint": endpoint,
                "transport": response["transport"],
                "payload": payload,
            })
        except Exception as error:
            retrieval_errors.append({
                "provider_match_id": match_id,
                "endpoint": endpoint,
                "error": f"{type(error).__name__}: {error}",
            })

    return {
        "audit": "openligadb_fifa_2026_penalty_result_detail_audit",
        "observed_at_utc": utc_now(),
        "read_only": True,
        "world_cup_league": league,
        "result_types_transport": result_types_response["transport"],
        "global_result_types": result_types_response["payload"],
        "league_result_info_transport": result_info_response["transport"],
        "league_result_info": result_info_response["payload"],
        "match_details": match_details,
        "match_detail_retrieval_errors": retrieval_errors,
        "summary": {
            "penalty_matches_requested": len(PENALTY_MATCH_IDS),
            "penalty_match_details_retrieved": len(match_details),
            "retrieval_errors": len(retrieval_errors),
            "all_four_details_retrieved": len(match_details) == 4,
        },
        "interpretation_limit": (
            "This audit preserves OpenLigaDB's source-native result types and "
            "match-detail payloads. It does not overwrite provider scores, infer "
            "regulation-time semantics for Unknown, or promote any result."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--delay-seconds", type=float, default=1.2)
    args = parser.parse_args()
    report = run_audit(delay_seconds=args.delay_seconds)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"report": str(output), **report["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
