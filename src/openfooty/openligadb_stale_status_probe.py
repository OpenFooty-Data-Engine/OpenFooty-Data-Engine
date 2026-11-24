"""Read-only live recheck of the ten La Liga stale-status match IDs.

The retained 2026-11-17 artifact is immutable evidence. This probe fetches
current season and single-match API representations without modifying data.
"""
from __future__ import annotations

from .source_control import require_source_operation

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
SEASON = 2026
SHORTCUT = "la1"
BASELINE_ARTIFACT_ID = 14327160033
BASELINE_WORKFLOW_RUN_ID = 44079406971
BASELINE_CSV_SHA256 = "5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6"
EXPECTED = {
    85452: {"home": "FC Sevilla", "home_id": 1139, "away": "Deportivo Alaves", "away_id": 4257, "official_score": [0, 0]},
    85449: {"home": "FC Malaga", "home_id": 1284, "away": "Racing Santander", "away_id": 1278, "official_score": [1, 2]},
    85448: {"home": "Espanyol Barcelona", "home_id": 1142, "away": "Deportivo A Coruña", "away_id": 440, "official_score": [0, 0]},
    85453: {"home": "FC Valencia", "home_id": 434, "away": "Real Madrid", "away_id": 1133, "official_score": [0, 3]},
    85447: {"home": "Elche CF", "home_id": 2533, "away": "Real Betis", "away_id": 1804, "official_score": [0, 2]},
    85451: {"home": "Real Sociedad", "home_id": 1275, "away": "Rayo Vallecano", "away_id": 1802, "official_score": [1, 0]},
    85446: {"home": "Celta Vigo", "home_id": 2175, "away": "Levante UD", "away_id": 1803, "official_score": [0, 0]},
    85454: {"home": "FC Villareal", "home_id": 1209, "away": "FC Getafe", "away_id": 1141, "official_score": [2, 0]},
    85450: {"home": "SC Cambuur", "home_id": 1279, "away": "AFC Ajax", "away_id": 1135, "official_score": None},
    85445: {"home": "AZ Alkmaar", "home_id": 355, "away": "Excelsior Rotterdam", "away_id": 356, "official_score": None},
}
USER_AGENT = "OpenFootyDataEngine/0.3 (read-only stale-status audit; https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"


