"""Promote normalised ESPN statistics through approved identity and scope gates.

The archive remains immutable provider evidence. This module writes only when
ESPN source activity is authorised, the metric is in the approved scope pair,
the scope hash matches an immutable approval record, the ESPN team resolves to
an approved identity, and exactly one canonical fixture agrees.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from . import source_control
from .csv_store import CsvStore
from .espn_match_statistics import METRIC_REGISTRY_PATH, normalise_export
from .espn_statistics_scope import (
    DEFAULT_APPROVAL_PATH,
    DEFAULT_SCOPE_PATH,
    EspnScopeError,
    load_approvals,
    load_scope,
    require_pair,
    require_scope_approval,
)
from .identity_registry import validate_identity_registry_snapshot

SOURCE_ID = "espn"
PARSER_VERSION = "espn-canonical-statistics-v2"
EXPORT_NAME = "espn_statistics.json"
DEFAULT_IDENTITY_REGISTRY_PATH = (
    "data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json"
)

ESPN_COMPETITION_IDS = {
    "eng.1": "eng-pl",
    "eng.2": "eng-championship",
    "esp.1": "es-laliga",
    "esp.2": "esp-segunda-division",
    "ger.1": "de-bundesliga",
    "ita.1": "it-serie-a",
    "ita.2": "it-serie-b",
    "fra.1": "fr-ligue-1",
    "por.1": "pt-primeira-liga",
    "ned.1": "nl-eredivisie",
    "uefa.champions": "uefa-champions-league",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _hash(record: Mapping[str, object]) -> str:
    payload = "|".join(
        _clean(record.get(field))
        for field in (
            "fixture_id", "team_id", "statistic", "value", "unit", "source_id",
            "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
        )
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _season_id(competition_id: str, season_label: str) -> str:
    label = _clean(season_label).replace("/", "-")
    return f"{competition_id}:{label}" if label else ""


def _read_export(artifact: str | Path) -> dict[str, Any]:
    path = Path(artifact)
    if path.is_dir():
        candidates = sorted(path.rglob(EXPORT_NAME))
        if not candidates:
            raise FileNotFoundError(f"No {EXPORT_NAME} found under {path}")
        path = candidates[-1]
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("source_id") != SOURCE_ID:
        raise ValueError(f"{path} is not an ESPN summary export")
    if not isinstance(payload.get("observations"), list):
        raise ValueError(f"{path} has no observations list")
    return payload


def _identity_maps(
    registry_path: str | Path,
) -> tuple[dict[tuple[str, str, str], str], dict[str, set[str]]]:
    payload = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    validate_identity_registry_snapshot(payload)
    teams = {row["canonical_team_id"]: row for row in payload["canonical_teams"]}
    espn_links: dict[tuple[str, str, str], str] = {}
    openfootball_by_uuid: dict[str, set[str]] = {}
    for link in payload["source_links"]:
        canonical_team_id = _clean(link.get("canonical_team_id"))
        if link.get("link_status") != "approved" or not canonical_team_id:
            continue
        team = teams.get(canonical_team_id)
        if not team or team.get("identity_status") != "evidence_reviewed":
            continue
        source_id = _clean(link.get("source_id"))
        source_team_id = _clean(link.get("source_team_id"))
        competition_id = _clean(link.get("source_competition_id"))
        season_id = _clean(link.get("source_season_id"))
        if source_id == SOURCE_ID:
            espn_links[(source_team_id, competition_id, season_id)] = canonical_team_id
        elif source_id == "openfootball_football_json":
            openfootball_by_uuid.setdefault(canonical_team_id, set()).add(source_team_id)
    return espn_links, openfootball_by_uuid


def _resolve_team_ids(
    source_team_id: str,
    competition_id: str,
    season_id: str,
    links: Mapping[tuple[str, str, str], str],
    openfootball_by_uuid: Mapping[str, set[str]],
) -> set[str]:
    canonical_uuid = ""
    for key in (
        (source_team_id, competition_id, season_id),
        (source_team_id, competition_id, ""),
        (source_team_id, "", season_id),
        (source_team_id, "", ""),
    ):
        if key in links:
            canonical_uuid = links[key]
            break
    if not canonical_uuid:
        return set()
    candidates = {canonical_uuid}
    candidates.update(openfootball_by_uuid.get(canonical_uuid, set()))
    return candidates


def _team_match(fixture: Mapping[str, str], team_key: str, candidate_ids: set[str]) -> bool:
    return _clean(fixture.get(team_key)) in candidate_ids


def _within_one_day(left: str, right: str) -> bool:
    try:
        delta = datetime.fromisoformat(left) - datetime.fromisoformat(right)
    except ValueError:
        return False
    return abs(delta.days) <= 1


def _match_fixture(
    fixtures: list[dict[str, str]],
    *,
    home_ids: set[str],
    away_ids: set[str],
    competition_id: str,
    season_id: str,
    kickoff_date: str,
) -> tuple[dict[str, str] | None, str]:
    candidates = [
        fixture for fixture in fixtures
        if _clean(fixture.get("competition_id")) == competition_id
        and _clean(fixture.get("season_id")) == season_id
        and _clean(fixture.get("kickoff_date")) == kickoff_date
        and _team_match(fixture, "home_team_id", home_ids)
        and _team_match(fixture, "away_team_id", away_ids)
    ]
    if len(candidates) == 1:
        return candidates[0], "exact_date_and_teams"
    if len(candidates) > 1:
        return None, "ambiguous_canonical_fixture"
    nearby = [
        fixture for fixture in fixtures
        if _clean(fixture.get("competition_id")) == competition_id
        and _clean(fixture.get("season_id")) == season_id
        and _team_match(fixture, "home_team_id", home_ids)
        and _team_match(fixture, "away_team_id", away_ids)
        and _within_one_day(_clean(fixture.get("kickoff_date")), kickoff_date)
    ]
    if len(nearby) == 1:
        return nearby[0], "adjacent_local_date_and_teams"
    return None, "no_canonical_fixture" if not nearby else "ambiguous_canonical_fixture"


def _score(value: object) -> int | None:
    text = _clean(value)
    return int(text) if text.isdigit() else None


def _append_event(rows: list[dict[str, str]], event_id: str, payload: dict[str, str]) -> None:
    if not any(row.get("source_event_id") == event_id for row in rows):
        rows.append(payload)


def ingest_espn_statistics(
    store: CsvStore,
    artifact: str | Path,
    *,
    dry_run: bool = False,
    scope_path: str | Path = DEFAULT_SCOPE_PATH,
    approval_path: str | Path = DEFAULT_APPROVAL_PATH,
    identity_registry_path: str | Path = DEFAULT_IDENTITY_REGISTRY_PATH,
    metric_registry_path: str | Path = METRIC_REGISTRY_PATH,
) -> dict[str, Any]:
    source_control.require_source_operation(SOURCE_ID, "canonical_ingestion")
    export = _read_export(artifact)
    normalised = normalise_export(export, metric_registry_path=metric_registry_path)
    scope_error = ""
    approval: dict[str, Any] | None = None
    scope: dict[str, Any] | None = None
    try:
        scope = load_scope(scope_path, metric_registry_path=metric_registry_path)
        approvals = load_approvals(approval_path)
        approval = require_scope_approval(scope, approvals)
    except EspnScopeError as error:
        scope_error = str(error)

    fixtures = [dict(row) for row in store.read("fixtures")]
    results = {_clean(row.get("fixture_id")): row for row in store.read("results")}
    espn_links, openfootball_by_uuid = _identity_maps(identity_registry_path)
    observations = {
        _clean(item.get("source_event_id")): item
        for item in export.get("observations", [])
    }
    existing = {
        (_clean(row.get("fixture_id")), _clean(row.get("team_id")), _clean(row.get("statistic"))): row
        for row in store.read("match_statistics")
    }
    rows: list[dict[str, str]] = []
    identity_unresolved: list[dict[str, str]] = []
    scope_unresolved: list[dict[str, str]] = []
    unmatched: list[dict[str, str]] = []
    ambiguous: list[dict[str, str]] = []
    score_conflicts: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    already_present = 0
    matched_events: set[str] = set()

    for source_row in normalised["rows"]:
        event_id = _clean(source_row.get("source_event_id"))
        competition_id = ESPN_COMPETITION_IDS.get(_clean(source_row.get("competition_slug")))
        if not competition_id:
            _append_event(unmatched, event_id, {
                "source_event_id": event_id,
                "reason": "unsupported_espn_competition",
            })
            continue
        season_id = _season_id(competition_id, _clean(source_row.get("season_label")))
        home_ids = _resolve_team_ids(
            _clean(source_row.get("home_team_id")), competition_id, season_id,
            espn_links, openfootball_by_uuid,
        )
        away_ids = _resolve_team_ids(
            _clean(source_row.get("away_team_id")), competition_id, season_id,
            espn_links, openfootball_by_uuid,
        )
        if not home_ids or not away_ids:
            identity_unresolved.append({
                "source_event_id": event_id,
                "competition_id": competition_id,
                "season_id": season_id,
                "home_team_id": _clean(source_row.get("home_team_id")),
                "away_team_id": _clean(source_row.get("away_team_id")),
                "reason": "IDENTITY_UNRESOLVED",
            })
            continue
        if scope_error or scope is None or approval is None:
            scope_unresolved.append({
                "source_event_id": event_id,
                "competition_id": competition_id,
                "statistic": _clean(source_row.get("statistic")),
                "reason": scope_error or "SCOPE_APPROVAL_MISSING",
            })
            continue
        try:
            require_pair(
                scope,
                {"approvals": [approval]},
                competition_id=competition_id,
                metric=_clean(source_row.get("statistic")),
            )
        except EspnScopeError as error:
            scope_unresolved.append({
                "source_event_id": event_id,
                "competition_id": competition_id,
                "statistic": _clean(source_row.get("statistic")),
                "reason": error.code,
                "detail": str(error),
            })
            continue

        fixture, match_reason = _match_fixture(
            fixtures,
            home_ids=home_ids,
            away_ids=away_ids,
            competition_id=competition_id,
            season_id=season_id,
            kickoff_date=_clean(source_row.get("kickoff_utc"))[:10],
        )
        if fixture is None:
            target = ambiguous if "ambiguous" in match_reason else unmatched
            _append_event(target, event_id, {
                "source_event_id": event_id,
                "competition_id": competition_id,
                "season_id": season_id,
                "kickoff_utc": _clean(source_row.get("kickoff_utc")),
                "reason": match_reason,
            })
            continue

        fixture_id = _clean(fixture.get("fixture_id"))
        side = _clean(source_row.get("home_away"))
        canonical_team_id = _clean(
            fixture.get("home_team_id") if side == "home" else fixture.get("away_team_id")
        )
        if not canonical_team_id:
            identity_unresolved.append({
                "source_event_id": event_id,
                "fixture_id": fixture_id,
                "reason": "IDENTITY_UNRESOLVED",
            })
            continue
        result = results.get(fixture_id)
        observation = observations.get(event_id) or {}
        if result is not None:
            canonical_home = _score(result.get("home_score"))
            canonical_away = _score(result.get("away_score"))
            observed_home = _score(observation.get("home_goals"))
            observed_away = _score(observation.get("away_goals"))
            if (
                canonical_home is not None
                and canonical_away is not None
                and observed_home is not None
                and observed_away is not None
                and (canonical_home, canonical_away) != (observed_home, observed_away)
            ):
                _append_event(score_conflicts, event_id, {
                    "fixture_id": fixture_id,
                    "source_event_id": event_id,
                    "canonical_score": f"{canonical_home}-{canonical_away}",
                    "espn_score": f"{observed_home}-{observed_away}",
                })
                continue

        matched_events.add(event_id)
        key = (fixture_id, canonical_team_id, _clean(source_row.get("statistic")))
        previous = existing.get(key)
        if previous is not None:
            if _clean(previous.get("value")) == _clean(source_row.get("value")):
                already_present += 1
            else:
                conflicts.append({
                    "fixture_id": fixture_id,
                    "team_id": canonical_team_id,
                    "statistic": _clean(source_row.get("statistic")),
                    "existing_value": _clean(previous.get("value")),
                    "espn_value": _clean(source_row.get("value")),
                    "reason": "canonical_statistic_conflict",
                })
            continue
        row = {
            "fixture_id": fixture_id,
            "team_id": canonical_team_id,
            "statistic": _clean(source_row.get("statistic")),
            "value": _clean(source_row.get("value")),
            "unit": _clean(source_row.get("unit")),
            "source_id": SOURCE_ID,
            "source_url": _clean(source_row.get("source_url")),
            "retrieved_at_utc": _clean(source_row.get("retrieved_at_utc")),
            "parser_version": PARSER_VERSION,
            "source_record_id": _clean(source_row.get("source_record_id")),
        }
        row["record_hash"] = _hash(row)
        existing[key] = row
        rows.append(row)

    if rows and not dry_run:
        store.append("match_statistics", rows)
    if not rows and scope_error:
        status = "BLOCKED_SCOPE"
    elif rows and not dry_run:
        status = "INGESTED"
    elif rows:
        status = "DRY_RUN"
    else:
        status = "BLOCKED"
    report = {
        "schema_version": 1,
        "report_type": "espn_canonical_statistics_ingestion",
        "generated_at_utc": _now(),
        "source_id": SOURCE_ID,
        "artifact": str(artifact),
        "status": status,
        "dry_run": dry_run,
        "normalisation_status": normalised["status"],
        "normalised_row_count": normalised["row_count"],
        "normalisation_quarantined_count": normalised["quarantined_count"],
        "unmapped_metrics": normalised["unmapped_metrics"],
        "export_observation_count": len(export["observations"]),
        "matched_observation_count": len(matched_events),
        "rows_written": 0 if dry_run else len(rows),
        "rows_prepared": len(rows),
        "already_present_rows": already_present,
        "identity_unresolved_count": len(identity_unresolved),
        "scope_unresolved_count": len(scope_unresolved),
        "unmatched_count": len(unmatched),
        "ambiguous_count": len(ambiguous),
        "score_conflict_count": len(score_conflicts),
        "conflict_count": len(conflicts),
        "identity_unresolved": identity_unresolved,
        "scope_unresolved": scope_unresolved,
        "unmatched": unmatched,
        "ambiguous": ambiguous,
        "score_conflicts": score_conflicts,
        "conflicts": conflicts,
        "scope_error": scope_error,
        "scope_sha256": (scope or {}).get("sha256"),
        "scope_path": (scope or {}).get("path"),
        "approval_id": (approval or {}).get("approval_id"),
        "canonical_writes": ["match_statistics"] if rows and not dry_run else [],
        "prediction_use": False,
        "training_use": False,
    }
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# ESPN canonical statistics ingestion",
        "",
        f"- Generated UTC: {report['generated_at_utc']}",
        f"- Status: {report['status']}",
        f"- Normalisation status: {report['normalisation_status']}",
        f"- Export observations: {report['export_observation_count']}",
        f"- Normalised rows: {report['normalised_row_count']}",
        f"- Matched observations: {report['matched_observation_count']}",
        f"- Statistics rows written: {report['rows_written']}",
        f"- Already present: {report['already_present_rows']}",
        f"- Identity unresolved: {report['identity_unresolved_count']}",
        f"- Scope unresolved: {report['scope_unresolved_count']}",
        f"- Unmatched: {report['unmatched_count']}",
        f"- Ambiguous: {report['ambiguous_count']}",
        f"- Score conflicts: {report['score_conflict_count']}",
        f"- Statistic conflicts: {report['conflict_count']}",
        f"- Scope SHA-256: {report.get('scope_sha256')}",
        f"- Scope error: {report.get('scope_error') or 'none'}",
        "",
        "Only approved scope pairs, exact canonical identity, full-match records and "
        "score agreement are written. No fixture, result, identity, prediction or "
        "training record is created by this step.",
    ]
    for key in (
        "identity_unresolved", "scope_unresolved", "unmatched", "ambiguous",
        "score_conflicts", "conflicts",
    ):
        rows = report.get(key) or []
        if rows:
            lines.extend(["", f"## {key}", ""])
            lines.extend(f"- {json.dumps(row, sort_keys=True)}" for row in rows[:50])
    return "\n".join(lines) + "\n"


def write_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = (
        str(report["generated_at_utc"])
        .replace("-", "").replace(":", "").replace("+00:00", "Z")
    )
    path = output / f"espn_statistics_ingestion_{stamp}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--scope", default=DEFAULT_SCOPE_PATH)
    parser.add_argument("--approval", default=DEFAULT_APPROVAL_PATH)
    parser.add_argument("--identity-registry", default=DEFAULT_IDENTITY_REGISTRY_PATH)
    parser.add_argument("--metric-registry", default=METRIC_REGISTRY_PATH)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    report = ingest_espn_statistics(
        CsvStore(args.data_dir),
        args.artifact,
        dry_run=args.dry_run,
        scope_path=args.scope,
        approval_path=args.approval,
        identity_registry_path=args.identity_registry,
        metric_registry_path=args.metric_registry,
    )
    path = write_report(report, args.output)
    print(json.dumps({
        "status": report["status"],
        "report": str(path),
        "rows_written": report["rows_written"],
        "identity_unresolved": report["identity_unresolved_count"],
        "scope_unresolved": report["scope_unresolved_count"],
        "unmatched": report["unmatched_count"],
        "ambiguous": report["ambiguous_count"],
        "conflicts": report["conflict_count"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
