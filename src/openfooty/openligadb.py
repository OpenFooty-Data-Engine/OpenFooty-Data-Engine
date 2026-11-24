"""Quarantined fixture/result collection from the independent OpenLigaDB community API."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

from . import source_control

SOURCE_ID = "openligadb"
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 25
SEASON = 2026
CORRECTION_OVERLAY_PATH = Path(__file__).resolve().parents[2] / "data" / "corrections" / "openligadb_corrections_2026-11-24.json"

SOURCE_ENDPOINTS = {
    "premier_league": ("pl", f"https://api.openligadb.de/getmatchdata/pl/{SEASON}"),
    "bundesliga": ("bl1", f"https://api.openligadb.de/getmatchdata/bl1/{SEASON}"),
    "bundesliga_2": ("bl2", f"https://api.openligadb.de/getmatchdata/bl2/{SEASON}"),
    "champions_league": ("ucl", f"https://api.openligadb.de/getmatchdata/ucl/{SEASON}"),
    "europa_league": ("uel2026", f"https://api.openligadb.de/getmatchdata/uel2026/{SEASON}"),
    "conference_league": ("uecl2026", f"https://api.openligadb.de/getmatchdata/uecl2026/{SEASON}"),
}


def _parse_utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("OpenLigaDB matchDateTimeUTC must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _result_quality_flags(match_results: list[dict]) -> list[str]:
    """Expose duplicate/conflicting result kinds without silently selecting a row."""
    by_kind: dict[str, list[dict]] = {}
    flags: list[str] = []
    for item in match_results:
        kind = item.get("resultTypeKind")
        if not kind:
            flags.append("result_type_kind_missing")
            continue
        by_kind.setdefault(str(kind), []).append(item)
    for kind, items in by_kind.items():
        if len(items) < 2:
            continue
        flags.append(f"duplicate_result_kind:{kind}")
        scores = {
            (item.get("pointsTeam1"), item.get("pointsTeam2"))
            for item in items
        }
        if len(scores) > 1:
            flags.append(f"conflicting_duplicate_result_kind:{kind}")
    return sorted(set(flags))


def _score_for_kind(match_results: list[dict], result_kind: str) -> dict | None:
    candidates = [item for item in match_results if item.get("resultTypeKind") == result_kind]
    if not candidates:
        return None
    scores = {(item.get("pointsTeam1"), item.get("pointsTeam2")) for item in candidates}
    if len(scores) != 1:
        return None
    result = max(candidates, key=lambda item: int(item.get("resultOrderID") or 0))
    return {
        "home": result.get("pointsTeam1"),
        "away": result.get("pointsTeam2"),
        "result_type": result_kind,
        "result_order_id": result.get("resultOrderID"),
    }


def _final_score(match_results: list[dict]) -> dict | None:
    """Return an unambiguous regulation-time score only; never substitute ET/penalties."""
    return _score_for_kind(match_results, "After90Minutes")


def _half_time_score(match_results: list[dict]) -> dict | None:
    """Return a halftime score only when duplicate provider rows agree."""
    return _score_for_kind(match_results, "HalfTime")


def normalize_match(match: dict, *, expected_shortcut: str) -> dict:
    """Validate and normalize one OpenLigaDB match without filling missing values."""
    required = ("matchID", "matchDateTimeUTC", "leagueShortcut", "leagueSeason", "team1", "team2", "matchIsFinished")
    missing = [field for field in required if field not in match]
    if missing:
        raise ValueError(f"OpenLigaDB match is missing required fields: {missing}")
    if not isinstance(match["matchID"], int):
        raise ValueError("OpenLigaDB matchID must be an integer")
    if str(match["leagueShortcut"]).casefold() != expected_shortcut.casefold():
        raise ValueError("OpenLigaDB league shortcut does not match endpoint scope")
    if int(match["leagueSeason"]) != SEASON:
        raise ValueError("OpenLigaDB season does not match endpoint scope")
    for side in ("team1", "team2"):
        team = match.get(side)
        if not isinstance(team, dict) or not team.get("teamId") or not team.get("teamName"):
            raise ValueError(f"OpenLigaDB {side} identity is incomplete")
    if match["team1"]["teamId"] == match["team2"]["teamId"]:
        raise ValueError("OpenLigaDB match has identical home and away team IDs")
    if not isinstance(match["matchIsFinished"], bool):
        raise ValueError("OpenLigaDB matchIsFinished must be boolean")
    kickoff_utc = _parse_utc(str(match["matchDateTimeUTC"]))
    results = match.get("matchResults") or []
    goals = match.get("goals") or []
    if not isinstance(results, list) or not isinstance(goals, list):
        raise ValueError("OpenLigaDB result and goal collections must be arrays")
    return {
        "source_id": SOURCE_ID,
        "source_event_id": str(match["matchID"]),
        "league_id": match.get("leagueId"),
        "league_name": match.get("leagueName"),
        "league_shortcut": match["leagueShortcut"],
        "season": int(match["leagueSeason"]),
        "matchday": (match.get("group") or {}).get("groupOrderID"),
        "matchday_name": (match.get("group") or {}).get("groupName"),
        "home_team_id": str(match["team1"]["teamId"]),
        "home_team": match["team1"]["teamName"],
        "away_team_id": str(match["team2"]["teamId"]),
        "away_team": match["team2"]["teamName"],
        "kickoff_local": match.get("matchDateTime"),
        "timezone_id": match.get("timeZoneID"),
        "kickoff_utc": kickoff_utc,
        "status": "completed" if match["matchIsFinished"] else "unknown",
        "status_basis": (
            "match_is_finished_true"
            if match["matchIsFinished"]
            else "match_is_finished_false_status_unclassified"
        ),
        "match_is_finished": match["matchIsFinished"],
        "full_time_score": _final_score(results) if match["matchIsFinished"] else None,
        "half_time_score": _half_time_score(results) if match["matchIsFinished"] else None,
        "result_quality_flags": _result_quality_flags(results),
        "match_results": results,
        "goals": goals,
        "last_update_datetime": match.get("lastUpdateDateTime"),
    }



def apply_correction_overlay(
    rows: list[dict], *, overlay_path: str | Path = CORRECTION_OVERLAY_PATH
) -> list[dict]:
    """Attach independently evidenced private model features without rewriting source observations."""
    overlay = json.loads(Path(overlay_path).read_text(encoding="utf-8"))
    if overlay.get("schema_version") != 1 or overlay.get("source_id") != SOURCE_ID:
        raise ValueError("Unsupported OpenLigaDB correction overlay")
    corrections = overlay.get("corrections")
    if not isinstance(corrections, list):
        raise ValueError("OpenLigaDB correction overlay must contain a corrections array")
    by_id = {str(item["source_event_id"]): item for item in corrections}
    if len(by_id) != len(corrections):
        raise ValueError("OpenLigaDB correction overlay contains duplicate source event IDs")
    for row in rows:
        row["model_feature_status"] = row["status"]
        row["model_feature_kickoff_utc"] = row.get("kickoff_utc")
        row["model_feature_score"] = row["full_time_score"]
        row["model_feature_half_time_score"] = row.get("half_time_score")
        row["model_feature_correction"] = None
        row["model_feature_quality_flags"] = list(row.get("result_quality_flags") or [])
        correction = by_id.get(str(row["source_event_id"]))
        if correction is None:
            continue
        if row["league_shortcut"] != correction["league_shortcut"]:
            raise ValueError(f"Correction competition mismatch for OpenLigaDB event {row['source_event_id']}")
        if row["home_team"] != correction["home_team"] or row["away_team"] != correction["away_team"]:
            raise ValueError(f"Correction fixture identity mismatch for OpenLigaDB event {row['source_event_id']}")
        if correction.get("model_feature_status"):
            row["model_feature_status"] = correction["model_feature_status"]
        if correction.get("kickoff_utc"):
            row["model_feature_kickoff_utc"] = correction["kickoff_utc"]
        if "home_score" in correction and "away_score" in correction:
            row["model_feature_score"] = {
                "home": correction["home_score"],
                "away": correction["away_score"],
                "result_type": correction.get("result_type", "After90Minutes"),
                "result_order_id": None,
            }
        if "home_half_time_score" in correction and "away_half_time_score" in correction:
            row["model_feature_half_time_score"] = {
                "home": correction["home_half_time_score"],
                "away": correction["away_half_time_score"],
                "result_type": "HalfTime",
                "result_order_id": None,
            }
        resolved_flags = set(correction.get("resolved_quality_flags") or [])
        row["model_feature_quality_flags"] = [
            flag for flag in row["model_feature_quality_flags"] if flag not in resolved_flags
        ]
        row["model_feature_correction"] = {
            "correction_id": correction["correction_id"],
            "basis": correction["basis"],
            "source_urls": correction["source_urls"],
            "verified_at_utc": overlay["generated_at_utc"],
            "resolved_quality_flags": sorted(resolved_flags),
        }
    return rows


def _fetch(url: str, *, opener: Callable = urlopen) -> tuple[int, bytes, dict]:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with opener(request, timeout=TIMEOUT_SECONDS) as response:
        return (
            getattr(response, "status", response.getcode()),
            response.read(),
            dict(response.headers.items()),
        )


def collect_seasons(
    output_dir: str | Path,
    *,
    control_path: str | Path | None = None,
    opener: Callable = urlopen,
    retrieved_at: datetime | None = None,
) -> dict:
    """Collect supported 2026/27 competitions to quarantine, never canonical storage."""
    control = control_path or source_control.CONFIG_PATH
    source_control.require_source_operation(SOURCE_ID, "quarantine_collection", path=control)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    retrieved_at = retrieved_at or datetime.now(timezone.utc)
    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    retrieved_at = retrieved_at.astimezone(timezone.utc)
    now = retrieved_at.isoformat().replace("+00:00", "Z")
    normalized: list[dict] = []
    summaries: list[dict] = []

    for name, (shortcut, url) in SOURCE_ENDPOINTS.items():
        source_control.require_source_operation(SOURCE_ID, "quarantine_collection", path=control)
        status, body, headers = _fetch(url, opener=opener)
        if status != 200:
            raise RuntimeError(f"OpenLigaDB {name} endpoint returned HTTP {status}")
        payload = json.loads(body.decode("utf-8"))
        if not isinstance(payload, list) or not payload:
            raise ValueError(f"OpenLigaDB {name} endpoint returned no match records")
        raw_path = output / f"openligadb_{name}.raw"
        raw_path.write_bytes(body)
        raw_hash = hashlib.sha256(body).hexdigest()
        rows = [normalize_match(item, expected_shortcut=shortcut) for item in payload]
        ids = [item["source_event_id"] for item in rows]
        if len(ids) != len(set(ids)):
            raise ValueError(f"OpenLigaDB {name} contains duplicate match IDs")
        completed = sum(item["match_is_finished"] for item in rows)
        for row in rows:
            kickoff = datetime.fromisoformat(row["kickoff_utc"].replace("Z", "+00:00"))
            row["future_kickoff_candidate"] = (
                not row["match_is_finished"] and kickoff > retrieved_at
            )
            row["future_kickoff_candidate_basis"] = (
                "kickoff_utc_after_retrieval_and_match_is_finished_false"
            )
        not_finished = len(rows) - completed
        future_candidates = sum(row["future_kickoff_candidate"] for row in rows)
        summaries.append(
            {
                "competition": name,
                "league_shortcut": shortcut,
                "record_count": len(rows),
                "unique_match_ids": len(set(ids)),
                "duplicate_match_ids": len(ids) - len(set(ids)),
                "completed_count": completed,
                "not_finished_count": not_finished,
                "unknown_status_count": not_finished,
                "future_kickoff_candidate_count": future_candidates,
                "past_or_current_not_finished_count": not_finished - future_candidates,
                "score_record_count": sum(item["full_time_score"] is not None for item in rows),
                "goal_record_count": sum(bool(item["goals"]) for item in rows),
                "raw_file": raw_path.name,
                "raw_sha256": raw_hash,
                "response_headers": headers,
            }
        )
        for row in rows:
            row["retrieved_at_utc"] = now
            row["raw_sha256"] = raw_hash
            row["source_url"] = url
            normalized.append(row)

    normalized = apply_correction_overlay(normalized)
    all_event_ids = [row["source_event_id"] for row in normalized]
    if len(all_event_ids) != len(set(all_event_ids)):
        raise ValueError("OpenLigaDB match IDs are not globally unique across collected competitions")
    report = {
        "report_id": "openligadb_quarantine_collection",
        "generated_at_utc": now,
        "source_id": SOURCE_ID,
        "source_identity": {
            "publisher": "OpenLigaDB",
            "collection_method": "registered users manually enter and maintain match data",
            "publisher_states_no_third_party_database_imports": True,
            "editorial_review": False,
            "independence_from_sportsapipro": "unresolved",
        },
        "season": SEASON,
        "competition_count": len(summaries),
        "fixture_count": len(normalized),
        "unique_source_event_ids": len(set(all_event_ids)),
        "fixture_status_semantics": {
            "completed": "matchIsFinished=true",
            "unknown": "matchIsFinished=false; scheduled/postponed/cancelled/live are not distinguished by the observed API fields",
            "future_kickoff_candidate": "kickoff_utc is after retrieved_at_utc and matchIsFinished=false; this is not a confirmed scheduled status",
        },
        "competitions": summaries,
        "fixtures": normalized,
        "private_use_permission": "PERMITTED_BY_PROJECT_OWNER_POLICY",
        "internal_canonical_ingestion_permitted_by_project_policy": True,
        "training_use_permitted_by_project_policy": True,
        "prediction_use_permitted_by_project_policy": True,
        "redistribution_authorized": False,
        "canonical_ingestion_executed": False,
        "training_use_executed": False,
        "prediction_use_executed": False,
        "record_level_quality_gate_required": True,
        "storage_boundary": "quarantine_only",
    }
    (output / "fixtures.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return {
        "source_id": SOURCE_ID,
        "decision": "QUARANTINE_COLLECTION_CAPTURED",
        "competition_count": len(summaries),
        "fixture_count": len(normalized),
        "unique_source_event_ids": report["unique_source_event_ids"],
        "completed_count": sum(item["completed_count"] for item in summaries),
        "not_finished_count": sum(item["not_finished_count"] for item in summaries),
        "future_kickoff_candidate_count": sum(item["future_kickoff_candidate_count"] for item in summaries),
        "unknown_status_count": sum(item["unknown_status_count"] for item in summaries),
        "private_use_permission": "PERMITTED_BY_PROJECT_OWNER_POLICY",
        "internal_canonical_ingestion_permitted_by_project_policy": True,
        "training_use_permitted_by_project_policy": True,
        "prediction_use_permitted_by_project_policy": True,
        "redistribution_authorized": False,
        "canonical_ingestion_executed": False,
        "training_use_executed": False,
        "prediction_use_executed": False,
        "record_level_quality_gate_required": True,
        "output": str(output / "fixtures.json"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--control-file", type=Path)
    args = parser.parse_args()
    print(json.dumps(collect_seasons(args.output_dir, control_path=args.control_file), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