def fetch_json(path: str, *, opener=urlopen):
    require_source_operation("openligadb", "reconciliation")
    request = Request(f"{API_ROOT}{path}", headers={
        "Accept": "application/json", "User-Agent": USER_AGENT,
    })
    with opener(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {path}")
        return json.loads(response.read().decode("utf-8"))


def payload_hash(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def project(match: dict) -> dict:
    team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
    team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
    results = match.get("matchResults") if isinstance(match.get("matchResults"), list) else []
    return {
        "match_id": match.get("matchID"),
        "league_id": match.get("leagueId"),
        "league_name": match.get("leagueName"),
        "league_shortcut": match.get("leagueShortcut"),
        "league_season": match.get("leagueSeason"),
        "kickoff_utc": match.get("matchDateTimeUTC"),
        "finished_flag": match.get("matchIsFinished"),
        "last_update_utc": match.get("lastUpdateDateTime"),
        "team1_id": team1.get("teamId"),
        "team1_name": team1.get("teamName"),
        "team2_id": team2.get("teamId"),
        "team2_name": team2.get("teamName"),
        "results": [
            {
                "result_type_id": row.get("resultTypeID"),
                "result_type_kind": row.get("resultTypeKind"),
                "result_name": row.get("resultName"),
                "home_score": row.get("pointsTeam1"),
                "away_score": row.get("pointsTeam2"),
            }
            for row in results if isinstance(row, dict)
        ],
    }


def run_probe(fetcher=fetch_json, sleeper=time.sleep, delay_seconds: float = 1.1) -> dict:
    observed_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    season_payload = fetcher(f"/getmatchdata/{SHORTCUT}/{SEASON}")
    if not isinstance(season_payload, list):
        raise TypeError("Season endpoint did not return a JSON array")
    season_by_id = {
        row.get("matchID"): row for row in season_payload
        if isinstance(row, dict) and row.get("matchID") is not None
    }
    rows = []
    for match_id, expected in EXPECTED.items():
        if delay_seconds:
            sleeper(delay_seconds)
        try:
            single = fetcher(f"/getmatchdata/{match_id}")
            if not isinstance(single, dict):
                raise TypeError("Single-match endpoint did not return a JSON object")
            single_projection = project(single)
            bulk = season_by_id.get(match_id)
            bulk_projection = project(bulk) if bulk else None
            expected_pair = [expected["home"], expected["away"]]
            actual_pair = [single_projection["team1_name"], single_projection["team2_name"]]
            after90 = [
                [r["home_score"], r["away_score"]]
                for r in single_projection["results"]
                if r["result_type_kind"] == "After90Minutes"
            ]
            official_score = expected["official_score"]
            rows.append({
                "match_id": match_id,
                "expected_pair": expected_pair,
                "actual_pair": actual_pair,
                "ordered_pair_matches_expected": actual_pair == expected_pair,
                "ordered_team_ids_match_baseline": (
                    [single_projection["team1_id"], single_projection["team2_id"]]
                    == [expected["home_id"], expected["away_id"]]
                ),
                "expected_official_score": official_score,
                "provider_after90_scores": after90,
                "provider_after90_score_present": bool(after90),
                "provider_score_matches_official": (
                    after90 == [official_score]
                    if official_score is not None and after90
                    else None
                ),
                "finished_flag": single_projection["finished_flag"],
                "last_update_utc": single_projection["last_update_utc"],
                "season_endpoint_present": bulk_projection is not None,
                "season_single_projection_equal": (
                    bulk_projection == single_projection if bulk_projection else None
                ),
                "single_payload_sha256": payload_hash(single),
                "single_projection": single_projection,
                "season_projection": bulk_projection,
                "retrieval_error": None,
            })
        except Exception as error:
            rows.append({
                "match_id": match_id,
                "expected_pair": [expected["home"], expected["away"]],
                "retrieval_error": f"{type(error).__name__}: {error}",
            })
    successful = [row for row in rows if row.get("retrieval_error") is None]
    genuine = [row for row in successful if EXPECTED[row["match_id"]]["official_score"] is not None]
    return {
        "probe": "openligadb_laliga_stale_status_live_recheck",
        "observed_at_utc": observed_at,
        "read_only": True,
        "baseline": {
            "workflow_run_id": BASELINE_WORKFLOW_RUN_ID,
            "artifact_id": BASELINE_ARTIFACT_ID,
            "csv_sha256": BASELINE_CSV_SHA256,
            "snapshot_retrieved_at": "2026-11-17",
        },
        "season_endpoint_rows": len(season_payload),
        "season_endpoint_unique_match_ids": len(season_by_id),
        "requested_match_ids": list(EXPECTED),
        "retrieved_match_count": len(successful),
        "retrieval_error_count": len(rows) - len(successful),
        "genuine_laliga_rows_retrieved": len(genuine),
        "genuine_laliga_rows_now_finished": sum(row.get("finished_flag") is True for row in genuine),
        "genuine_laliga_rows_still_unfinished": sum(row.get("finished_flag") is False for row in genuine),
        "genuine_laliga_rows_with_after90_scores": sum(bool(row.get("provider_after90_scores")) for row in genuine),
        "genuine_laliga_rows_missing_after90_scores": sum(not row.get("provider_after90_scores") for row in genuine),
        "genuine_laliga_rows_matching_official_score": sum(row.get("provider_score_matches_official") is True for row in genuine),
        "genuine_laliga_rows_with_team_id_pair_matching_baseline": sum(row.get("ordered_team_ids_match_baseline") is True for row in genuine),
        "genuine_laliga_rows_with_fresh_last_update_after_snapshot": sum(
            bool(row.get("last_update_utc") and row["last_update_utc"] > "2026-11-17")
            for row in genuine
        ),
        "season_single_projection_disagreements": [
            row["match_id"] for row in successful
            if row.get("season_single_projection_equal") is False
        ],
        "safety": {
            "provider_data_modified": False,
            "raw_observations_overwritten": False,
            "scores_promoted": False,
            "canonical_mappings_created": False,
            "source_qualification_changed": False,
            "prediction_ready": False,
            "training_use_authorized": True,
            "prediction_use_authorized": True,
            "private_use_permission_basis": "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION",
        },
        "interpretation": (
            "This is a live provider-state recheck of the ten retained IDs. "
            "It does not independently establish score accuracy or explain provider-side causes. "
            "The two foreign-club rows remain contamination evidence, not LALIGA fixtures."
        ),
        "observations": rows,
    }


def configured_delay_seconds() -> float:
    """Read a bounded per-request delay for repeatable live sampling."""
    raw = os.environ.get("OPENLIGADB_PROBE_DELAY_SECONDS", "1.1")
    try:
        delay = float(raw)
    except ValueError as error:
        raise ValueError("OPENLIGADB_PROBE_DELAY_SECONDS must be numeric") from error
    if not 0 <= delay <= 10:
        raise ValueError("OPENLIGADB_PROBE_DELAY_SECONDS must be between 0 and 10")
    return delay


def main() -> int:
    report = run_probe(delay_seconds=configured_delay_seconds())
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["retrieval_error_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
