"""Prediction-critical completion queue with priority and dependency status.

The existing queue covers fixtures and results. This module adds the datasets
that V1/V2 predictions actually need, without inventing a value or investigating
a downstream field while its upstream identity is unresolved.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .identity_overlay import load_identity_overlay

PREDICTION_QUEUE_VERSION = "completion-prediction-queue-v1"
PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
DATASET_SPECS: dict[str, dict[str, Any]] = {
    "teams": {
        "fields": ("name", "country"),
        "priority": "P1",
        "depends_on": (),
    },
    "fixtures": {
        "fields": ("status", "kickoff_time_local", "kickoff_timezone"),
        "priority": "P0",
        "depends_on": ("teams",),
    },
    "team_aliases": {
        "fields": ("team_id", "source_team_id", "alias"),
        "priority": "P0",
        "depends_on": ("teams",),
    },
    "standings": {
        "fields": (
            "position", "points", "played", "goal_difference",
            "goals_for", "goals_against", "is_official",
        ),
        "priority": "P1",
        "depends_on": ("teams", "competitions", "seasons"),
    },
    "match_statistics": {
        "fields": ("shots", "shots_on_target", "possession", "passes", "pass_accuracy"),
        "priority": "P1",
        "depends_on": ("fixtures", "teams"),
    },
    "team_performance": {
        "fields": (
            "matches_played", "wins", "draws", "losses",
            "goals_for", "goals_against", "points",
        ),
        "priority": "P1",
        "depends_on": ("teams",),
    },
    "player_availability": {
        "fields": ("player_id", "team_id", "status", "importance", "observed_at_utc"),
        "priority": "P0",
        "depends_on": ("teams",),
    },
    "tactical_observations": {
        "fields": ("team_id", "formation", "pressing", "build_up", "observed_at_utc"),
        "priority": "P2",
        "depends_on": ("teams",),
    },
    "tactical_assessments": {
        "fields": ("team_id", "formula_version", "rules_version", "score", "as_of_utc"),
        "priority": "P2",
        "depends_on": ("teams", "tactical_observations"),
    },
}
UNVERIFIED_REASON = "PRESENT_WITHOUT_SOURCE_URL"
SUPPORT_DATASETS = ("competitions", "seasons", "fixtures")
# The canonical match_statistics table is long-format and is validated by
# completion_typed_evidence. The fixture/result completion worker cannot
# investigate individual metric columns, so it must not emit them.
QUEUE_EXCLUDED_DATASETS = frozenset({"match_statistics"})


class PredictionQueueError(ValueError):
    """The prediction queue input violates the contract."""


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _field_value(row: Mapping[str, Any], field_name: str) -> str:
    value = _clean(row.get(field_name))
    if field_name in {"status", "result_status"} and value.casefold() == "unknown":
        return ""
    return value


def _sha256(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _entity_key(dataset: str, row: Mapping[str, Any]) -> str:
    if dataset in SUPPORT_DATASETS:
        key = {"competitions": "competition_id", "seasons": "season_id", "fixtures": "fixture_id"}[dataset]
        return _clean(row.get(key))
    if dataset == "teams":
        return _clean(row.get("team_id"))
    if dataset == "team_aliases":
        return f"{_clean(row.get('team_id'))}:{_clean(row.get('source_team_id'))}".strip(":")
    if dataset == "standings":
        return ":".join(_clean(row.get(key)) for key in ("competition_id", "season_id", "team_id"))
    if dataset == "match_statistics":
        return _clean(row.get("fixture_id"))
    if dataset == "team_performance":
        return f"{_clean(row.get('team_id'))}:{_clean(row.get('season_id'))}".strip(":")
    if dataset == "player_availability":
        return f"{_clean(row.get('team_id'))}:{_clean(row.get('player_id'))}".strip(":")
    if dataset == "tactical_observations":
        return f"{_clean(row.get('team_id'))}:{_clean(row.get('observed_at_utc'))}".strip(":")
    if dataset == "tactical_assessments":
        return _clean(row.get("team_id"))
    return ""


def _identity_approved(status: object) -> bool:
    return _clean(status) in {"APPROVED", "evidence_reviewed"}


def _identity_state(
    dataset: str,
    row: Mapping[str, Any],
    *,
    dataset_ids: Mapping[str, set[str]],
    identity_resolution: Mapping[str, str],
) -> tuple[str, str]:
    if dataset == "teams":
        status = row.get("identity_status") or identity_resolution.get(_clean(row.get("team_id")))
        return ("READY", "") if _identity_approved(status) else ("BLOCKED_BY_DEPENDENCY", "TEAM_IDENTITY_NOT_APPROVED")
    if dataset == "fixtures":
        for side in ("home_team_id", "away_team_id"):
            team_id = _clean(row.get(side))
            if not team_id:
                return "BLOCKED_BY_DEPENDENCY", f"{side.upper()}_MISSING"
            status = identity_resolution.get(team_id) or row.get("identity_status")
            if not _identity_approved(status):
                return "BLOCKED_BY_DEPENDENCY", "TEAM_IDENTITY_NOT_APPROVED"
    if dataset in {"team_aliases", "standings", "match_statistics", "team_performance",
                   "player_availability", "tactical_observations", "tactical_assessments"}:
        team_id = _clean(row.get("team_id"))
        if not team_id:
            return "BLOCKED_BY_DEPENDENCY", "TEAM_ID_MISSING"
        status = identity_resolution.get(team_id) or row.get("identity_status")
        if not _identity_approved(status):
            return "BLOCKED_BY_DEPENDENCY", "TEAM_IDENTITY_NOT_APPROVED"
    for dependency in DATASET_SPECS[dataset]["depends_on"]:
        if dependency not in dataset_ids or not dataset_ids[dependency]:
            return "BLOCKED_BY_DEPENDENCY", f"UPSTREAM_{dependency.upper()}_MISSING"
    return "READY", ""


def build_prediction_completion_queue(
    datasets: Mapping[str, Iterable[Mapping[str, Any]]],
    *,
    generated_at_utc: str | None = None,
    identity_resolution: Mapping[str, str] | None = None,
    identity_overlay: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a deterministic queue for the prediction-critical datasets."""
    if not isinstance(datasets, Mapping):
        raise PredictionQueueError("datasets must be a mapping of dataset name to rows")
    unknown = sorted(set(datasets) - set(DATASET_SPECS) - set(SUPPORT_DATASETS))
    if unknown:
        raise PredictionQueueError("unsupported prediction datasets: " + ", ".join(unknown))
    rows_by_dataset = {
        name: [dict(row) for row in rows if isinstance(row, Mapping)]
        for name, rows in datasets.items()
    }
    dataset_ids = {
        name: {
            _entity_key(name, row)
            for row in rows
            if _entity_key(name, row)
        }
        for name, rows in rows_by_dataset.items()
    }
    resolution = {
        _clean(row.get("team_id")): _clean(row.get("identity_status"))
        for row in rows_by_dataset.get("teams", [])
        if _clean(row.get("team_id")) and _clean(row.get("identity_status"))
    }
    resolution.update({str(key): str(value) for key, value in (identity_resolution or {}).items()})
    generated = (generated_at_utc or datetime.now(timezone.utc).isoformat()).replace("+00:00", "Z")
    generated_date = generated[:10]
    items: list[dict[str, Any]] = []
    for dataset, spec in DATASET_SPECS.items():
        if dataset in QUEUE_EXCLUDED_DATASETS:
            continue
        for row in rows_by_dataset.get(dataset, []):
            entity_key = _entity_key(dataset, row)
            if not entity_key:
                continue
            if dataset == "fixtures":
                kickoff_date = _clean(row.get("kickoff_date"))[:10]
                if kickoff_date and kickoff_date < generated_date:
                    continue
            dependency_status, dependency_reason = _identity_state(
                dataset, row, dataset_ids=dataset_ids, identity_resolution=resolution
            )
            for field_name in spec["fields"]:
                value = _field_value(row, field_name)
                if value and _clean(row.get("source_url")):
                    continue
                state = "UNVERIFIED" if value else "MISSING"
                items.append({
                    "dataset": dataset,
                    "entity_key": entity_key,
                    "field_name": field_name,
                    "state": state,
                    "current_value": value,
                    "priority": spec["priority"],
                    "depends_on": list(spec["depends_on"]),
                    "dependency_status": dependency_status,
                    "dependency_reason": dependency_reason,
                    "investigable": dependency_status == "READY",
                    "abstain_reason": UNVERIFIED_REASON if state == "UNVERIFIED" else "",
                    "competition_id": _clean(row.get("competition_id")),
                    "season_id": _clean(row.get("season_id")),
                })
    items.sort(key=lambda item: (
        PRIORITY_ORDER.get(item["priority"], 99),
        item["dataset"],
        item["entity_key"],
        item["field_name"],
    ))
    queue_body = {
        "queue_version": PREDICTION_QUEUE_VERSION,
        "generated_at_utc": generated,
        "items": items,
    }
    if identity_overlay is not None:
        queue_body["identity_overlay"] = dict(identity_overlay)
    return {
        **queue_body,
        "summary": {
            "total_items": len(items),
            "investigable_items": sum(1 for item in items if item["investigable"]),
            "blocked_items": sum(1 for item in items if not item["investigable"]),
            "by_priority": dict(sorted(Counter(item["priority"] for item in items).items())),
            "by_dataset": dict(sorted(Counter(item["dataset"] for item in items).items())),
            "by_state": dict(sorted(Counter(item["state"] for item in items).items())),
            "by_dependency_status": dict(sorted(Counter(item["dependency_status"] for item in items).items())),
        },
        "queue_sha256": _sha256(queue_body),
    }


