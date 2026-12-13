#!/usr/bin/env python3
"""Build an offline tactical-feature audit from retained 11footy and ESPN artifacts."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openfooty.tactical_features import build_tactical_features_from_archive


def _hash(row: dict[str, Any]) -> str:
    payload = json.dumps(
        row, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _read_csv(archive: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    with archive.open(name) as binary:
        return list(csv.DictReader(
            io.TextIOWrapper(binary, encoding="utf-8-sig", newline="")
        ))


def _load_espn_artifact(path: Path) -> dict[str, Any]:
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            candidates = [name for name in archive.namelist() if name.endswith("espn_fixtures.json")]
            if len(candidates) != 1:
                raise ValueError("ESPN artifact must contain exactly one espn_fixtures.json")
            return json.loads(archive.read(candidates[0]))
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_targets(
    inner_archive_path: Path,
    espn_report: dict[str, Any],
    current_season_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    with zipfile.ZipFile(inner_archive_path) as archive:
        teams = _read_csv(archive, "teams.csv")
        competitions = _read_csv(archive, "competitions.csv")
        matches = _read_csv(archive, "matches.csv")

    team_names = {
        str(row["team_id"]): str(row["name"])
        for row in teams if row.get("team_id") and row.get("name")
    }
    competition_ids = {
        str(row["code"]): str(row["competition_id"])
        for row in competitions if row.get("code") and row.get("competition_id")
    }
    current_matches = [
        row for row in matches
        if str(row.get("season_id")) == current_season_id
        and str(row.get("status") or "").casefold() == "scheduled"
    ]
    by_exact_key: dict[tuple[str, str, str], list[dict[str, str]]] = {}
    by_pair_key: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in current_matches:
        home = team_names.get(str(row.get("home_team_id")), "")
        away = team_names.get(str(row.get("away_team_id")), "")
        if not home or not away:
            continue
        by_exact_key.setdefault((home, away, str(row.get("kickoff_utc"))), []).append(row)
        by_pair_key.setdefault((home, away), []).append(row)

    candidates = [
        row for row in espn_report.get("fixtures", [])
        if row.get("competition_slug") == "eng.1"
        and str(row.get("status") or "").casefold() == "scheduled"
    ]
    targets = []
    matched = []
    unmatched = []
    duplicate_ids = len({
        str(row.get("source_event_id")) for row in candidates
    }) != len(candidates)

    for fixture in candidates:
        home = str(fixture.get("home_team") or "")
        away = str(fixture.get("away_team") or "")
        kickoff = str(fixture.get("kickoff_utc") or "")
        exact = by_exact_key.get((home, away, kickoff), [])
        pair_only = by_pair_key.get((home, away), [])
        if len(exact) != 1:
            unmatched.append({
                "source_event_id": fixture.get("source_event_id"),
                "home_team": home,
                "away_team": away,
                "kickoff_utc": kickoff,
                "reason": (
                    "DUPLICATE_EXACT_MATCH" if len(exact) > 1
                    else "PAIRING_FOUND_KICKOFF_MISMATCH" if pair_only
                    else "NO_EXACT_PAIRING"
                ),
                "11footy_pair_candidates": [
                    {
                        "kickoff_utc": row.get("kickoff_utc"),
                        "match_id": row.get("match_id"),
                    }
                    for row in pair_only
                ],
            })
            continue

        match = exact[0]
        competition_id = competition_ids.get(str(match.get("competition_code")))
        if not competition_id:
            raise ValueError("Matched 11footy fixture has no competition ID")
        target_retrieved = str(
            fixture.get("retrieved_at_utc") or espn_report.get("generated_at_utc") or ""
        )
        targets.append({
            "fixture_id": f"espn:{fixture['source_event_id']}",
            "competition_id": competition_id,
            "season_id": str(match["season_id"]),
            "home_team_id": str(match["home_team_id"]),
            "away_team_id": str(match["away_team_id"]),
            "kickoff_utc": kickoff,
            "source_id": "espn",
            "source_record_id": str(fixture["source_event_id"]),
            "record_hash": _hash(fixture),
            "source_url": str(fixture.get("source_url") or ""),
            "retrieved_at_utc": target_retrieved,
        })
        matched.append({
            "source_event_id": fixture["source_event_id"],
            "11footy_match_id": match["match_id"],
            "home_team": home,
            "away_team": away,
            "kickoff_utc": kickoff,
            "pairing_exact": True,
            "kickoff_exact": True,
        })

    reconciliation = {
        "espn_report_generated_at_utc": espn_report.get("generated_at_utc"),
        "espn_report_source_id": espn_report.get("source_id"),
        "competition_slug": "eng.1",
        "candidate_future_fixture_count": len(candidates),
        "exact_pairing_and_kickoff_match_count": len(matched),
        "unmatched_count": len(unmatched),
        "duplicate_source_event_ids": duplicate_ids,
        "matched_fixtures": matched,
        "unmatched_fixtures": unmatched,
    }
    return targets, reconciliation


def _metric_coverage(features: list[dict[str, Any]]) -> dict[str, Any]:
    profiles = [
        (fixture[side], side)
        for fixture in features for side in ("home_team", "away_team")
    ]
    result = {}
    for group in (
        "playing_style", "defensive_structure", "attacking_approach", "event_context"
    ):
        names = sorted({
            name for profile, _ in profiles for name in profile[group]
        })
        result[group] = {}
        for name in names:
            available = sum(profile[group].get(name) is not None for profile, _ in profiles)
            result[group][name] = {
                "available_team_profiles": available,
                "total_team_profiles": len(profiles),
                "coverage_fraction": round(available / len(profiles), 6) if profiles else 0.0,
            }
    return result


def build_report(
    archive_artifact: Path,
    espn_artifact: Path,
    *,
    archive_retrieved_at_utc: str,
    current_season_id: str,
    previous_season_id: str,
) -> dict[str, Any]:
    if not zipfile.is_zipfile(archive_artifact):
        raise ValueError("11footy archive input must be a ZIP file")
    with zipfile.ZipFile(archive_artifact) as outer:
        names = [
            name for name in outer.namelist()
            if name.rsplit("/", 1)[-1] == "england.premier-league.csv.zip"
        ]
        if len(names) > 1:
            raise ValueError("11footy artifact contains more than one EPL archive")
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            inner_path = Path(directory) / "england.premier-league.csv.zip"
            if names:
                inner_path.write_bytes(outer.read(names[0]))
            elif "matches.csv" in {
                name.rsplit("/", 1)[-1] for name in outer.namelist()
            }:
                inner_path.write_bytes(archive_artifact.read_bytes())
            else:
                raise ValueError("11footy input ZIP does not contain the EPL archive or matches.csv")
            espn_report = _load_espn_artifact(espn_artifact)
            if espn_report.get("source_id") != "espn":
                raise ValueError("Target fixture artifact is not identified as ESPN")
            targets, reconciliation = _resolve_targets(
                inner_path, espn_report, current_season_id
            )
            result = build_tactical_features_from_archive(
                inner_path,
                targets,
                retrieved_at_utc=archive_retrieved_at_utc,
                current_season_id=current_season_id,
                previous_season_id=previous_season_id,
            )

    features = result["features"]
    team_profiles = [
        fixture[side]
        for fixture in features for side in ("home_team", "away_team")
    ]
    report = {
        "schema_version": 1,
        "report_type": "11footy_two_season_tactical_feature_audit",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": {
            "source_id": "11footy",
            "archive_sha256": result["archive_sha256"],
            "archive_retrieved_at_utc": result["retrieved_at_utc"],
            "active_season_ids": [current_season_id, previous_season_id],
            "scope_counts": result["source_scope"],
        },
        "target_fixture_reconciliation": reconciliation,
        "tactical_feature_coverage": _metric_coverage(features),
        "summary": {
            "target_fixtures_with_exact_pairing_and_kickoff": len(features),
            "team_profiles": len(team_profiles),
            "team_profiles_with_complete_last_ten": sum(
                profile["history_complete"] for profile in team_profiles
            ),
            "team_profiles_with_missing_feed_rows": sum(
                profile["missing_layer_counts"]["team_statistics_feed"] > 0
                for profile in team_profiles
            ),
            "team_profiles_with_missing_play_by_play": sum(
                profile["missing_layer_counts"]["play_by_play_events"] > 0
                for profile in team_profiles
            ),
            "team_profiles_with_incomplete_formation_history": sum(
                not profile["formation_profile"]["coverage_complete"]
                for profile in team_profiles
            ),
            "compatibility_score_calculated": False,
            "prediction_ready": False,
        },
        "features": features,
        "limitations": [
            "The retained 11footy current-season played slice ends on 2026-11-08 and is stale for later target fixtures.",
            "The 11footy archive is used only as historical feature evidence; ESPN supplies the target fixtures.",
            "Exact ordered pairing and UTC kickoff reconciliation does not by itself qualify every historical feature or promote target fixtures to canonical prediction use.",
            "Team statistics feed, report, play-by-play, summary, tracked-shot and commentary layers remain separate.",
            "No scalar tactical-compatibility score is emitted; matchup contrasts are descriptive pending validation and calibration.",
            "This report performs no model prediction, training run or model-weight adjustment.",
        ],
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    reconciliation = report["target_fixture_reconciliation"]
    summary = report["summary"]
    lines = [
        "# 11footy tactical feature audit",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Archive SHA-256: `{report['source']['archive_sha256']}`",
        f"- Archive retrieval: {report['source']['archive_retrieved_at_utc']}",
        f"- Active seasons: {', '.join(report['source']['active_season_ids'])}",
        f"- Exact ESPN target fixtures: {reconciliation['exact_pairing_and_kickoff_match_count']}/{reconciliation['candidate_future_fixture_count']}",
        f"- Team profiles: {summary['team_profiles']}",
        f"- Complete ten-match histories: {summary['team_profiles_with_complete_last_ten']}/{summary['team_profiles']}",
        "- Prediction ready: **No**",
        "",
        "## Target fixtures",
        "",
        "| Fixture | Kickoff UTC | Home history | Away history |",
        "|---|---|---:|---:|",
    ]
    for fixture in report["features"]:
        target = fixture["target_fixture"]
        lines.append(
            f"| {target['fixture_id']} | {target['kickoff_utc']} | "
            f"{fixture['home_team']['history_match_count']}/10 | "
            f"{fixture['away_team']['history_match_count']}/10 |"
        )
    lines.extend(["", "## Tactical metric coverage", ""])
    for group, metrics in report["tactical_feature_coverage"].items():
        lines.extend([f"### {group.replace('_', ' ').title()}", "", "| Metric | Team profiles with value | Coverage |", "|---|---:|---:|"])
        for name, values in metrics.items():
            lines.append(
                f"| {name} | {values['available_team_profiles']}/{values['total_team_profiles']} | "
                f"{values['coverage_fraction']:.1%} |"
            )
        lines.append("")
    lines.extend([
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive-artifact", type=Path, required=True)
    parser.add_argument("--espn-artifact", type=Path, required=True)
    parser.add_argument("--archive-retrieved-at-utc", required=True)
    parser.add_argument("--current-season-id", default="270")
    parser.add_argument("--previous-season-id", default="269")
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args()

    report = build_report(
        args.archive_artifact,
        args.espn_artifact,
        archive_retrieved_at_utc=args.archive_retrieved_at_utc,
        current_season_id=args.current_season_id,
        previous_season_id=args.previous_season_id,
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    args.output_md.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    reconciliation = report["target_fixture_reconciliation"]
    fully_reconciled = (
        reconciliation["candidate_future_fixture_count"] > 0
        and reconciliation["unmatched_count"] == 0
        and not reconciliation["duplicate_source_event_ids"]
        and reconciliation["exact_pairing_and_kickoff_match_count"]
        == reconciliation["candidate_future_fixture_count"]
    )
    return 0 if fully_reconciled else 1


if __name__ == "__main__":
    raise SystemExit(main())
