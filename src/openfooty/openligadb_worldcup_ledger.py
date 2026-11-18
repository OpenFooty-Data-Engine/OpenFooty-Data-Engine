"""Read-only OpenLigaDB World Cup result-semantics ledger."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
SHORTCUT = "wm26"
SEASON = 2026
EXPECTED_MATCHES = 104
USER_AGENT = "OpenFootyDataEngine/0.1 (read-only qualification)"


def fetch_matches():
    request = Request(
        f"{API_ROOT}/getmatchdata/{SHORTCUT}/{SEASON}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from OpenLigaDB")
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list):
        raise TypeError("World Cup endpoint did not return a JSON array")
    return payload


def build_ledger(matches: list[dict], retrieved_at_utc: str) -> dict:
    rows, seen, duplicates = [], set(), []
    for match in matches:
        if not isinstance(match, dict):
            continue
        match_id = match.get("matchID")
        if match_id is not None:
            key = str(match_id)
            if key in seen:
                duplicates.append(key)
            seen.add(key)
        t1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
        t2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
        raw = match.get("matchResults")
        if not isinstance(raw, list):
            raw = []
        result_rows = []
        for result in raw:
            if not isinstance(result, dict):
                continue
            result_rows.append({
                "result_type_id": result.get("resultTypeID"),
                "result_row_id": result.get("resultID"),
                "result_order_id": result.get("resultOrderID"),
                "result_name": result.get("resultName"),
                "result_type_kind": result.get("resultTypeKind") or "Unknown",
                "points_team1": result.get("pointsTeam1"),
                "points_team2": result.get("pointsTeam2"),
            })
        unknown = [r for r in result_rows if r["result_type_kind"] == "Unknown"]
        progression_hint = None
        ordered = [r["result_order_id"] for r in unknown
                   if isinstance(r["result_order_id"], (int, float))]
        if ordered:
            highest = max(ordered)
            candidates = [r for r in unknown if r["result_order_id"] == highest]
            if len(candidates) == 1:
                progression_hint = {
                    "basis": "highest_order_unknown_result",
                    "result_order_id": highest,
                    "points_team1": candidates[0]["points_team1"],
                    "points_team2": candidates[0]["points_team2"],
                    "semantic_status": "provider_progression_hint_only",
                }
        rows.append({
            "provider": "openligadb",
            "league_shortcut": SHORTCUT,
            "season": SEASON,
            "provider_match_id": match_id,
            "kickoff_utc": match.get("matchDateTimeUTC"),
            "finished_flag": match.get("matchIsFinished"),
            "team1_id": t1.get("teamId"),
            "team1_name": t1.get("teamName"),
            "team2_id": t2.get("teamId"),
            "team2_name": t2.get("teamName"),
            "provider_last_update_utc": match.get("lastUpdateDateTime"),
            "provider_result_rows": result_rows,
            "provider_progression_hint": progression_hint,
            "official_fifa_regulation_score": None,
            "official_fifa_after_extra_time_score": None,
            "official_fifa_penalty_outcome": None,
            "official_fifa_evidence_url": None,
            "comparison_status": "awaiting_official_reconciliation",
            "result_verification_status": "unverified",
            "retrieved_at_utc": retrieved_at_utc,
        })
    return {
        "report_type": "openligadb_worldcup_result_semantics_ledger",
        "competition": "FIFA World Cup 2026",
        "league_shortcut": SHORTCUT,
        "season": SEASON,
        "retrieved_at_utc": retrieved_at_utc,
        "expected_match_count": EXPECTED_MATCHES,
        "match_count": len(rows),
        "unique_provider_match_ids": len(seen),
        "duplicate_provider_match_ids": duplicates,
        "match_count_check": "passed" if len(rows) == EXPECTED_MATCHES else "failed",
        "all_match_rows": rows,
        "safety": {
            "raw_provider_result_rows_preserved": True,
            "unknown_kind_relabelled": False,
            "unknown_score_used_as_regulation": False,
            "official_score_fields_populated": False,
            "canonical_ingestion_authorized": False,
            "prediction_use_authorized": False,
        },
    }


def main():
    report = build_ledger(
        fetch_matches(),
        datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["match_count_check"] != "passed" or report["duplicate_provider_match_ids"]:
        raise SystemExit("World Cup ledger failed count/identity checks")


if __name__ == "__main__":
    main()
