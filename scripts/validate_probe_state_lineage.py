"""Validate sample-run lineage before reusing private match-detail probe state."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def validate_probe_state_lineage(
    probe_state: dict[str, Any],
    sample_manifest: dict[str, Any],
    target_manifest: dict[str, Any],
    *,
    expected_sample_run_id: str,
    sample_manifest_sha256: str,
    sample_summary: dict[str, Any],
    sample_summary_sha256: str,
) -> dict[str, Any]:
    """Bind probe state to the exact sample artifact and the target source frame."""
    if not isinstance(probe_state, dict) or not isinstance(sample_manifest, dict):
        raise ValueError("Probe state and sample manifest must be JSON objects")
    if not isinstance(target_manifest, dict):
        raise ValueError("Target manifest must be a JSON object")
    if not isinstance(sample_summary, dict):
        raise ValueError("Probe sample summary must be a JSON object")
    if probe_state.get("schema_version") != 1:
        raise ValueError("Unsupported probe-state schema version")
    if probe_state.get("source_id") != "sportsapipro":
        raise ValueError("Probe state source_id must be sportsapipro")
    if sample_manifest.get("source_id") != "sportsapipro":
        raise ValueError("Probe sample manifest source_id must be sportsapipro")
    if sample_summary.get("source_id") != "sportsapipro":
        raise ValueError("Probe sample summary source_id must be sportsapipro")
    if str(probe_state.get("sample_run_id", "")) != str(expected_sample_run_id):
        raise ValueError("Probe state sample_run_id does not match downloaded sample artifact run")

    sample_rows = sample_manifest.get("sample")
    if not isinstance(sample_rows, list) or not sample_rows:
        raise ValueError("Probe sample manifest must contain a non-empty sample list")
    if sample_summary.get("sample_event_count") != len(sample_rows):
        raise ValueError("Probe sample summary sample_event_count does not match manifest")
    if sample_summary.get("seed") != sample_manifest.get("seed"):
        raise ValueError("Probe sample summary seed does not match manifest")

    frame_sha256 = str(sample_manifest.get("frame_sha256", ""))
    summary_frame_sha256 = str(sample_summary.get("frame_sha256", ""))
    if not frame_sha256 or summary_frame_sha256 != frame_sha256:
        raise ValueError("Probe sample summary frame_sha256 does not match manifest")

    # Older sample artifacts keep source_run_id in fixture_sample_summary.json,
    # not fixture_sample_manifest.json. Read it from the summary, while checking
    # for a conflict if a newer manifest also carries the field.
    source_run_id = str(sample_summary.get("source_run_id", ""))
    manifest_source_run_id = str(sample_manifest.get("source_run_id", ""))
    if not source_run_id:
        raise ValueError("Probe sample summary lacks source_run_id")
    if manifest_source_run_id and manifest_source_run_id != source_run_id:
        raise ValueError("Probe sample manifest source_run_id conflicts with summary")
    if source_run_id != str(target_manifest.get("source_run_id", "")):
        raise ValueError("Probe sample source_run_id does not match target manifest")
    if frame_sha256 != str(target_manifest.get("frame_sha256", "")):
        raise ValueError("Probe sample frame_sha256 does not match target manifest")
    if probe_state.get("source_run_id") not in (None, "", source_run_id):
        raise ValueError("Probe state source_run_id conflicts with downloaded sample artifact")
    if probe_state.get("frame_sha256") not in (None, "", frame_sha256):
        raise ValueError("Probe state frame_sha256 conflicts with downloaded sample artifact")

    enriched = dict(probe_state)
    enriched.update({
        "source_run_id": source_run_id,
        "frame_sha256": frame_sha256,
        "sample_manifest_sha256": sample_manifest_sha256,
        "sample_summary_sha256": sample_summary_sha256,
        "lineage_verified": True,
    })
    return enriched


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-state", type=Path, required=True)
    parser.add_argument("--sample-manifest", type=Path, required=True)
    parser.add_argument("--sample-summary", type=Path, required=True)
    parser.add_argument("--target-manifest", type=Path, required=True)
    parser.add_argument("--expected-sample-run-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    probe_bytes = args.probe_state.read_bytes()
    sample_bytes = args.sample_manifest.read_bytes()
    summary_bytes = args.sample_summary.read_bytes()
    probe_state = json.loads(probe_bytes)
    sample_manifest = json.loads(sample_bytes)
    sample_summary = json.loads(summary_bytes)
    target_manifest = json.loads(args.target_manifest.read_text(encoding="utf-8"))
    enriched = validate_probe_state_lineage(
        probe_state,
        sample_manifest,
        target_manifest,
        expected_sample_run_id=args.expected_sample_run_id,
        sample_manifest_sha256=hashlib.sha256(sample_bytes).hexdigest(),
        sample_summary=sample_summary,
        sample_summary_sha256=hashlib.sha256(summary_bytes).hexdigest(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(enriched, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "lineage_verified": True,
        "source_run_id": enriched["source_run_id"],
        "frame_sha256": enriched["frame_sha256"],
        "sample_run_id": enriched["sample_run_id"],
        "sample_manifest_sha256": enriched["sample_manifest_sha256"],
        "sample_summary_sha256": enriched["sample_summary_sha256"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
