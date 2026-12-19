"""Report opponent-history shortfalls behind strength-of-schedule features.

The report answers a narrow question: for each scheduled target fixture, which
opponents still have fewer than ten qualifying prior completed matches, and
why. It is read-only and does not change feature readiness thresholds.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .csv_store import CsvStore
from .prediction_data_adapter import _kickoff_utc
from .prediction_evidence_package import _history_rows, _source_to_canonical
from .strength_of_schedule import build_strength_of_schedule_features

REPORT_VERSION = "sos-opponent-eligibility-v1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _text(value: object) -> str:
    return str(value or "").strip()


def _side_summary(
    side: Mapping[str, Any],
    missing_results: Mapping[str, int],
    kickoff_missing_by_team: Mapping[str, int],
) -> dict[str, Any]:
    opponents = []
    for item in side.get("opponents") or []:
        strength = item.get("opponent_strength") or {}
        used = int(strength.get("used_match_count") or 0)
        required = int(strength.get("required_matches") or 0)
        opponent_team_id = _text(strength.get("opponent_team_id"))
        opponents.append({
            "team_match_id": _text(item.get("team_match_id")),
            "team_match_kickoff_utc": _text(item.get("team_match_kickoff_utc")),
            "opponent_team_id": opponent_team_id,
            "required_matches": required,
            "available_completed_matches": int(strength.get("available_completed_matches") or 0),
            "used_match_count": used,
            "minimum_met": used >= required,
            "rating_window_full": used >= int(strength.get("rating_window") or 0),
            "missing_matches": max(0, required - used),
            "missing_opponent_results": int(missing_results.get(opponent_team_id) or 0),
            "missing_opponent_kickoff_observations": int(kickoff_missing_by_team.get(opponent_team_id) or 0),
            "coverage_status": _text(strength.get("coverage_status")),
            "missing_reasons": dict(sorted((strength.get("excluded_history_counts") or {}).items())),
            "quality_flags": list(strength.get("quality_flags") or []),
        })
    insufficient = [row for row in opponents if row["used_match_count"] < row["required_matches"]]
    return {
        "team_id": _text(side.get("team_id")),
        "target_role": _text(side.get("target_role")),
        "required_matches": int(side.get("required_matches") or 0),
        "available_completed_matches": int(side.get("available_completed_matches") or 0),
        "used_match_count": int(side.get("used_match_count") or 0),
        "team_history_missing_matches": max(
            0,
            int(side.get("required_matches") or 0) - int(side.get("used_match_count") or 0),
        ),
        "team_history_complete": bool(side.get("team_history_complete")),
        "opponent_ratings_complete": bool(side.get("opponent_ratings_complete")),
        "opponent_coverage_status": _text(side.get("opponent_coverage_status")),
        "rated_opponent_count": int(side.get("rated_opponent_count") or 0),
        "fully_rated_opponent_count": int(side.get("fully_rated_opponent_count") or 0),
        "opponent_slots": len(opponents),
        "insufficient_opponent_slots": len(insufficient),
        "missing_opponent_results": sum(
            row["missing_opponent_results"] for row in opponents
        ),
        "missing_opponent_kickoff_observations": sum(
            row["missing_opponent_kickoff_observations"] for row in opponents
        ),
        "weighted_strength_of_schedule": side.get("weighted_strength_of_schedule"),
        "quality_flags": list(side.get("quality_flags") or []),
        "opponents": opponents,
    }


def _target_row(
    fixture: Mapping[str, str],
    source_to_canonical: Mapping[str, str],
) -> tuple[dict[str, Any] | None, str]:
    kickoff, kickoff_error = _kickoff_utc(dict(fixture))
    if kickoff_error or not kickoff:
        return None, f"TARGET_KICKOFF_{kickoff_error or 'UNRESOLVED'}"
    home = source_to_canonical.get(_text(fixture.get("home_team_id")))
    away = source_to_canonical.get(_text(fixture.get("away_team_id")))
    if not home or not away or home == away:
        return None, "TARGET_TEAM_IDENTITY_UNRESOLVED"
    fixture_id = _text(fixture.get("fixture_id"))
    return {
        "match_id": fixture_id,
        "fixture_id": fixture_id,
        "source_id": _text(fixture.get("source_id")),
        "source_record_id": _text(fixture.get("source_record_id")) or fixture_id,
        "season_id": _text(fixture.get("season_id")),
        "competition_id": _text(fixture.get("competition_id")),
        "home_team_id": home,
        "away_team_id": away,
        "record_hash": _text(fixture.get("record_hash")),
        "source_url": _text(fixture.get("source_url")),
        "retrieved_at_utc": _text(fixture.get("retrieved_at_utc")),
        "kickoff_utc": kickoff,
        "status": "scheduled",
    }, ""


def build_sos_eligibility_report(
    store: CsvStore,
    *,
    team_registry_path: str | Path,
    competition_id: str,
    season_id: str,
    previous_season_id: str,
    as_of_utc: str | None = None,
) -> dict[str, Any]:
    registry = json.loads(Path(team_registry_path).read_text(encoding="utf-8"))
    fixtures = store.read("fixtures")
    results = store.read("results")
    source_to_canonical = _source_to_canonical(
        team_registry_path,
        competition_id=competition_id,
        season_ids=[season_id, previous_season_id],
    )
    kickoff_missing_by_team: Counter[str] = Counter()
    for fixture in fixtures:
        if _text(fixture.get("competition_id")) != competition_id:
            continue
        if _text(fixture.get("season_id")) not in {season_id, previous_season_id}:
            continue
        if _text(fixture.get("status")).casefold() not in {
            "played", "completed", "final", "finished", "ft", "aet", "pen",
            "full time", "match finished",
        }:
            continue
        _, kickoff_error = _kickoff_utc(dict(fixture))
        if not kickoff_error:
            continue
        for side in ("home_team_id", "away_team_id"):
            canonical_id = source_to_canonical.get(_text(fixture.get(side)))
            if canonical_id:
                kickoff_missing_by_team[canonical_id] += 1
    targets = []
    blocked_targets = []
    for fixture in fixtures:
        if _text(fixture.get("competition_id")) != competition_id:
            continue
        if _text(fixture.get("season_id")) != season_id:
            continue
        if _text(fixture.get("status")).casefold() not in {"scheduled", "not started", "ns"}:
            continue
        target, blocker = _target_row(fixture, source_to_canonical)
        if target is None:
            blocked_targets.append({
                "fixture_id": _text(fixture.get("fixture_id")),
                "blockers": [blocker],
            })
            continue
        targets.append((fixture, target))

    items = []
    summary = Counter()
    history_diagnostic_counts: Counter[str] = Counter()
    for fixture, target in targets:
        target_as_of = as_of_utc or target["kickoff_utc"]
        try:
            history_rows, missing_results, diagnostics = _history_rows(
                fixtures,
                results,
                [season_id, previous_season_id],
                competition_id,
                source_to_canonical,
                as_of_kickoff_utc=target_as_of,
            )
            features = build_strength_of_schedule_features(
                history_rows,
                [target],
                current_season_id=season_id,
                previous_season_id=previous_season_id,
                as_of_kickoff_utc=target_as_of,
            )
        except (KeyError, ValueError) as error:
            items.append({
                "fixture_id": target["fixture_id"],
                "home_team_id": target["home_team_id"],
                "away_team_id": target["away_team_id"],
                "kickoff_utc": target["kickoff_utc"],
                "status": "BLOCKED",
                "blockers": [f"SOS_INPUT_INVALID:{error}"],
                "history_rows": len(history_rows) if "history_rows" in locals() else 0,
                "history_diagnostics": diagnostics if "diagnostics" in locals() else [],
                "missing_results": missing_results if "missing_results" in locals() else {},
            })
            summary["blocked_targets"] += 1
            continue
        if not features:
            items.append({
                "fixture_id": target["fixture_id"],
                "home_team_id": target["home_team_id"],
                "away_team_id": target["away_team_id"],
                "kickoff_utc": target["kickoff_utc"],
                "status": "BLOCKED",
                "blockers": ["SOS_FEATURE_NOT_PRODUCED"],
                "history_rows": len(history_rows),
                "history_diagnostics": diagnostics,
                "missing_results": missing_results,
            })
            summary["blocked_targets"] += 1
            continue
        feature = features[0]
        home = _side_summary(feature["home_team"], missing_results, kickoff_missing_by_team)
        away = _side_summary(feature["away_team"], missing_results, kickoff_missing_by_team)
        complete = (
            home["weighted_strength_of_schedule"] is not None
            and away["weighted_strength_of_schedule"] is not None
        )
        status = "COMPLETE" if complete else "PARTIAL"
        summary["targets"] += 1
        summary[f"{status.lower()}_targets"] += 1
        for side in (home, away):
            summary["opponent_slots"] += side["opponent_slots"]
            summary["insufficient_opponent_slots"] += side["insufficient_opponent_slots"]
            summary["missing_opponent_results"] += side["missing_opponent_results"]
            summary["missing_opponent_kickoff_observations"] += side["missing_opponent_kickoff_observations"]
            summary["team_history_missing_matches"] += side["team_history_missing_matches"]
        for diagnostic in diagnostics:
            history_diagnostic_counts[diagnostic] += 1
        items.append({
            "fixture_id": target["fixture_id"],
            "home_team_id": target["home_team_id"],
            "away_team_id": target["away_team_id"],
            "kickoff_utc": target["kickoff_utc"],
            "status": status,
            "blockers": [],
            "history_rows": len(history_rows),
            "history_diagnostics": diagnostics,
            "missing_results": missing_results,
            "home": home,
            "away": away,
        })

    summary["blocked_targets"] += len(blocked_targets)
    summary["targets_total"] = summary["targets"] + len(blocked_targets)
    return {
        "schema_version": 1,
        "report_type": "sos_opponent_history_eligibility",
        "report_version": REPORT_VERSION,
        "generated_at_utc": _now(),
        "scope": {
            "competition_id": competition_id,
            "season_id": season_id,
            "previous_season_id": previous_season_id,
            "as_of_utc": as_of_utc,
        },
        "identity_registry": {
            "path": str(team_registry_path),
            "registry_version": registry.get("registry_version"),
            "generated_at_utc": registry.get("generated_at_utc"),
        },
        "summary": dict(sorted(summary.items())),
        "history_diagnostic_counts": dict(sorted(history_diagnostic_counts.items())),
        "targets": items,
        "blocked_targets": blocked_targets,
        "guardrails": {
            "offline_only": True,
            "provider_requests_attempted": 0,
            "canonical_writes_performed": 0,
            "feature_thresholds_changed": False,
            "missing_values_imputed": False,
            "readiness_declared": False,
        },
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Strength-of-schedule opponent eligibility",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Scope: {report['scope']['competition_id']} / {report['scope']['season_id']} (history {report['scope']['previous_season_id']})",
        f"- Targets: {summary.get('targets_total', 0)}",
        f"- Complete SOS: {summary.get('complete_targets', 0)}",
        f"- Partial SOS: {summary.get('partial_targets', 0)}",
        f"- Blocked targets: {summary.get('blocked_targets', 0)}",
        f"- Opponent slots: {summary.get('opponent_slots', 0)}",
        f"- Insufficient opponent slots: {summary.get('insufficient_opponent_slots', 0)}",
        f"- Missing opponent results: {summary.get('missing_opponent_results', 0)}",
        f"- Missing opponent kickoff observations: {summary.get('missing_opponent_kickoff_observations', 0)}",
        "",
        "## Targets",
        "",
        "| Fixture | Kickoff UTC | Status | Home insufficient | Away insufficient | Missing results |",
        "|---|---|---|---:|---:|---:|",
    ]
    for item in report["targets"]:
        home = item.get("home") or {}
        away = item.get("away") or {}
        lines.append(
            f"| {item['fixture_id']} | {item['kickoff_utc']} | {item['status']} | "
            f"{home.get('insufficient_opponent_slots', 0)}/{home.get('opponent_slots', 0)} | "
            f"{away.get('insufficient_opponent_slots', 0)}/{away.get('opponent_slots', 0)} | "
            f"{home.get('missing_opponent_results', 0) + away.get('missing_opponent_results', 0)} |"
        )
    lines.extend([
        "",
        "## Guardrails",
        "",
        "This report is diagnostic only. It does not lower the ten-match requirement, impute values, activate features or declare readiness.",
        "",
    ])
    return "\n".join(lines)


def write_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = str(report["generated_at_utc"]).replace("-", "").replace(":", "").replace("+00:00", "Z")
    path = output / f"sos_opponent_eligibility_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--competition", default="it-serie-b")
    parser.add_argument("--season", default="it-serie-b:2026-27")
    parser.add_argument("--previous-season", default="it-serie-b:2025-26")
    parser.add_argument("--as-of-utc", default=None)
    parser.add_argument("--output", default="diagnostics/sos")
    args = parser.parse_args()
    report = build_sos_eligibility_report(
        CsvStore(args.data_dir),
        team_registry_path=args.team_registry,
        competition_id=args.competition,
        season_id=args.season,
        previous_season_id=args.previous_season,
        as_of_utc=args.as_of_utc,
    )
    path = write_report(report, args.output)
    print(json.dumps({
        "status": "REPORT_WRITTEN",
        "report": str(path),
        "summary": report["summary"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
