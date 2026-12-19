"""Measure provisional tactical eligibility and metric completeness separately."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Mapping

REPORT_VERSION = "openfooty-tactical-coverage-report-v1"
PROVISIONAL_MIN_MATCHES = 3

TACTICAL_GROUPS: dict[str, tuple[str, ...]] = {
    "defensive_structure": ("tackles", "interceptions", "clearances"),
    "playing_style": ("passes", "possession"),
    "attacking_approach": ("shots", "shots_on_target", "expected_goals"),
    "tactical_compatibility": ("formation", "tactical_interaction"),
}

_ALIASES = {
    "tackles": "tackles",
    "matchstatsheaderstackles": "tackles",
    "interceptions": "interceptions",
    "clearances": "clearances",
    "effectiveclearance": "clearances",
    "passes": "passes",
    "accuratepasses": "passes",
    "accuratepass": "passes",
    "possession": "possession",
    "possessionpercent": "possession",
    "ballpossession": "possession",
    "ballpossesion": "possession",
    "shots": "shots",
    "totalshots": "shots",
    "totalshotsongoal": "shots",
    "shotsontarget": "shots_on_target",
    "shotsongoal": "shots_on_target",
    "expectedgoals": "expected_goals",
    "xg": "expected_goals",
    "formation": "formation",
    "formations": "formation",
    "tacticalinteraction": "tactical_interaction",
}


def metric_family(value: object) -> str | None:
    key = re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())
    return _ALIASES.get(key)


def _utc(value: object) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def _age_days(value: object, generated_at: datetime) -> float | None:
    parsed = _utc(value)
    if parsed is None:
        return None
    return round((generated_at - parsed).total_seconds() / 86400, 3)


def _team_summary(profile: Mapping[str, Any], generated_at: datetime) -> dict[str, Any]:
    matches = profile.get("recent_matches") or []
    metric_presence = {group: 0 for group in TACTICAL_GROUPS}
    complete_matches = {group: 0 for group in TACTICAL_GROUPS}
    statistics_matches = 0
    observation_ages: list[float] = []
    for match in matches:
        statistics = match.get("statistics") or {}
        families = {
            family
            for name in statistics
            if (family := metric_family(name)) is not None
        }
        if statistics:
            statistics_matches += 1
        for group, required in TACTICAL_GROUPS.items():
            present = families & set(required)
            metric_presence[group] += len(present)
            if set(required) <= families:
                complete_matches[group] += 1
        for provenance in match.get("source_provenance") or []:
            age = _age_days(provenance.get("retrieved_at_utc"), generated_at)
            if age is not None:
                observation_ages.append(age)
    recent_count = len(matches)
    return {
        "canonical_team_id": profile.get("canonical_team_id"),
        "team_name": profile.get("team_name"),
        "recent_matches": recent_count,
        "statistics_matches": statistics_matches,
        "provisional_eligible": statistics_matches >= PROVISIONAL_MIN_MATCHES,
        "metric_presence_matches": metric_presence,
        "metric_complete_matches": complete_matches,
        "observation_age_days_max": max(observation_ages) if observation_ages else None,
        "observation_age_days_median": (
            sorted(observation_ages)[len(observation_ages) // 2]
            if observation_ages else None
        ),
    }


def _load_package(path: str | Path | None) -> dict[str, Any] | None:
    if not path:
        return None
    package_path = Path(path)
    if not package_path.is_file():
        return None
    payload = json.loads(package_path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else None


def build_tactical_coverage_report(
    forward_report: Mapping[str, Any],
    *,
    generated_at_utc: str | None = None,
    package_loader: Callable[[str | Path | None], dict[str, Any] | None] | None = None,
) -> dict[str, Any]:
    generated_text = generated_at_utc or str(forward_report.get("generated_at_utc") or "")
    generated_at = _utc(generated_text)
    if generated_at is None:
        raise ValueError("generated_at_utc must be timezone-aware")
    loader = package_loader or _load_package

    fixtures: list[dict[str, Any]] = []
    teams: dict[str, dict[str, Any]] = {}
    for record in forward_report.get("records") or []:
        package = loader(record.get("package_path"))
        fixture = {
            "fixture_id": record.get("fixture_id"),
            "competition_id": record.get("competition_id"),
            "season_id": record.get("season_id"),
            "kickoff_utc": record.get("kickoff_utc"),
            "readiness_status": record.get("readiness_status"),
            "block_reasons": list(record.get("block_reasons") or []),
            "home": None,
            "away": None,
        }
        if package is not None:
            profiles = ((package.get("response_v2") or {}).get("team_profiles") or {})
            for side in ("home", "away"):
                profile = profiles.get(side)
                if not isinstance(profile, Mapping):
                    continue
                summary = _team_summary(profile, generated_at)
                fixture[side] = summary
                team_id = str(summary.get("canonical_team_id") or "")
                if not team_id:
                    continue
                existing = teams.get(team_id)
                if existing is None:
                    teams[team_id] = {**summary, "competitions": {fixture["competition_id"]}}
                else:
                    existing["competitions"].add(fixture["competition_id"])
        fixtures.append(fixture)

    by_competition: dict[str, dict[str, Any]] = {}
    for fixture in fixtures:
        competition = by_competition.setdefault(fixture["competition_id"], {
            "fixtures": 0,
            "ready": 0,
            "blocked": 0,
            "team_ids": set(),
        })
        competition["fixtures"] += 1
        if fixture["readiness_status"] in {"FULL", "LIMITED"} and not fixture["block_reasons"]:
            competition["ready"] += 1
        else:
            competition["blocked"] += 1
        for side in ("home", "away"):
            if fixture[side]:
                competition["team_ids"].add(fixture[side]["canonical_team_id"])

    competition_rows = []
    for competition_id, row in sorted(by_competition.items()):
        competition_teams = [
            team for team in teams.values()
            if competition_id in team["competitions"]
        ]
        competition_rows.append({
            "competition_id": competition_id,
            "fixtures": row["fixtures"],
            "ready": row["ready"],
            "blocked": row["blocked"],
            "teams": len(competition_teams),
            "teams_with_provisional_eligibility": sum(
                team["provisional_eligible"] for team in competition_teams
            ),
            "teams_with_defensive_structure": sum(
                team["metric_complete_matches"]["defensive_structure"] > 0
                for team in competition_teams
            ),
            "teams_with_playing_style": sum(
                team["metric_complete_matches"]["playing_style"] > 0
                for team in competition_teams
            ),
            "teams_with_attacking_approach": sum(
                team["metric_complete_matches"]["attacking_approach"] > 0
                for team in competition_teams
            ),
            "teams_with_tactical_compatibility": sum(
                team["metric_complete_matches"]["tactical_compatibility"] > 0
                for team in competition_teams
            ),
        })

    report = {
        "schema_version": 1,
        "report_type": "tactical_coverage_report",
        "report_version": REPORT_VERSION,
        "generated_at_utc": generated_at.isoformat().replace("+00:00", "Z"),
        "forward_generated_at_utc": forward_report.get("generated_at_utc"),
        "forward_run_date_utc": forward_report.get("run_date_utc"),
        "fixtures_in_horizon": len(fixtures),
        "ready_packages": sum(
            fixture["readiness_status"] in {"FULL", "LIMITED"} and not fixture["block_reasons"]
            for fixture in fixtures
        ),
        "blocked_packages": sum(
            not (fixture["readiness_status"] in {"FULL", "LIMITED"} and not fixture["block_reasons"])
            for fixture in fixtures
        ),
        "teams": len(teams),
        "teams_with_provisional_eligibility": sum(
            team["provisional_eligible"] for team in teams.values()
        ),
        "metric_groups": {
            group: list(required) for group, required in TACTICAL_GROUPS.items()
        },
        "by_competition": competition_rows,
        "team_details": [
            {**team, "competitions": sorted(team["competitions"])}
            for team in sorted(teams.values(), key=lambda row: str(row.get("canonical_team_id")))
        ],
        "fixtures": fixtures,
        "model_predictions": "NO_MODEL_PREDICTIONS",
        "model_skill_claim": False,
    }
    return report


def render_tactical_coverage_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Tactical coverage (PR-04)",
        "",
        f"- Forward fixtures: {report['fixtures_in_horizon']}",
        f"- Ready packages: {report['ready_packages']}",
        f"- Blocked packages: {report['blocked_packages']}",
        f"- Distinct teams: {report['teams']}",
        f"- Teams with at least {PROVISIONAL_MIN_MATCHES} statistics-bearing matches: "
        f"{report['teams_with_provisional_eligibility']}",
        "",
        "Provisional eligibility and metric completeness are separate measurements. "
        "A statistics-bearing match is not necessarily complete for any tactical group.",
        "",
        "## By competition",
        "",
        "| Competition | Fixtures | Ready | Blocked | Teams | Provisional | Defensive | Playing | Attacking | Compatibility |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report["by_competition"]:
        lines.append(
            f"| `{row['competition_id']}` | {row['fixtures']} | {row['ready']} | "
            f"{row['blocked']} | {row['teams']} | {row['teams_with_provisional_eligibility']} | "
            f"{row['teams_with_defensive_structure']} | {row['teams_with_playing_style']} | "
            f"{row['teams_with_attacking_approach']} | {row['teams_with_tactical_compatibility']} |"
        )
    lines.extend([
        "",
        "## Metric groups",
        "",
        "| Group | Required metrics |",
        "|---|---|",
    ])
    for group, required in report["metric_groups"].items():
        lines.append(f"| `{group}` | {', '.join(f'`{name}`' for name in required)} |")
    lines.extend([
        "",
        "No model prediction exists. No accuracy, Brier score, log loss or calibration is reported.",
        "",
    ])
    return "\n".join(lines)


def write_tactical_coverage_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = str(report["generated_at_utc"]).replace("-", "").replace(":", "").replace("+00:00", "Z")
    path = output / f"tactical_coverage_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(
        render_tactical_coverage_markdown(report), encoding="utf-8"
    )
    return path
