"""Configured target competition inventory and evidence-based observed coverage."""

from __future__ import annotations

import tomllib
from collections import Counter
from pathlib import Path
from typing import Any


def load_target_registry(path: str | Path | None = None) -> dict[str, Any]:
    """Load the canonical target list and reject ambiguous or undocumented entries."""
    registry_path = Path(path) if path else (
        Path(__file__).resolve().parents[2] / "config" / "target_competitions.toml"
    )
    with registry_path.open("rb") as handle:
        registry = tomllib.load(handle)

    target_count = registry.get("target_count")
    competitions = registry.get("competitions")
    if not isinstance(target_count, int) or target_count < 1:
        raise ValueError("Target registry must declare a positive target_count")
    if not isinstance(competitions, list) or len(competitions) != target_count:
        raise ValueError(
            f"Target registry declares {target_count} competitions but contains "
            f"{len(competitions) if isinstance(competitions, list) else 0}"
        )

    seen_ids: set[str] = set()
    seen_seasons: set[str] = set()
    seen_coverage_ids: dict[str, str] = {}
    required = (
        "competition_id", "name", "region", "season_id", "season_label",
        "source_assessment_status", "source_assessment", "evidence", "coverage_ids",
    )
    for entry in competitions:
        missing = [
            field for field in required
            if field != "coverage_ids" and not entry.get(field)
        ]
        if missing:
            raise ValueError(f"Target competition is missing required fields: {missing}")
        competition_id = entry["competition_id"]
        season_id = entry["season_id"]
        if competition_id in seen_ids:
            raise ValueError(f"Duplicate canonical competition_id: {competition_id}")
        if season_id in seen_seasons:
            raise ValueError(f"Duplicate canonical season_id: {season_id}")
        seen_ids.add(competition_id)
        seen_seasons.add(season_id)
        if not isinstance(entry["evidence"], list) or not entry["evidence"]:
            raise ValueError(f"Target {competition_id} has no source-assessment evidence")
        if not isinstance(entry["coverage_ids"], list):
            raise ValueError(f"Target {competition_id} coverage_ids must be a list")
        for coverage_id in entry["coverage_ids"]:
            owner = seen_coverage_ids.get(coverage_id)
            if owner:
                raise ValueError(
                    f"Observed coverage ID {coverage_id!r} maps to both {owner} "
                    f"and {competition_id}"
                )
            seen_coverage_ids[coverage_id] = competition_id

    return registry


def build_target_coverage_report(
    observed_report: dict[str, Any],
    *,
    registry_path: str | Path | None = None,
) -> dict[str, Any]:
    """Join configured targets to observed coverage by explicit IDs only.

    A configured source candidate never counts as observed data. No name/fuzzy
    matching is performed, and observation presence never implies verification.
    """
    registry = load_target_registry(registry_path)
    observed_matrix = observed_report.get("competition_dataset_matrix")
    if not isinstance(observed_matrix, list):
        raise ValueError("Observed coverage report has no competition_dataset_matrix")

    rows_by_id: dict[str, list[dict[str, Any]]] = {}
    for row in observed_matrix:
        competition_id = row.get("competition_id")
        if competition_id:
            rows_by_id.setdefault(str(competition_id), []).append(row)

    targets = []
    assessment_counts: Counter[str] = Counter()
    with_observations = 0
    with_verified_cells = 0
    total_observed_rows = 0
    for target in registry["competitions"]:
        observed = [
            row
            for coverage_id in target["coverage_ids"]
            for row in rows_by_id.get(coverage_id, [])
        ]
        observed_cells = [row for row in observed if int(row.get("total_rows") or 0) > 0]
        verified_cells = sum(row.get("status") == "VERIFIED" for row in observed_cells)
        held_cells = sum(row.get("status") == "HELD" for row in observed_cells)
        stale_cells = sum(row.get("status") == "STALE" for row in observed_cells)
        observed_rows = sum(int(row.get("total_rows") or 0) for row in observed_cells)
        if observed_cells:
            with_observations += 1
            total_observed_rows += observed_rows
        if verified_cells:
            with_verified_cells += 1

        if not observed_cells:
            observed_status = "NOT_OBSERVED"
        elif verified_cells == len(observed_cells):
            observed_status = "VERIFIED_CELLS_PRESENT"
        elif held_cells:
            observed_status = "HELD_OR_MIXED"
        elif stale_cells:
            observed_status = "STALE_OR_MIXED"
        else:
            observed_status = "OBSERVED_UNVERIFIED"

        assessment_status = target["source_assessment_status"]
        assessment_counts[assessment_status] += 1
        targets.append({
            "competition_id": target["competition_id"],
            "name": target["name"],
            "region": target["region"],
            "season_id": target["season_id"],
            "season_label": target["season_label"],
            "source_assessment_status": assessment_status,
            "source_assessment": target["source_assessment"],
            "evidence": target["evidence"],
            "observed_competition_ids": sorted({row["competition_id"] for row in observed}),
            "observed_dataset_cells": len(observed_cells),
            "observed_dataset_rows": observed_rows,
            "verified_dataset_cells": verified_cells,
            "held_dataset_cells": held_cells,
            "stale_dataset_cells": stale_cells,
            "observed_status": observed_status,
        })

    configured = len(targets)
    summary = {
        "target_season": registry["target_season"],
        "configured_competitions": configured,
        "documented_source_assessments": sum(
            bool(item["evidence"] and item["source_assessment"])
            for item in registry["competitions"]
        ),
        "competitions_with_observations": with_observations,
        "competitions_without_observations": configured - with_observations,
        "competitions_with_verified_cells": with_verified_cells,
        "configured_coverage_percent": round(100 * configured / configured, 1),
        "observed_coverage_percent": round(100 * with_observations / configured, 1),
        "total_observed_dataset_rows": total_observed_rows,
        "source_assessment_status_counts": dict(sorted(assessment_counts.items())),
        "important_limit": (
            "Configured targets and source assessments are not evidence of collected data. "
            "Observed coverage is joined only by explicit competition IDs. Row presence, "
            "source discovery, freshness, or an HTTP success never implies verification "
            "or prediction authorization."
        ),
    }
    return {
        "report_version": "1",
        "generated_at_utc": observed_report.get("generated_at_utc"),
        "current_season": observed_report.get("summary", {}).get("current_season"),
        "summary": summary,
        "competitions": targets,
    }
