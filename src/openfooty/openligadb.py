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
DEFAULT_CORRECTION_OVERLAY = Path(__file__).resolve().parents[2] / "data" / "corrections" / "openligadb_epl_2026-11-24.json"

SOURCE_ENDPOINTS = {
    "premier_league": ("pl", f"https://api.openligadb.de/getmatchdata/pl/{SEASON}"),
    "bundesliga": ("bl1", f"https://api.openligadb.de/getmatchdata/bl1/{SEASON}"),
    "bundesliga_2": ("bl2", f"https://api.openligadb.de/getmatchdata/bl2/{SEASON}"),
    "champions_league": ("ucl2026", f"https://api.openligadb.de/getmatchdata/ucl2026/{SEASON}"),
    "europa_league": ("uel2026", f"https://api.openligadb.de/getmatchdata/uel2026/{SEASON}"),
    "conference_league": ("uecl2026", f"https://api.openligadb.de/getmatchdata/uecl2026/{SEASON}"),
}


def _parse_utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("OpenLigaDB matchDateTimeUTC must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _final_score(match_results: list[dict]) -> dict | None:
    candidates = [
        item for item in match_results
        if item.get("resultTypeKind") in {"After90Minutes", "AfterExtraTime", "AfterPenaltyShootout"}
    ]
    if not candidates:
        candidates = [item for item in match_results if item.get("resultTypeID") == 2]
    if not candidates:
        return None
    result = max(candidates, key=lambda item: int(item.get("resultOrderID") or 0))
    return {
        "home": result.get("pointsTeam1"),
        "away": result.get("pointsTeam2"),
        "result_type": result.get("resultTypeKind") or result.get("resultName"),
        "result_order_id": result.get("resultOrderID"),
    }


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
        "match_results": results,
        "goals": goals,
        "last_update_datetime": match.get("lastUpdateDateTime"),
        "result_verification_status": "unverified",
        "correction_applied": False,
    }



def load_correction_overlay(path: str | Path | None = None) -> dict:
    """Load the private, source-linked correction overlay; missing file means no corrections."""
    overlay_path = Path(path) if path is not None else DEFAULT_CORRECTION_OVERLAY
    if not overlay_path.exists():
        return {"schema_version": 1, "corrections": []}
    overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
    if overlay.get("schema_version") != 1 or overlay.get("source_snapshot", {}).get("artifact_id") is None:
        raise ValueError("OpenLigaDB correction overlay has an unsupported schema or missing source snapshot")
    seen_ids = set()
    seen_events = set()
    for correction in overlay.get("corrections", []):
        correction_id = correction.get("correction_id")
        event_id = str(correction.get("source_event_id") or "")
        if not correction_id or not event_id:
            raise ValueError("OpenLigaDB correction requires correction_id and source_event_id")
        if correction.get("source_id") != SOURCE_ID:
            raise ValueError("OpenLigaDB correction source_id does not match")
        if correction_id in seen_ids or event_id in seen_events:
            raise ValueError("OpenLigaDB correction overlay contains duplicate IDs")
        seen_ids.add(correction_id)
        seen_events.add(event_id)
    return overlay


def _score_signature(score: dict | None) -> tuple | None:
    if score is None:
        return None
    return (
        score.get("home"),
        score.get("away"),
        score.get("result_type"),
    )


def apply_correction_overlay(rows: list[dict], overlay: dict) -> tuple[list[dict], dict]:
    """Apply only corrections whose observed provider fields still match; preserve raw values."""
    corrections = {
        str(item["source_event_id"]): item
        for item in overlay.get("corrections", [])
    }
    output = []
    applied = []
    not_applied = []
    for original in rows:
        row = dict(original)
        row["correction_applied"] = False
        correction = corrections.get(str(row.get("source_event_id")))
        if correction is None or row.get("league_shortcut") != "pl":
            output.append(row)
            continue
        observed = correction["observed"]
        observed_matches = (
            row.get("status") == observed.get("status")
            and row.get("match_is_finished") is observed.get("match_is_finished")
            and _score_signature(row.get("full_time_score"))
            == _score_signature(observed.get("full_time_score"))
        )
        if not observed_matches:
            not_applied.append({
                "source_event_id": row["source_event_id"],
                "correction_id": correction["correction_id"],
                "reason": "provider_observation_changed_since_correction_was_authored",
            })
            row["correction_not_applied_reason"] = "provider_observation_changed_since_correction_was_authored"
            output.append(row)
            continue
        row["provider_observed"] = {
            "status": row.get("status"),
            "match_is_finished": row.get("match_is_finished"),
            "full_time_score": row.get("full_time_score"),
        }
        corrected = correction["corrected"]
        row["status"] = corrected["status"]
        row["match_is_finished"] = corrected["match_is_finished"]
        row["full_time_score"] = corrected["full_time_score"]
        row["status_basis"] = "official_external_correction_overlay"
        row["result_verification_status"] = "officially_verified_external"
        row["correction_applied"] = True
        row["correction_id"] = correction["correction_id"]
        row["correction_evidence"] = correction["evidence"]
        row["correction_method"] = correction["correction_method"]
        row["correction_confidence"] = correction.get("confidence")
        applied.append(correction["correction_id"])
        output.append(row)
    return output, {
        "correction_count": len(corrections),
        "applied_count": len(applied),
        "applied_correction_ids": applied,
        "not_applied": not_applied,
    }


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
    correction_overlay_path: str | Path | None = None,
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
    correction_overlay = load_correction_overlay(correction_overlay_path)
    correction_overlay_hash = hashlib.sha256(
        json.dumps(correction_overlay, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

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
        rows, correction_summary = apply_correction_overlay(rows, correction_overlay)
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
                "correction_applied_count": sum(item["correction_applied"] for item in rows),
                "correction_not_applied_count": len(correction_summary["not_applied"]),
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
        "correction_overlay": {
            "path": str(correction_overlay_path or DEFAULT_CORRECTION_OVERLAY),
            "sha256": correction_overlay_hash,
            "correction_count": len(correction_overlay.get("corrections", [])),
            "applied_count": sum(item["correction_applied"] for item in normalized),
            "applied_correction_ids": [item["correction_id"] for item in normalized if item.get("correction_applied")],
            "not_applied": [
                {"source_event_id": item["source_event_id"], "reason": item["correction_not_applied_reason"]}
                for item in normalized if item.get("correction_not_applied_reason")
            ],
            "raw_provider_payloads_mutated": False,
        },
        "canonical_ingestion": False,
        "prediction_use_authorized": True,
        "training_use_authorized": True,
        "private_model_use_policy": "public_accessibility_blanket_permission",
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
        "canonical_ingestion": False,
        "prediction_use_authorized": True,
        "training_use_authorized": True,
        "private_model_use_policy": "public_accessibility_blanket_permission",
        "correction_overlay_applied_count": sum(item["correction_applied"] for item in normalized),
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
