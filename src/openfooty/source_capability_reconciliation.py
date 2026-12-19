"""Reconcile the capability matrix with source controls and canonical output."""
from __future__ import annotations

import copy
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

from .data_pipeline_consistency import (
    CANONICAL_SOURCE_ALIASES,
    REPORT_SOURCES,
    canonical_counts,
)

CONTROL_FIELDS = (
    "enabled",
    "status",
    "rights_status",
    "excluded_operations",
    "approved_use_scope",
    "model_readiness",
    "activity_permissions",
    "public_use_approvals",
    "owner_authorized_use",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _model_use(source_id: str, control: Mapping[str, Any], current: Mapping[str, Any]) -> dict[str, Any]:
    evidence = (control.get("source_register") or {}).get("public_access_evidence") or []
    publicly_accessible = any(isinstance(item, str) and item.strip() for item in evidence)
    owner_authorized = bool(control.get("owner_authorized_use"))
    excluded = set(control.get("excluded_operations") or [])
    if publicly_accessible:
        permitted = "PERMITTED_UNDER_PUBLIC_VISIBILITY_OWNER_RULE"
    elif owner_authorized:
        permitted = "PERMITTED_UNDER_OWNER_AUTHORIZED_USE_BUT_NOT_TECHNICALLY_READY"
    else:
        permitted = "NOT_ESTABLISHED_PUBLIC_ACCESS"
    result = dict(current)
    result["training"] = "NOT_READY_SCOPE_EXCLUDED" if "training" in excluded else permitted
    result["prediction"] = "NOT_READY_SCOPE_EXCLUDED" if "prediction" in excluded else permitted
    if "evaluation" in excluded:
        result["evaluation"] = "NOT_READY_SCOPE_EXCLUDED"
    elif source_id == "sportsapipro":
        result["evaluation"] = "QUARANTINE_ONLY"
    else:
        result["evaluation"] = permitted
    return result


def _rows_for(source_id: str, counts: Mapping[str, Counter[str]]) -> dict[str, int]:
    names = (source_id, *CANONICAL_SOURCE_ALIASES.get(source_id, ()))
    rows = {
        dataset: sum(counter.get(name, 0) for name in names)
        for dataset, counter in counts.items()
    }
    return {dataset: value for dataset, value in rows.items() if value}


def reconcile_matrix(
    matrix: Mapping[str, Any],
    *,
    controls: Mapping[str, Any],
    counts: Mapping[str, Counter[str]],
    generated_at_utc: str,
    baseline_commit: str,
    source_controls_path: Path,
    capability_matrix_path: Path,
) -> dict[str, Any]:
    """Return a new matrix; no input object is mutated."""
    result = copy.deepcopy(dict(matrix))
    sources = result.get("sources")
    if not isinstance(sources, list):
        raise ValueError("capability matrix has no sources list")

    approved_without_rows: list[str] = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        source_id = str(source.get("source_id") or "").strip()
        if not source_id:
            continue
        rows = _rows_for(source_id, counts)
        source["canonical_output"] = {
            "rows": rows,
            "total_rows": sum(rows.values()),
            "observed": bool(rows),
        }
        control = controls.get(source_id)
        if isinstance(control, dict):
            merged = dict(source.get("control") or {})
            for field in CONTROL_FIELDS:
                if field in control:
                    merged[field] = control[field]
            source["control"] = merged
            source["model_use"] = _model_use(
                source_id, control, source.get("model_use") or {}
            )
            if (
                source_id in REPORT_SOURCES
                and control.get("enabled")
                and control.get("status") == "DOWNSTREAM_USE_APPROVED"
                and not rows
            ):
                approved_without_rows.append(source_id)
        implementation = dict(source.get("implementation") or {})
        implementation["canonical_ingestion"] = bool(rows)
        implementation["canonical_ingestion_evidence"] = (
            "OBSERVED_CANONICAL_ROWS" if rows else "NO_CANONICAL_ROWS"
        )
        source["implementation"] = implementation

    dataset_totals = {
        dataset: sum(counter.values()) for dataset, counter in counts.items()
    }
    result["generated_at_utc"] = generated_at_utc
    result["baseline_commit"] = baseline_commit
    result["reconciliation"] = {
        "generated_at_utc": generated_at_utc,
        "source_controls_path": str(source_controls_path),
        "source_controls_sha256": _sha256(source_controls_path),
        "capability_matrix_path": str(capability_matrix_path),
        "capability_matrix_sha256_before": _sha256(capability_matrix_path),
        "rule": "Control status is copied from source controls. Canonical ingestion is observed from canonical rows, not inferred from an adapter or a prior matrix value.",
        "approved_sources_without_canonical_rows": sorted(approved_without_rows),
        "canonical_rows_by_dataset": dataset_totals,
    }
    return result


def write_matrix(matrix: Mapping[str, Any], path: Path) -> None:
    path.write_text(json.dumps(matrix, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def reconcile_files(
    *,
    source_controls_path: Path,
    capability_matrix_path: Path,
    data_dir: Path,
    generated_at_utc: str,
    baseline_commit: str,
) -> dict[str, Any]:
    controls = json.loads(source_controls_path.read_text(encoding="utf-8")).get("sources", {})
    matrix = json.loads(capability_matrix_path.read_text(encoding="utf-8"))
    counts = canonical_counts(data_dir)
    return reconcile_matrix(
        matrix,
        controls=controls,
        counts=counts,
        generated_at_utc=generated_at_utc,
        baseline_commit=baseline_commit,
        source_controls_path=source_controls_path,
        capability_matrix_path=capability_matrix_path,
    )
