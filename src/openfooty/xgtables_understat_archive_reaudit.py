"""Re-audit an already retrieved Understat artifact without provider requests."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .xgtables_understat_file_audit import (
    INDEX_SHA256,
    TARGET_FILES,
    TARGET_LEAGUES,
    audit_dataset,
)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(files: dict[str, Any], filename: str) -> int:
    return int(files.get(filename, {}).get("rows", 0))


def reaudit(output_dir: str | Path) -> dict[str, Any]:
    output = Path(output_dir)
    index = _read_json(output / "index.json")
    metadata = _read_json(output / "metadata.json")
    original = _read_json(output / "report.json")
    raw_files: dict[str, bytes] = {}
    for league in TARGET_LEAGUES:
        for filename in TARGET_FILES:
            path = output / "raw" / league / filename
            if path.is_file():
                raw_files[f"{league}|{filename}"] = path.read_bytes()

    index_metadata = {
        "http_status": original.get("index", {}).get("http_status"),
        "sha256": original.get("index", {}).get("sha256"),
        "size_bytes": original.get("index", {}).get("size_bytes"),
    }
    audit = audit_dataset(index, raw_files, metadata, index_metadata)
    per_competition: dict[str, Any] = {}
    total_match_stats = 0
    total_fixtures = 0
    total_match_events = 0
    total_team_logs = 0
    total_formations = 0
    total_team_tactical = 0
    total_player_histories = 0
    total_player_profiles = 0

    for league, league_audit in audit["leagues"].items():
        detail_files = league_audit["details_zip"].get("files", {})
        fixtures = int(league_audit["expected_fixture_rows"])
        match_stats = _rows(detail_files, "match-statistics.csv")
        team_logs = _rows(detail_files, "team-match-logs.csv")
        formations = _rows(detail_files, "formations.csv")
        team_tactical = _rows(detail_files, "team-tactical-breakdowns.csv")
        match_events = _rows(detail_files, "match-events.csv")
        player_histories = _rows(detail_files, "player-match-histories.csv")
        player_profiles = _rows(detail_files, "player-profile-breakdowns.csv")
        total_match_stats += match_stats
        total_fixtures += fixtures
        total_match_events += match_events
        total_team_logs += team_logs
        total_formations += formations
        total_team_tactical += team_tactical
        total_player_histories += player_histories
        total_player_profiles += player_profiles
        per_competition[league] = {
            "fixtures": fixtures,
            "shots": int(league_audit["shot_rows"]),
            "match_events": match_events,
            "match_statistics_rows": match_stats,
            "match_statistics_coverage_pct": round(match_stats / fixtures * 100, 2) if fixtures else None,
            "team_match_log_rows": team_logs,
            "team_match_log_coverage_pct": round(team_logs / (fixtures * 2) * 100, 2) if fixtures else None,
            "formations_rows": formations,
            "team_tactical_breakdown_rows": team_tactical,
            "player_match_history_rows": player_histories,
            "player_profile_breakdown_rows": player_profiles,
            "details_zip_valid": league_audit["details_zip_valid"],
            "details_files": detail_files,
        }

    original["audit"] = audit
    original["qualification"]["status"] = audit["qualification"]["status"]
    original["re_audit"] = {
        "performed_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider_requests_made": 0,
        "raw_files_modified": False,
        "pinned_index_sha256": INDEX_SHA256,
        "all_15_raw_file_hashes_rechecked": audit["summary"]["file_hashes_and_sizes_valid"],
    }
    original["feature_coverage"] = {
        "per_competition": per_competition,
        "totals": {
            "fixtures": total_fixtures,
            "shots": audit["summary"]["shot_rows"],
            "match_events": total_match_events,
            "match_statistics_rows": total_match_stats,
            "match_statistics_coverage_pct": round(total_match_stats / total_fixtures * 100, 2) if total_fixtures else None,
            "team_match_log_rows": total_team_logs,
            "team_match_log_coverage_pct": round(total_team_logs / (total_fixtures * 2) * 100, 2) if total_fixtures else None,
            "formations_rows": total_formations,
            "team_tactical_breakdown_rows": total_team_tactical,
            "player_match_history_rows": total_player_histories,
            "player_profile_breakdown_rows": total_player_profiles,
        },
        "activation": {
            "canonical_ingestion": False,
            "feature_promotion": False,
            "training": False,
            "prediction": False,
        },
    }
    original["limitations"] = [
        "This is a structural audit of a retained public archive, not independent official validation.",
        "Match statistics are incomplete; formations and tactical breakdowns are absent in most target leagues.",
        "Missing cells and empty optional datasets remain explicit; no imputation or cross-source filling is performed.",
        "Historical Understat xG is not directly comparable with current-season Sportmonks xG.",
        "No canonical ingestion, feature promotion, training or prediction is enabled.",
    ]

    (output / "report.json").write_text(
        json.dumps(original, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    totals = original["feature_coverage"]["totals"]
    lines = [
        "# xGTables Understat archive file retrieval — re-audited",
        "",
        f"- Original retrieval: {original['retrieved_at_utc']}",
        f"- Re-audited: {original['re_audit']['performed_at_utc']}",
        f"- Qualification: **{original['qualification']['status']}**",
        "- Provider requests during re-audit: 0",
        f"- Raw files saved: {original['retrieval']['files_saved']}/15",
        f"- Fixtures: {totals['fixtures']}",
        f"- Shots: {totals['shots']}",
        f"- Match events: {totals['match_events']}",
        f"- Match-statistics coverage: {totals['match_statistics_rows']}/{totals['fixtures']} ({totals['match_statistics_coverage_pct']}%)",
        f"- Team-match-log coverage: {totals['team_match_log_rows']}/{totals['fixtures'] * 2} ({totals['team_match_log_coverage_pct']}%)",
        f"- Formations rows: {totals['formations_rows']}",
        f"- Team tactical breakdown rows: {totals['team_tactical_breakdown_rows']}",
        f"- Player-match history rows: {totals['player_match_history_rows']}",
        f"- Player-profile breakdown rows: {totals['player_profile_breakdown_rows']}",
        "",
        "| Competition | Fixtures | Shots | Match events | Match stats | Stats coverage | Formations | Tactical rows | Team logs | Player histories |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for league, item in per_competition.items():
        lines.append(
            f"| {league} | {item['fixtures']} | {item['shots']} | {item['match_events']} | "
            f"{item['match_statistics_rows']} | {item['match_statistics_coverage_pct']}% | "
            f"{item['formations_rows']} | {item['team_tactical_breakdown_rows']} | "
            f"{item['team_match_log_rows']} | {item['player_match_history_rows']} |"
        )
    lines.extend([
        "",
        "The archive remains a historical research candidate only. No model features are activated.",
        "",
    ])
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return original


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = reaudit(args.output_dir)
    print(json.dumps({
        "qualification": report["qualification"]["status"],
        "provider_requests_made": report["re_audit"]["provider_requests_made"],
        "match_statistics_coverage_pct": report["feature_coverage"]["totals"]["match_statistics_coverage_pct"],
        "formations_rows": report["feature_coverage"]["totals"]["formations_rows"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
