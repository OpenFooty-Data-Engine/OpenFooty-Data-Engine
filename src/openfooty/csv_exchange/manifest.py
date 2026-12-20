"""Batch manifest, README and submission-manifest builders."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .template_factory import TEMPLATE_COLUMNS

CONTRACT = "openfooty-ande-batch"
CONTRACT_VERSION = "1.0.0"

FORBIDDEN_COLUMNS = (
    "source_url",
    "quoted_evidence",
    "validator_outcome",
    "evidence_verification",
    "confidence",
    "candidate_id",
    "model_id",
    "prompt_sha256",
    "response_sha256",
    "submission_source",
)

SUBMISSION_MANIFEST_COLUMNS = (
    "batch_id",
    "file_name",
    "rows_completed",
    "rows_partial",
    "rows_failed",
    "rows_unresolved",
    "content_sha256",
)


def build_manifest(
    *,
    batch_id: str,
    competition_id: str,
    season_id: str,
    perimeters: Iterable[str],
    files: Iterable[Mapping[str, Any]],
    evidence_bundle_sha256: str,
    requested: Iterable[Mapping[str, Any]],
    created_at_utc: str,
) -> dict[str, Any]:
    return {
        "contract": CONTRACT,
        "contract_version": CONTRACT_VERSION,
        "batch_id": batch_id,
        "created_at_utc": created_at_utc,
        "competition_id": competition_id,
        "season_id": season_id,
        "perimeters": sorted(set(perimeters)),
        "schema_versions": {name: CONTRACT_VERSION for name in sorted(set(perimeters))},
        "evidence_bundle_sha256": evidence_bundle_sha256,
        "allow_new_records": False,
        "allow_updates": False,
        "files": list(files),
        "requested": list(requested),
        "submission": {
            "status": "GENERATED",
            "allowed_columns": list(TEMPLATE_COLUMNS),
            "forbidden_columns": list(FORBIDDEN_COLUMNS),
        },
    }


def readme_text(manifest: Mapping[str, Any]) -> str:
    return f"""ANDE AI PROVIDER — RESEARCH PROTOCOL

Batch: {manifest.get('batch_id')}
Competition: {manifest.get('competition_id')}
Season: {manifest.get('season_id')}
Contract: {manifest.get('contract')} {manifest.get('contract_version')}

Your assignment is to research and populate the supplied CSV templates.

Mandatory instructions:
- Research every assigned field.
- Prioritize official competition, club and governing-body information.
- Preserve entity_key and field_name exactly; never renumber or reorder rows.
- Fill proposed_value and choose one evidence_id from evidence_bundle.csv.
- Do not add source_url, quoted_evidence, confidence or validator columns.
- Never invent, infer or fabricate a factual value.
- Leave unsupported values blank. A blank cell means unknown, never zero.
- Record an abstain_reason when a field is inferable but not supported.
- For venue fields, classify HOME/AWAY/SECONDARY only from the venue's relationship
  to both teams' registered home grounds. Never assume a stadium from the home team.
  Neutral is independent: SECONDARY does not imply neutral.
- Venue rows carry home_team_id and away_team_id in manifest.json; use those
  canonical IDs for venue_owner_team_id.
- Flag contradictory evidence through abstain_reason rather than guessing.
- Return every original CSV, including files with no completed rows.
- Complete submission_manifest.csv with counts and content hashes.

Your objective is verified completeness, not maximum population.
"""


def submission_manifest_rows(manifest: Mapping[str, Any]) -> list[dict[str, str]]:
    return [
        {
            "batch_id": str(manifest.get("batch_id") or ""),
            "file_name": str(file.get("name") or ""),
            "rows_completed": "0",
            "rows_partial": "0",
            "rows_failed": "0",
            "rows_unresolved": str(file.get("rows") or 0),
            "content_sha256": "",
        }
        for file in manifest.get("files", [])
    ]


def write_json(path: str | Path, payload: Mapping[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return target
