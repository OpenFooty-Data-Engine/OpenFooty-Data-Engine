"""Freeze a daily, evidence-gated forward corpus for the next seven days.

A fixture is never marked ready because it merely exists. The builder records a
named block reason for every candidate whose lifecycle, identity, schedule
evidence, history or package evidence is incomplete.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from .prediction_data_adapter import _kickoff_utc, _read_csv
from .prediction_evidence_package import build_prediction_evidence_package
from .prediction_readiness_diagnostics import history_feature_counts

FORWARD_CORPUS_VERSION = "openfooty-forward-corpus-v1"
FIXTURE_IDENTITY_REGISTRY_VERSION = "openfooty-fixture-identity-registry-v1"
SCHEDULE_EVIDENCE_REGISTRY_VERSION = "openfooty-fixture-schedule-evidence-v2"
MINIMUM_HISTORY = 10
EXCLUDED_STATUSES = frozenset(
    {"completed", "postponed", "cancelled", "canceled", "abandoned", "suspended", "delayed"}
)
READY_PACKAGE_STATES = frozenset({"FULL", "LIMITED"})


def _text(value: object) -> str:
    return str(value or "").strip()


def _utc(value: object) -> datetime | None:
    text = _text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    ).hexdigest()


def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_") or "fixture"


def _registry_available(path: str | Path, version: str, records_key: str) -> bool:
    target = Path(path)
    if not target.is_file():
        return False
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return (
        isinstance(payload, dict)
        and payload.get("registry_version") == version
        and isinstance(payload.get(records_key), list)
        and bool(payload.get(records_key))
    )


def _team_names(data_dir: Path) -> tuple[dict[str, str], set[str]]:
    by_id: dict[str, str] = {}
    seen: set[str] = set()
    duplicates: set[str] = set()
    for row in _read_csv(data_dir, "teams"):
        team_id = _text(row.get("team_id"))
        name = _text(row.get("name"))
        if not team_id or not name:
            continue
        folded = name.casefold()
        if folded in seen:
            duplicates.add(folded)
        seen.add(folded)
        by_id[team_id] = name
    return by_id, duplicates


def _active_seasons(data_dir: Path, competition_id: str, season_id: str) -> list[str]:
    seasons_path = data_dir / "seasons.csv"
    if not seasons_path.is_file():
        return [season_id]
    seasons = _read_csv(data_dir, "seasons")
    current = [row for row in seasons if row.get("season_id") == season_id]
    if len(current) != 1:
        return [season_id]
    try:
        current_start = datetime.fromisoformat(_text(current[0].get("start_date")))
    except ValueError:
        return [season_id]
    candidates = []
    for row in seasons:
        if row.get("competition_id") != competition_id or row.get("season_id") == season_id:
            continue
        try:
            start = datetime.fromisoformat(_text(row.get("start_date")))
            end = datetime.fromisoformat(_text(row.get("end_date")))
        except ValueError:
            continue
        if start < current_start and end < current_start:
            candidates.append((end, _text(row.get("season_id"))))
    if not candidates:
        return [season_id]
    latest_end = max(item[0] for item in candidates)
    previous = {season for end, season in candidates if end == latest_end and season}
    return [season_id, next(iter(previous))] if len(previous) == 1 else [season_id]


def _history_counts(
    data_dir: Path,
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    competition_id: str,
    season_ids: list[str],
) -> dict[str, int]:
    active = set(season_ids)
    scoped_fixtures = [
        row for row in fixtures
        if row.get("competition_id") == competition_id and row.get("season_id") in active
    ]
    scoped_ids = {row.get("fixture_id") for row in scoped_fixtures}
    scoped_results = [row for row in results if row.get("fixture_id") in scoped_ids]
    return history_feature_counts(scoped_fixtures, scoped_results)


def _write_frozen(path: Path, payload: Mapping[str, Any]) -> None:
    text = json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != text:
        raise FileExistsError(f"Refusing to overwrite a different frozen record: {path}")
    path.write_text(text, encoding="utf-8")


def _request_for_fixture(
    fixture: Mapping[str, str],
    *,
    names: Mapping[str, str],
    duplicates: set[str],
    run_date: str,
) -> tuple[dict[str, str] | None, list[str]]:
    home_id = _text(fixture.get("home_team_id"))
    away_id = _text(fixture.get("away_team_id"))
    home_name = names.get(home_id, "") if home_id else ""
    away_name = names.get(away_id, "") if away_id else ""
    blockers: list[str] = []
    if not home_name or not away_name:
        blockers.append("TEAM_IDENTITY_UNRESOLVED")
    if home_name.casefold() in duplicates or away_name.casefold() in duplicates:
        blockers.append("TEAM_NAME_NOT_UNIQUE")
    if blockers:
        return None, blockers
    fixture_id = _text(fixture.get("fixture_id"))
    request_id = f"forward-{run_date.replace('-', '')}-{fixture_id}"
    if len(request_id) > 79:
        request_id = f"forward-{run_date.replace('-', '')}-{hashlib.sha256(fixture_id.encode()).hexdigest()[:32]}"
    return {
        "request_id": request_id,
        "competition_id": _text(fixture.get("competition_id")),
        "season_id": _text(fixture.get("season_id")),
        "home_team": home_name,
        "away_team": away_name,
        "kickoff_date": _text(fixture.get("kickoff_date")),
    }, []


def build_forward_corpus(
    *,
    data_dir: str | Path,
    team_registry_path: str | Path,
    fixture_registry_path: str | Path,
    schedule_evidence_path: str | Path,
    now_utc: str,
    horizon_days: int = 7,
    freshness_limit_hours: float = 24,
) -> dict[str, Any]:
    now = _utc(now_utc)
    if now is None:
        raise ValueError("now_utc must be timezone-aware")
    if isinstance(horizon_days, bool) or not isinstance(horizon_days, int) or horizon_days < 1:
        raise ValueError("horizon_days must be an integer >= 1")
    root = Path(data_dir)
    run_date = now.date().isoformat()
    window_end = now + timedelta(days=horizon_days)
    fixtures = _read_csv(root, "fixtures")
    results = _read_csv(root, "results")
    names, duplicate_names = _team_names(root)
    fixture_registry_ready = _registry_available(
        fixture_registry_path, FIXTURE_IDENTITY_REGISTRY_VERSION, "canonical_fixtures"
    )
    schedule_registry_ready = _registry_available(
        schedule_evidence_path, SCHEDULE_EVIDENCE_REGISTRY_VERSION, "schedule_evidence"
    )

    candidates: list[dict[str, Any]] = []
    excluded_by_status: Counter[str] = Counter()
    for fixture in fixtures:
        source_date = _text(fixture.get("kickoff_date"))[:10]
        try:
            date_in_window = now.date() <= datetime.fromisoformat(source_date).date() <= window_end.date()
        except ValueError:
            date_in_window = False
        if not date_in_window:
            continue
        status = _text(fixture.get("status")).casefold()
        if status in EXCLUDED_STATUSES:
            excluded_by_status[status or "unknown"] += 1
            continue
        kickoff, kickoff_error = _kickoff_utc(fixture)
        kickoff_at = _utc(kickoff) if kickoff else None
        if kickoff_at is not None and not (now < kickoff_at <= window_end):
            continue
        candidates.append({
            "fixture": fixture,
            "kickoff_utc": _stamp(kickoff_at) if kickoff_at else None,
            "kickoff_error": kickoff_error,
        })
    candidates.sort(key=lambda item: (
        item["kickoff_utc"] or "",
        _text(item["fixture"].get("fixture_id")),
    ))

    records: list[dict[str, Any]] = []
    for item in candidates:
        fixture = item["fixture"]
        fixture_id = _text(fixture.get("fixture_id"))
        competition_id = _text(fixture.get("competition_id"))
        season_id = _text(fixture.get("season_id"))
        status = _text(fixture.get("status")).casefold()
        block_reasons: list[str] = []
        if status != "scheduled":
            block_reasons.append(f"LIFECYCLE_NOT_ELIGIBLE:{status or 'unknown'}")
        if item["kickoff_error"] or not item["kickoff_utc"]:
            block_reasons.append(f"KICKOFF_UNRESOLVED:{item['kickoff_error'] or 'missing'}")
        if not fixture_registry_ready:
            block_reasons.append("FIXTURE_IDENTITY_UNRESOLVED")
        if not schedule_registry_ready:
            block_reasons.append("SCHEDULE_UNCONFIRMED")
        season_ids = _active_seasons(root, competition_id, season_id)
        counts = _history_counts(root, fixtures, results, competition_id, season_ids)
        prior = int(counts.get(fixture_id, 0))
        if prior < MINIMUM_HISTORY:
            block_reasons.append("INSUFFICIENT_HISTORY")
        request, request_blockers = _request_for_fixture(
            fixture,
            names=names,
            duplicates=duplicate_names,
            run_date=run_date,
        )
        block_reasons.extend(request_blockers)
        record: dict[str, Any] = {
            "record_type": "forward_fixture",
            "run_date_utc": run_date,
            "fixture_id": fixture_id,
            "competition_id": competition_id,
            "season_id": season_id,
            "kickoff_utc": item["kickoff_utc"],
            "source_status": status or None,
            "history_prior_completed_matches": prior,
            "minimum_history": MINIMUM_HISTORY,
            "block_reasons": sorted(set(block_reasons)),
            "package_sha256": None,
            "package_path": None,
            "readiness_status": None,
            "readiness_blockers": [],
        }
        if not block_reasons and request is not None:
            try:
                package = build_prediction_evidence_package(
                    request,
                    data_dir=root,
                    team_registry_path=team_registry_path,
                    fixture_registry_path=fixture_registry_path,
                    schedule_evidence_path=schedule_evidence_path,
                    freshness_limit_hours=float(freshness_limit_hours),
                    now=now,
                    as_of_utc=_stamp(now),
                )
            except (ValueError, KeyError, TypeError) as error:
                record["block_reasons"] = [f"PACKAGE_BUILD_FAILED:{type(error).__name__}:{error}"]
            else:
                record["package_sha256"] = package["package_sha256"]
                record["package"] = package
                record["readiness_status"] = (package.get("readiness") or {}).get("status")
                record["readiness_blockers"] = sorted(
                    set((package.get("readiness") or {}).get("blockers") or [])
                )
                if record["readiness_status"] not in READY_PACKAGE_STATES:
                    record["block_reasons"] = [
                        f"PACKAGE_READINESS_BLOCKED:{reason}"
                        for reason in record["readiness_blockers"]
                    ] or ["PACKAGE_READINESS_BLOCKED"]
        record["record_sha256"] = _sha256({
            key: value for key, value in record.items()
            if key not in {"package", "package_path", "record_path"}
        })
        records.append(record)

    block_reason_counts = Counter(
        reason for record in records for reason in record["block_reasons"]
    )
    ready_count = sum(
        1 for record in records
        if record["readiness_status"] in READY_PACKAGE_STATES and not record["block_reasons"]
    )
    blocked_count = len(records) - ready_count
    if not records and excluded_by_status:
        status = "NO_FORWARD_CANDIDATES"
    elif not records:
        status = "NO_FIXTURES_IN_HORIZON"
    elif ready_count == 0:
        status = "BLOCKED"
    elif blocked_count:
        status = "PARTIAL"
    else:
        status = "READY"
    manifest = {
        "schema_version": 1,
        "report_type": "forward_corpus",
        "forward_corpus_version": FORWARD_CORPUS_VERSION,
        "status": status,
        "run_date_utc": run_date,
        "generated_at_utc": _stamp(now),
        "window": {
            "start_utc_exclusive": _stamp(now),
            "end_utc_inclusive": _stamp(window_end),
            "horizon_days": horizon_days,
        },
        "fixtures_in_horizon": len(records) + sum(excluded_by_status.values()),
        "forward_candidates": len(records),
        "excluded_by_status": dict(sorted(excluded_by_status.items())),
        "ready_packages": ready_count,
        "blocked_packages": blocked_count,
        "block_reason_counts": dict(sorted(block_reason_counts.items())),
        "records": records,
        "evidence": {
            "team_registry": str(team_registry_path),
            "fixture_registry": str(fixture_registry_path),
            "schedule_evidence": str(schedule_evidence_path),
            "fixture_registry_ready": fixture_registry_ready,
            "schedule_evidence_ready": schedule_registry_ready,
            "freshness_limit_hours": freshness_limit_hours,
        },
        "boundaries": {
            "provider_requests": 0,
            "canonical_writes": 0,
            "model_predictions": 0,
            "packages_overwritten": 0,
        },
    }
    manifest["manifest_sha256"] = _sha256(manifest)
    return manifest


def write_forward_corpus(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    run_date = _text(report.get("run_date_utc"))
    if not run_date:
        raise ValueError("run_date_utc is required")
    run_dir = output / "forward_corpus" / run_date
    run_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for record in report.get("records") or []:
        item = dict(record)
        slug = _slug(_text(item.get("fixture_id")))
        package = item.pop("package", None)
        if isinstance(package, dict) and package.get("package_sha256"):
            package_path = run_dir / f"{slug}_{package['package_sha256']}.json"
            _write_frozen(package_path, package)
            item["package_path"] = str(package_path)
        record_path = run_dir / f"{slug}_{item['record_sha256'][:16]}.json"
        _write_frozen(record_path, item)
        item["record_path"] = str(record_path)
        records.append(item)
    manifest = dict(report)
    manifest["records"] = records
    manifest["manifest_sha256"] = _sha256({
        key: value for key, value in manifest.items() if key != "manifest_sha256"
    })
    path = output / f"forward_corpus_{run_date}_{manifest['manifest_sha256'][:16]}.json"
    _write_frozen(path, manifest)
    return path


def render_forward_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Forward corpus (BT-05)",
        "",
        f"- Status: `{report['status']}`",
        f"- Run date: `{report['run_date_utc']}`",
        f"- Window: `{report['window']['start_utc_exclusive']}` to `{report['window']['end_utc_inclusive']}`",
        f"- Fixtures in horizon: {report['fixtures_in_horizon']}",
        f"- Forward candidates: {report['forward_candidates']}",
        f"- Excluded by status: {report['excluded_by_status']}",
        f"- Ready packages: {report['ready_packages']}",
        f"- Blocked packages: {report['blocked_packages']}",
        "",
        "## Block reasons",
        "",
        "| Reason | Count |",
        "|---|---:|",
    ]
    for reason, count in report["block_reason_counts"].items():
        lines.append(f"| `{reason}` | {count} |")
    lines.extend(
        [
            "",
            "## Records",
            "",
            "| Fixture | Kickoff | Status | History | Readiness | Reasons |",
            "|---|---|---|---:|---|---|",
        ]
    )
    for record in report["records"]:
        reasons = "<br>".join(f"`{item}`" for item in record["block_reasons"]) or "—"
        lines.append(
            f"| `{record['fixture_id']}` | {record['kickoff_utc']} | "
            f"{record['source_status'] or 'unknown'} | {record['history_prior_completed_matches']} | "
            f"{record['readiness_status'] or '—'} | {reasons} |"
        )
    lines.extend(
        [
            "",
            "No provider request, canonical write or model prediction was performed.",
            "",
        ]
    )
    return "\n".join(lines)