def write_prediction_completion_queue(queue: Mapping[str, Any], output_dir: str | Path) -> Path:
    digest = _clean(queue.get("queue_sha256"))
    if len(digest) != 64:
        raise PredictionQueueError("queue_sha256 is required")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_prediction_queue_{digest[:16]}.json"
    payload = json.dumps(dict(queue), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")).get("queue_sha256") != digest:
            raise FileExistsError(f"Refusing to overwrite a different prediction queue: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path


def build_prediction_completion_queue_from_store(
    store,
    *,
    generated_at_utc: str | None = None,
    identity_resolution: Mapping[str, str] | None = None,
    identity_registry_path: str | Path | None = None,
) -> dict[str, Any]:
    """Read every prediction-critical dataset that exists in a CsvStore.

    A missing dataset is omitted rather than invented. Its dependants are then
    reported as BLOCKED_BY_DEPENDENCY by the queue builder.
    """
    names = tuple(DATASET_SPECS) + SUPPORT_DATASETS
    datasets = {}
    for name in names:
        try:
            path = store.path_for(name)
        except ValueError:
            continue
        if path.exists():
            datasets[name] = store.read(name)
    overlay = (
        load_identity_overlay(identity_registry_path)
        if identity_registry_path is not None
        else None
    )
    resolution = dict(identity_resolution or {})
    if overlay is not None:
        resolution.update(overlay["team_resolution"])
    return build_prediction_completion_queue(
        datasets,
        generated_at_utc=generated_at_utc,
        identity_resolution=resolution,
        identity_overlay=overlay,
    )
