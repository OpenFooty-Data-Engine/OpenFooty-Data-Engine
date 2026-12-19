"""Classify every forward fixture by deciding reason, recovery path and sources."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Mapping

REPORT_VERSION = "openfooty-forward-readiness-classification-v1"

_REASON_RULES: tuple[tuple[str, str, tuple[str, ...], bool], ...] = (
    ("INSUFFICIENT_HISTORY", "none: wait for completed matches", (), False),
    ("FIXTURE_IDENTITY_UNRESOLVED", "build-forward-evidence; owner identity approval", (), False),
    ("SCHEDULE_UNCONFIRMED", "build-forward-evidence; schedule review", (), False),
    ("LIFECYCLE_NOT_ELIGIBLE", "collect-football-data; lifecycle confirmation", (), False),
    ("missing_results", "complete-football-data; result reconciliation", ("openfootball_football_json", "espn", "pitchapi"), True),
    ("tactics", "collect-cornerflick-statistics / collect-pitchapi-match-statistics", ("cornerflick", "pitchapi", "espn"), True),
    ("rated_opponents", "collect-football-data; history/standings coverage", ("openfootball_football_json", "espn"), True),
    ("recent_matches", "collect-football-data; history coverage", ("openfootball_football_json", "espn"), True),
    ("venue_matches", "collect-football-data; venue history coverage", ("openfootball_football_json", "espn"), True),
)


def _load_package(path: object) -> dict[str, Any] | None:
    if not path:
        return None
    package_path = Path(str(path))
    if not package_path.is_file():
        return None
    payload = json.loads(package_path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else None


def _reason(value: str) -> tuple[str, tuple[str, ...], bool]:
    if value == "READY":
        return "none: already ready", (), True
    for token, worker, providers, recoverable in _REASON_RULES:
        if token in value:
            return worker, providers, recoverable
    return "manual review", (), False


def _statistics_sources(package: Mapping[str, Any] | None) -> list[str]:
    if not package:
        return []
    profiles = ((package.get("response_v2") or {}).get("team_profiles") or {})
    sources: set[str] = set()
    for profile in profiles.values():
        for match in (profile or {}).get("recent_matches") or []:
            if not match.get("statistics"):
                continue
            for provenance in match.get("source_provenance") or []:
                source_id = str(provenance.get("source_id") or "").strip()
                if source_id:
                    sources.add(source_id)
    return sorted(sources)


def classify_forward_report(
    forward_report: Mapping[str, Any],
    *,
    generated_at_utc: str | None = None,
    package_loader: Callable[[object], dict[str, Any] | None] | None = None,
) -> dict[str, Any]:
    loader = package_loader or _load_package
    generated = str(generated_at_utc or forward_report.get("generated_at_utc") or "")
    fixtures: list[dict[str, Any]] = []
    by_competition: dict[str, dict[str, int]] = defaultdict(
        lambda: {"FULL": 0, "LIMITED": 0, "BLOCKED": 0}
    )
    for record in forward_report.get("records") or []:
        reasons = list(record.get("block_reasons") or [])
        readiness = str(record.get("readiness_status") or "BLOCKED")
        if reasons:
            deciding = reasons[0]
        else:
            deciding = "READY" if readiness in {"FULL", "LIMITED"} else "UNCLASSIFIED"
        worker, providers, recoverable = _reason(deciding)
        package = loader(record.get("package_path"))
        fixture = {
            "fixture_id": record.get("fixture_id"),
            "competition_id": record.get("competition_id"),
            "season_id": record.get("season_id"),
            "kickoff_utc": record.get("kickoff_utc"),
            "readiness_status": readiness,
            "block_reasons": reasons,
            "deciding_reason": deciding,
            "recovery_worker": worker,
            "candidate_providers": list(providers),
            "recoverable": recoverable,
            "statistics_sources": _statistics_sources(package),
            "package_available": package is not None,
        }
        fixtures.append(fixture)
        by_competition[str(record.get("competition_id") or "unknown")][
            readiness if readiness in {"FULL", "LIMITED", "BLOCKED"} else "BLOCKED"
        ] += 1

    competition_rows = [
        {"competition_id": competition_id, **counts}
        for competition_id, counts in sorted(by_competition.items())
    ]
    report = {
        "schema_version": 1,
        "report_type": "forward_readiness_classification",
        "report_version": REPORT_VERSION,
        "generated_at_utc": generated,
        "forward_generated_at_utc": forward_report.get("generated_at_utc"),
        "run_date_utc": forward_report.get("run_date_utc"),
        "fixtures_in_horizon": len(fixtures),
        "status_counts": dict(Counter(fixture["readiness_status"] for fixture in fixtures)),
        "reason_counts": dict(Counter(fixture["deciding_reason"] for fixture in fixtures)),
        "recoverable_count": sum(fixture["recoverable"] for fixture in fixtures),
        "unrecoverable_count": sum(not fixture["recoverable"] for fixture in fixtures),
        "by_competition": competition_rows,
        "fixtures": fixtures,
        "model_predictions": "NO_MODEL_PREDICTIONS",
        "model_skill_claim": False,
        "boundaries": {"provider_requests": 0, "canonical_writes": 0, "model_predictions": 0},
    }
    return report


def render_forward_readiness_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Forward readiness classification (PR-06)",
        "",
        f"- Fixtures in horizon: {report['fixtures_in_horizon']}",
        f"- Status counts: {json.dumps(report['status_counts'], sort_keys=True)}",
        f"- Recoverable blockers: {report['recoverable_count']}",
        f"- Unrecoverable or owner-gated blockers: {report['unrecoverable_count']}",
        "",
        "## By competition",
        "",
        "| Competition | FULL | LIMITED | BLOCKED |",
        "|---|---:|---:|---:|",
    ]
    for row in report["by_competition"]:
        lines.append(
            f"| `{row['competition_id']}` | {row['FULL']} | {row['LIMITED']} | {row['BLOCKED']} |"
        )
    lines.extend([
        "",
        "## Deciding reasons",
        "",
        "| Reason | Count | Recovery worker | Recoverable |",
        "|---|---:|---|---|",
    ])
    seen = set()
    for fixture in report["fixtures"]:
        reason = fixture["deciding_reason"]
        if reason in seen:
            continue
        seen.add(reason)
        lines.append(
            f"| `{reason}` | {report['reason_counts'].get(reason, 0)} | "
            f"{fixture['recovery_worker']} | {fixture['recoverable']} |"
        )
    lines.extend([
        "",
        "## Fixture decisions",
        "",
        "| Fixture | Competition | Status | Deciding reason | Statistics sources |",
        "|---|---|---|---|---|",
    ])
    for fixture in report["fixtures"]:
        lines.append(
            f"| `{fixture['fixture_id']}` | `{fixture['competition_id']}` | "
            f"{fixture['readiness_status']} | `{fixture['deciding_reason']}` | "
            f"{', '.join(fixture['statistics_sources']) or 'none'} |"
        )
    lines.extend([
        "",
        "No model prediction exists. No accuracy, Brier score, log loss or calibration is reported.",
        "",
    ])
    return "\n".join(lines)


def write_forward_readiness_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = str(report["generated_at_utc"]).replace("-", "").replace(":", "").replace("+00:00", "Z")
    path = output / f"forward_readiness_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(
        render_forward_readiness_markdown(report), encoding="utf-8"
    )
    return path
