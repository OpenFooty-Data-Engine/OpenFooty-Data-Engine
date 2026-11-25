#!/usr/bin/env python3
"""Bounded inspection of raw OpenPlay Parquet payloads behind score/event flags."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from scripts.audit_openplay_release import (
        RELEASE_API, download_verified, parse_sha256sums, request_bytes,
    )
except ModuleNotFoundError:
    from audit_openplay_release import (
        RELEASE_API, download_verified, parse_sha256sums, request_bytes,
    )


REPORT_STEM = "openplay_event_payload_audit_2026-11-25"
OFFICIAL_EVIDENCE = Path("diagnostics/openplay_event_score_reconciliation_2026-11-24.json")


def normalize_date(value: Any) -> str:
    if hasattr(value, "date") and not isinstance(value, str):
        value = value.date()
    return str(value)[:10]


def parse_score(value: Any) -> tuple[int, int] | None:
    match = re.fullmatch(r"\s*(\d+)\s*[-:]\s*(\d+)\s*", str(value or ""))
    return (int(match.group(1)), int(match.group(2))) if match else None



def asset_map(release: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(item["name"]): item for item in release.get("assets", [])}


def download_release_asset(name, assets, manifest, checksums, output_dir):
    asset = assets.get(name)
    if asset is None:
        raise RuntimeError(f"Missing release asset: {name}")
    return download_verified(
        name, asset, manifest, output_dir, checksums,
        require_sha256sums=(name != "checksums.json"),
    )


def parquet_rows(connection, path: Path, match_id: int) -> list[dict[str, Any]]:
    cursor = connection.execute(
        "SELECT * FROM read_parquet(?) WHERE match_id = ?",
        [path.as_posix(), match_id],
    )
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def inspect_match(connection, match_row, event_path: Path) -> dict[str, Any]:
    match_id = int(match_row["match_id"])
    rows = parquet_rows(connection, event_path, match_id)
    goals = [
        row for row in rows
        if bool(row.get("is_goal")) and str(row.get("period") or "") != "PenaltyShootout"
    ]
    shootout = [
        row for row in rows
        if bool(row.get("is_goal")) and str(row.get("period") or "") == "PenaltyShootout"
    ]
    goal_events = [
        {key: row.get(key) for key in (
            "event_id", "event_id_sub", "minute", "second", "expanded_minute",
            "period", "team_id", "team", "player_id", "player", "type", "outcome",
        )}
        for row in goals
    ]
    home_goals = int(match_row.get("home_goals_in_events") or 0)
    away_goals = int(match_row.get("away_goals_in_events") or 0)
    expected_events = int(match_row.get("n_events") or 0)
    return {
        "match_id": match_id,
        "comp": str(match_row.get("comp")),
        "season": str(match_row.get("season")),
        "date": str(match_row.get("date")),
        "home_team": match_row.get("home_team"),
        "away_team": match_row.get("away_team"),
        "official_score": {
            "home": int(match_row["home_score"]),
            "away": int(match_row["away_score"]),
        },
        "match_table_event_score": {"home": home_goals, "away": away_goals},
        "score_matches_events": bool(match_row.get("score_matches_events")),
        "match_table_n_events": expected_events,
        "parquet_event_rows": len(rows),
        "non_shootout_goal_event_count": len(goals),
        "shootout_goal_event_count": len(shootout),
        "goal_events": goal_events,
        "event_row_count_matches_match_table": len(rows) == expected_events,
        "goal_event_count_matches_match_table": len(goals) == home_goals + away_goals,
    }


def write_report(report, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{REPORT_STEM}.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8"
    )
    lines = [
        "# OpenPlay raw event-payload audit", "",
        f"- Audited: {report['audited_at_utc']}",
        f"- Release: {report['release_tag']}",
        f"- Overall integrity pass: **{report['overall_pass']}**",
        f"- Discrepancy rows: {report.get('discrepancy_rows', 0)}",
        f"- Match rows found: {report.get('match_rows_found', 0)}",
        f"- Event files hash-verified: {len(report.get('event_assets', []))}",
        f"- Match-table official scores matching independent evidence: {report.get('independent_score_matches', 0)}/{report.get('discrepancy_rows', 0)}",
        f"- Event-summary scores matching independent official results: {report.get('event_scores_matching_independent_official', 0)}/{report.get('discrepancy_rows', 0)}",
        "", "## Checks", "",
    ]
    lines.extend(f"- {key}: {value}" for key, value in report.get("checks", {}).items())
    lines.extend(["", "## Per-match evidence", ""])
    for row in report.get("matches", []):
        lines.extend([
            f"### {row['match_id']} — {row.get('home_team')} vs {row.get('away_team')}",
            f"- Competition/season: {row['comp']} / {row['season']}",
            f"- Official score (match table): {row['official_score']['home']}-{row['official_score']['away']}",
            f"- Independently reconciled official score: {row.get('independent_official_result')}",
            f"- Independent validation: {row.get('independent_validation_status')}",
            f"- Event-summary score: {row['match_table_event_score']['home']}-{row['match_table_event_score']['away']}",
            f"- Event rows: {row['parquet_event_rows']} / expected {row['match_table_n_events']}",
            f"- Non-shootout goal events: {row['non_shootout_goal_event_count']}",
            f"- Shootout goal events: {row['shootout_goal_event_count']}",
            f"- score_matches_events: {row['score_matches_events']}",
        ])
        for goal in row.get("goal_events", []):
            lines.append(
                f"  - Goal event: minute {goal.get('minute')}:{goal.get('second')}; "
                f"{goal.get('team')} — {goal.get('player')} ({goal.get('type')})"
            )
        lines.append("")
    if report.get("errors"):
        lines.extend(["## Errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    lines.extend([
        "## Decision boundary", "",
        "The audit verifies release-file integrity and inspects raw event rows. "
        "It does not rewrite source observations or automatically promote features. "
        "Resolve discrepancies record-by-record before event-derived features use them.", "",
    ])
    (output_dir / f"{REPORT_STEM}.md").write_text("\n".join(lines), encoding="utf-8")


def run(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": "openplay-event-payload-audit-v1",
        "audited_at_utc": datetime.now(timezone.utc).isoformat(),
        "release_tag": "data-v0.1.0",
        "release_url": "https://github.com/nlbair/openplay/releases/tag/data-v0.1.0",
        "assets": [], "event_assets": [], "matches": [], "errors": [], "overall_pass": False,
    }
    try:
        release = json.loads(request_bytes(RELEASE_API, "application/vnd.github+json"))
        assets = asset_map(release)
        for name in ("checksums.json", "SHA256SUMS.txt", "matches.parquet", "data_issues.csv"):
            if name not in assets:
                raise RuntimeError(f"Missing release asset: {name}")

        sums_asset = assets["SHA256SUMS.txt"]
        sums_payload = request_bytes(sums_asset["browser_download_url"])
        sums_digest = hashlib.sha256(sums_payload).hexdigest()
        if len(sums_payload) != int(sums_asset["size"]):
            raise RuntimeError("SHA256SUMS.txt size differs from GitHub release metadata")
        if sums_digest != str(sums_asset.get("digest", "")).removeprefix("sha256:").lower():
            raise RuntimeError("SHA256SUMS.txt digest differs from GitHub release metadata")
        (output_dir / "SHA256SUMS.txt").write_bytes(sums_payload)
        manifest = parse_sha256sums(sums_payload.decode("utf-8"))
        checksums_result = download_release_asset("checksums.json", assets, manifest, None, output_dir)
        report["assets"].append(checksums_result)
        checksums = json.loads((output_dir / "checksums.json").read_text(encoding="utf-8"))

        for name in ("matches.parquet", "data_issues.csv"):
            report["assets"].append(
                download_release_asset(name, assets, manifest, checksums, output_dir)
            )

        with (output_dir / "data_issues.csv").open("r", encoding="utf-8-sig", newline="") as handle:
            issue_rows = [
                row for row in csv.DictReader(handle)
                if row.get("issue") == "score_differs_from_events"
            ]
        report["discrepancy_rows"] = len(issue_rows)
        if not OFFICIAL_EVIDENCE.exists():
            raise RuntimeError(f"Missing independent score evidence: {OFFICIAL_EVIDENCE}")
        official_payload = json.loads(OFFICIAL_EVIDENCE.read_text(encoding="utf-8"))
        official_by_id = {
            str(row["match_id"]): row for row in official_payload.get("records", [])
        }
        comp_seasons = sorted({(row["comp"], row["season"]) for row in issue_rows})
        event_paths = {}
        for comp, season in comp_seasons:
            name = f"events_{comp}_{season}.parquet"
            report["event_assets"].append(
                download_release_asset(name, assets, manifest, checksums, output_dir)
            )
            event_paths[(comp, season)] = output_dir / name

        import duckdb
        connection = duckdb.connect(database=":memory:")
        match_path = output_dir / "matches.parquet"
        matches, missing, duplicates = [], [], []
        for issue in issue_rows:
            match_id = int(issue["match_id"])
            found = parquet_rows(connection, match_path, match_id)
            if len(found) != 1:
                (missing if not found else duplicates).append(match_id)
                continue
            match = found[0]
            identity_ok = all((
                str(match.get("comp")) == issue["comp"],
                str(match.get("season")) == issue["season"],
                normalize_date(match.get("date")) == normalize_date(issue["date"]),
                str(match.get("home_team")) == issue["home_team"],
                str(match.get("away_team")) == issue["away_team"],
            ))
            evidence = inspect_match(
                connection, match, event_paths[(issue["comp"], issue["season"])]
            )
            evidence["source_issue"] = issue
            evidence["issue_identity_matches_match_table"] = identity_ok
            external = official_by_id.get(str(match_id))
            if external is not None:
                official_score = parse_score(external.get("independent_official_result"))
                evidence["independent_official_result"] = external.get("independent_official_result")
                evidence["independent_validation_status"] = external.get("validation_status")
                evidence["official_score_matches_independent_evidence"] = (
                    official_score == (
                        evidence["official_score"]["home"],
                        evidence["official_score"]["away"],
                    )
                )
                evidence["event_score_matches_independent_evidence"] = (
                    official_score == (
                        evidence["match_table_event_score"]["home"],
                        evidence["match_table_event_score"]["away"],
                    )
                )
            else:
                evidence["independent_official_result"] = None
                evidence["independent_validation_status"] = "MISSING"
                evidence["official_score_matches_independent_evidence"] = False
                evidence["event_score_matches_independent_evidence"] = False
            matches.append(evidence)
        connection.close()
        report["matches"] = matches
        report["match_rows_found"] = len(matches)
        report["missing_match_ids"] = missing
        report["duplicate_match_ids"] = duplicates
        checks = {
            "all_12_score_discrepancy_rows_present": len(issue_rows) == 12,
            "one_match_row_per_discrepancy": (
                len(matches) == len(issue_rows) and not missing and not duplicates
            ),
            "issue_identity_matches_match_table": all(
                row["issue_identity_matches_match_table"] for row in matches
            ),
            "event_row_count_matches_match_table": all(
                row["event_row_count_matches_match_table"] for row in matches
            ),
            "goal_event_count_matches_match_table": all(
                row["goal_event_count_matches_match_table"] for row in matches
            ),
            "all_relevant_event_files_hash_verified": len(report["event_assets"]) == len(comp_seasons),
            "independent_official_evidence_for_all_records": all(
                row["independent_official_result"] is not None for row in matches
            ) and len(official_by_id) == len(issue_rows),
            "match_table_official_scores_match_independent_evidence": all(
                row["official_score_matches_independent_evidence"] for row in matches
            ),
        }
        report["independent_score_matches"] = sum(
            row["official_score_matches_independent_evidence"] for row in matches
        )
        report["event_scores_matching_independent_official"] = sum(
            row["event_score_matches_independent_evidence"] for row in matches
        )
        report["audit_completed"] = True
        report["checks"] = checks
        report["overall_pass"] = all(checks.values())
        if not report["overall_pass"]:
            report["errors"].append(
                "One or more integrity or record-reconciliation checks failed; "
                "inspect per-match evidence and preserve unresolved values."
            )
    except Exception as exc:
        report["errors"].append(f"{type(exc).__name__}: {exc}")
        report["overall_pass"] = False
    write_report(report, output_dir)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="diagnostics")
    args = parser.parse_args()
    report = run(Path(args.output_dir))
    print(json.dumps(report, indent=2, sort_keys=True, default=str))
    return 0 if report.get("audit_completed") else 1


if __name__ == "__main__":
    sys.exit(main())
