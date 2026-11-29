"""Attach the exact canonical collection snapshot identity to read-only responses."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

SELECTION_POLICY = (
    "latest_successful_main_collection_with_unexpired_expected_artifact_within_36h"
)
STATUSES = {"validated", "unavailable", "invalid"}


def build_source_snapshot(
    *,
    status: str,
    run_id: str | None = None,
    head_sha: str | None = None,
    created_at_utc: str | None = None,
    updated_at_utc: str | None = None,
    artifact_id: str | None = None,
    artifact_name: str | None = None,
    artifact_digest: str | None = None,
    age_hours: float | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    """Return a machine-readable pointer to the exact collection artifact used."""
    if status not in STATUSES:
        raise ValueError("snapshot status must be validated, unavailable or invalid")
    if age_hours is not None and age_hours < 0:
        raise ValueError("snapshot age_hours cannot be negative")
    if status == "validated" and reason is not None:
        raise ValueError("validated snapshot provenance cannot include a rejection reason")
    if status != "validated" and not reason:
        raise ValueError("unavailable or invalid snapshot provenance requires a reason")
    if status == "validated" and not all(
        (run_id, head_sha, created_at_utc, updated_at_utc, artifact_id, artifact_name)
    ):
        raise ValueError(
            "validated snapshot provenance requires run and artifact identity"
        )
    return {
        "status": status,
        "collection_workflow": "collect-football-data.yml",
        "collection_run_id": run_id,
        "collection_head_sha": head_sha,
        "collection_created_at_utc": created_at_utc,
        "collection_updated_at_utc": updated_at_utc,
        "artifact_id": artifact_id,
        "artifact_name": artifact_name,
        "artifact_digest": artifact_digest,
        "age_hours": age_hours,
        "selection_policy": SELECTION_POLICY,
        "reason": reason,
    }


def attach_source_snapshot(
    response: dict[str, Any], snapshot: dict[str, Any]
) -> dict[str, Any]:
    """Attach snapshot provenance without changing response status or football data."""
    if not isinstance(response, dict):
        raise ValueError("response must be a JSON object")
    diagnostics = response.get("diagnostics")
    if not isinstance(diagnostics, dict):
        raise ValueError("response diagnostics must be an object")
    response["diagnostics"]["source_snapshot"] = snapshot
    return response


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Attach selected canonical collection run and artifact provenance."
    )
    parser.add_argument("--response", required=True)
    args = parser.parse_args()
    path = Path(args.response)
    response = json.loads(path.read_text(encoding="utf-8"))
    raw_age = os.environ.get("SNAPSHOT_AGE_HOURS", "").strip()
    age_hours = float(raw_age) if raw_age else None
    snapshot = build_source_snapshot(
        status=os.environ.get("SNAPSHOT_STATUS", "unavailable").strip(),
        run_id=os.environ.get("SNAPSHOT_RUN_ID") or None,
        head_sha=os.environ.get("SNAPSHOT_HEAD_SHA") or None,
        created_at_utc=os.environ.get("SNAPSHOT_CREATED_AT") or None,
        updated_at_utc=os.environ.get("SNAPSHOT_UPDATED_AT") or None,
        artifact_id=os.environ.get("SNAPSHOT_ARTIFACT_ID") or None,
        artifact_name=os.environ.get("SNAPSHOT_ARTIFACT_NAME") or None,
        artifact_digest=os.environ.get("SNAPSHOT_ARTIFACT_DIGEST") or None,
        age_hours=age_hours,
        reason=os.environ.get("SNAPSHOT_REASON") or None,
    )
    attach_source_snapshot(response, snapshot)
    path.write_text(json.dumps(response, indent=2) + chr(10), encoding="utf-8")
    print(json.dumps(snapshot, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
