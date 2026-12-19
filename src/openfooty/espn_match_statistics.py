"""Normalise the private ESPN summary archive into long-format statistics rows.

The archive remains provider evidence. This module does not bind canonical
identity, does not write canonical rows and never invents a missing metric.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from .adapters.espn_summaries import canonical_sha256, load_archive_index, parse_numeric

SOURCE_ID = "espn"
PARSER_VERSION = "espn-match-statistics-v2"
METRIC_REGISTRY_PATH = "config/match_statistic_metrics.v1.json"


class EspnStatisticsError(ValueError):
    """The ESPN archive or metric registry is not safe to normalise."""


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _format_value(value: float, *, integer: bool) -> str:
    if integer:
        if not float(value).is_integer():
            raise ValueError("integer metric has a fractional value")
        return str(int(value))
    return str(int(value)) if float(value).is_integer() else str(value)


def load_metric_registry(path: str | Path = METRIC_REGISTRY_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != "match-statistic-metrics-v1":
        raise EspnStatisticsError("unsupported metric registry schema_version")
    metrics = payload.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        raise EspnStatisticsError("metric registry must contain a non-empty metrics list")
    by_name: dict[str, dict[str, Any]] = {}
    by_alias: dict[str, str] = {}
    for index, item in enumerate(metrics):
        if not isinstance(item, dict):
            raise EspnStatisticsError(f"metric registry row {index} must be an object")
        name = _clean(item.get("name"))
        unit = _clean(item.get("unit"))
        priority = item.get("priority")
        if not name or not unit:
            raise EspnStatisticsError(f"metric registry row {index} is missing name or unit")
        if name in by_name:
            raise EspnStatisticsError(f"duplicate metric name {name!r}")
        if priority not in {1, 2, 3}:
            raise EspnStatisticsError(f"metric {name!r} has invalid priority")
        aliases = item.get("aliases") or []
        if not isinstance(aliases, list):
            raise EspnStatisticsError(f"metric {name!r} aliases must be a list")
        by_name[name] = {**item, "name": name, "unit": unit}
        by_alias[name] = name
        for alias in aliases:
            alias_text = _clean(alias)
            if not alias_text:
                raise EspnStatisticsError(f"metric {name!r} has an empty alias")
            if alias_text in by_alias and by_alias[alias_text] != name:
                raise EspnStatisticsError(f"metric alias {alias_text!r} is ambiguous")
            by_alias[alias_text] = name
    return {"metrics": by_name, "aliases": by_alias, "source": str(path)}


def _verify_observation(observation: Mapping[str, Any]) -> None:
    if observation.get("source_id") != SOURCE_ID:
        raise EspnStatisticsError("observation has the wrong source_id")
    if observation.get("status") != "completed":
        raise EspnStatisticsError("observation is not completed")
    teams = observation.get("teams")
    if not isinstance(teams, list) or len(teams) != 2:
        raise EspnStatisticsError("observation must contain two team rows")
    if [team.get("home_away") for team in teams] != ["home", "away"]:
        raise EspnStatisticsError("observation teams must be ordered home then away")
    team_stats_hash = canonical_sha256(teams)
    if team_stats_hash != observation.get("team_stats_sha256"):
        raise EspnStatisticsError("team statistics SHA-256 mismatch")
    result_hash = canonical_sha256({
        "home_score_raw": observation.get("home_score_raw"),
        "away_score_raw": observation.get("away_score_raw"),
        "home_goals": observation.get("home_goals"),
        "away_goals": observation.get("away_goals"),
    })
    if result_hash != observation.get("match_result_sha256"):
        raise EspnStatisticsError("match result SHA-256 mismatch")
    record_hash = canonical_sha256({
        "team_stats_sha256": team_stats_hash,
        "match_result_sha256": result_hash,
    })
    if record_hash != observation.get("record_sha256"):
        raise EspnStatisticsError("record SHA-256 mismatch")


def _row_hash(row: Mapping[str, Any]) -> str:
    payload = json.dumps(
        {key: value for key, value in row.items() if key != "record_hash"},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def normalise_observation(
    observation: Mapping[str, Any], registry: Mapping[str, Any]
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    """Return rows, quarantined metrics and unmapped native metric names."""
    _verify_observation(observation)
    if _clean(observation.get("period_scope") or "FULL_MATCH") != "FULL_MATCH":
        return [], [{
            "source_event_id": _clean(observation.get("source_event_id")),
            "reason": "PERIOD_NOT_FULL_MATCH",
            "period_scope": _clean(observation.get("period_scope")),
        }], []

    rows: list[dict[str, str]] = []
    quarantined: list[dict[str, str]] = []
    unmapped: list[str] = []
    seen: dict[tuple[str, str], str] = {}
    source_url = _clean(observation.get("summary_source_url"))
    retrieved_at = _clean(observation.get("source_retrieved_at_utc"))
    event_id = _clean(observation.get("source_event_id"))
    competition_slug = _clean(observation.get("competition_slug"))
    season_label = _clean(observation.get("season_label"))

    for team in observation.get("teams") or []:
        team_id = _clean(team.get("team_id"))
        side = _clean(team.get("home_away"))
        if not team_id or side not in {"home", "away"}:
            raise EspnStatisticsError("team row is missing identity")
        for native_name, raw_value in sorted((team.get("metrics") or {}).items()):
            native = _clean(native_name)
            canonical = registry["aliases"].get(native)
            if canonical is None:
                unmapped.append(native)
                continue
            spec = registry["metrics"][canonical]
            value = parse_numeric(raw_value)
            if value is None:
                continue
            if spec.get("integer") is True:
                if value < 0 or not float(value).is_integer():
                    quarantined.append({
                        "source_event_id": event_id,
                        "team_id": team_id,
                        "statistic": canonical,
                        "reason": "INVALID_INTEGER",
                        "value": str(raw_value),
                    })
                    continue
            if spec.get("unit") == "percent" and not 0 <= value <= 100:
                quarantined.append({
                    "source_event_id": event_id,
                    "team_id": team_id,
                    "statistic": canonical,
                    "reason": "PERCENT_OUT_OF_RANGE",
                    "value": str(raw_value),
                })
                continue
            formatted = _format_value(value, integer=bool(spec.get("integer")))
            key = (team_id, canonical)
            previous = seen.get(key)
            if previous is not None and previous != formatted:
                quarantined.append({
                    "source_event_id": event_id,
                    "team_id": team_id,
                    "statistic": canonical,
                    "reason": "CONFLICTING_METRIC",
                    "value": formatted,
                })
                continue
            if previous is not None:
                continue
            seen[key] = formatted
            row = {
                "source_id": SOURCE_ID,
                "source_event_id": event_id,
                "competition_slug": competition_slug,
                "season_label": season_label,
                "kickoff_utc": _clean(observation.get("kickoff_utc")),
                "home_team_id": _clean(observation.get("home_team_id")),
                "away_team_id": _clean(observation.get("away_team_id")),
                "source_team_id": team_id,
                "home_away": side,
                "statistic": canonical,
                "value": formatted,
                "unit": spec["unit"],
                "native_name": native,
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at,
                "parser_version": PARSER_VERSION,
                "source_record_id": f"{event_id}:{side}:{canonical}",
                "period_scope": "FULL_MATCH",
                "full_match_confirmed": "true",
            }
            row["record_hash"] = _row_hash(row)
            rows.append(row)
    return rows, quarantined, sorted(set(unmapped))


def _observation_paths(archive_dir: Path, index: Mapping[str, Any]) -> list[tuple[Path, Mapping[str, Any]]]:
    paths: list[tuple[Path, Mapping[str, Any]]] = []
    for key, entry in sorted(index["observations"].items()):
        candidates = [entry.get("path")]
        candidates.extend(index.get("revisions", {}).get(key, []))
        if entry.get("latest_revision_path"):
            candidates.append(entry["latest_revision_path"])
        unique: list[str] = []
        for relative in candidates:
            text = _clean(relative)
            if text and text not in unique:
                unique.append(text)
        if not unique:
            raise EspnStatisticsError(f"archive entry {key} has no observation path")
        for relative in unique:
            path = archive_dir / relative
            if not path.is_file():
                raise EspnStatisticsError(f"archive observation is missing: {relative}")
            paths.append((path, entry))
    return paths


def _latest_by_event(archive_dir: Path, index: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for path, entry in _observation_paths(archive_dir, index):
        observation = json.loads(path.read_text(encoding="utf-8"))
        event_id = _clean(observation.get("source_event_id"))
        if event_id != _clean(entry.get("source_event_id")):
            raise EspnStatisticsError(f"observation {path} does not match its index entry")
        retrieved = _clean(observation.get("source_retrieved_at_utc"))
        if not retrieved:
            raise EspnStatisticsError(f"observation {path} has no retrieval time")
        previous = latest.get(event_id)
        if previous is None:
            latest[event_id] = {**observation, "_archive_path": str(path)}
            continue
        previous_retrieved = _clean(previous.get("source_retrieved_at_utc"))
        if retrieved > previous_retrieved:
            latest[event_id] = {**observation, "_archive_path": str(path)}
        elif retrieved == previous_retrieved and observation.get("record_sha256") != previous.get("record_sha256"):
            raise EspnStatisticsError(
                f"conflicting observations share retrieval time for event {event_id}"
            )
    return latest


def _build_report(
    *,
    observations: Mapping[str, Mapping[str, Any]],
    rows: list[dict[str, str]],
    quarantined: list[dict[str, str]],
    errors: list[str],
    unmapped: set[str],
    by_competition: dict[str, dict[str, Any]],
    with_statistics: int,
    registry_source: str,
) -> dict[str, Any]:
    if not observations:
        status = "NO_CANDIDATES"
    elif not rows and not errors:
        status = "NO_STATISTICS"
    elif errors or quarantined:
        status = "PARTIAL"
    else:
        status = "OBSERVED"
    report = {
        "schema_version": 1,
        "report_type": "espn_match_statistics_normalisation",
        "source_id": SOURCE_ID,
        "parser_version": PARSER_VERSION,
        "status": status,
        "metric_registry": registry_source,
        "archive_observation_count": len(observations),
        "observations_with_statistics": with_statistics,
        "row_count": len(rows),
        "quarantined_count": len(quarantined),
        "error_count": len(errors),
        "unmapped_metrics": sorted(unmapped),
        "by_competition": {
            key: {**value, "metrics": dict(sorted(value["metrics"].items()))}
            for key, value in sorted(by_competition.items())
        },
        "rows": rows,
        "quarantined": quarantined,
        "errors": errors,
    }
    report["content_sha256"] = canonical_sha256({
        "status": report["status"],
        "row_count": report["row_count"],
        "quarantined": quarantined,
        "rows": rows,
    })
    return report


def normalise_archive(
    archive_dir: str | Path,
    *,
    metric_registry_path: str | Path = METRIC_REGISTRY_PATH,
) -> dict[str, Any]:
    root = Path(archive_dir)
    registry = load_metric_registry(metric_registry_path)
    index = load_archive_index(root)
    observations = _latest_by_event(root, index)
    rows: list[dict[str, str]] = []
    quarantined: list[dict[str, str]] = []
    errors: list[str] = []
    unmapped: set[str] = set()
    by_competition: dict[str, dict[str, Any]] = {}
    with_statistics = 0
    for event_id, observation in sorted(observations.items()):
        try:
            event_rows, event_quarantine, event_unmapped = normalise_observation(
                observation, registry
            )
        except (EspnStatisticsError, ValueError) as exc:
            errors.append(f"event {event_id}: {type(exc).__name__}: {exc}")
            quarantined.append({
                "source_event_id": event_id,
                "reason": "HASH_OR_SCHEMA_INVALID",
                "detail": str(exc),
            })
            continue
        if event_rows:
            with_statistics += 1
        rows.extend(event_rows)
        quarantined.extend(event_quarantine)
        unmapped.update(event_unmapped)
        bucket = by_competition.setdefault(
            _clean(observation.get("competition_slug")) or "unknown",
            {"observations": 0, "observations_with_statistics": 0, "rows": 0, "metrics": {}},
        )
        bucket["observations"] += 1
        bucket["observations_with_statistics"] += 1 if event_rows else 0
        bucket["rows"] += len(event_rows)
        for row in event_rows:
            bucket["metrics"][row["statistic"]] = bucket["metrics"].get(row["statistic"], 0) + 1
    return _build_report(
        observations=observations,
        rows=rows,
        quarantined=quarantined,
        errors=errors,
        unmapped=unmapped,
        by_competition=by_competition,
        with_statistics=with_statistics,
        registry_source=registry["source"],
    )


def normalise_export(
    export: Mapping[str, Any],
    *,
    metric_registry_path: str | Path = METRIC_REGISTRY_PATH,
) -> dict[str, Any]:
    if export.get("source_id") != SOURCE_ID:
        raise EspnStatisticsError("export is not from the ESPN source")
    observations = export.get("observations")
    if not isinstance(observations, list):
        raise EspnStatisticsError("export has no observations list")
    registry = load_metric_registry(metric_registry_path)
    rows: list[dict[str, str]] = []
    quarantined: list[dict[str, str]] = []
    errors: list[str] = []
    unmapped: set[str] = set()
    by_competition: dict[str, dict[str, Any]] = {}
    with_statistics = 0
    for observation in observations:
        event_id = _clean(observation.get("source_event_id"))
        try:
            event_rows, event_quarantine, event_unmapped = normalise_observation(
                observation, registry
            )
        except (EspnStatisticsError, ValueError) as exc:
            errors.append(f"event {event_id}: {type(exc).__name__}: {exc}")
            quarantined.append({
                "source_event_id": event_id,
                "reason": "HASH_OR_SCHEMA_INVALID",
                "detail": str(exc),
            })
            continue
        if event_rows:
            with_statistics += 1
        rows.extend(event_rows)
        quarantined.extend(event_quarantine)
        unmapped.update(event_unmapped)
        bucket = by_competition.setdefault(
            _clean(observation.get("competition_slug")) or "unknown",
            {"observations": 0, "observations_with_statistics": 0, "rows": 0, "metrics": {}},
        )
        bucket["observations"] += 1
        bucket["observations_with_statistics"] += 1 if event_rows else 0
        bucket["rows"] += len(event_rows)
        for row in event_rows:
            bucket["metrics"][row["statistic"]] = bucket["metrics"].get(row["statistic"], 0) + 1
    observations_map = {
        _clean(item.get("source_event_id")): item for item in observations
    }
    return _build_report(
        observations=observations_map,
        rows=rows,
        quarantined=quarantined,
        errors=errors,
        unmapped=unmapped,
        by_competition=by_competition,
        with_statistics=with_statistics,
        registry_source=registry["source"],
    )
