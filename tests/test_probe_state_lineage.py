from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_probe_state_lineage.py"
SCRIPT_SPEC = importlib.util.spec_from_file_location("validate_probe_state_lineage", SCRIPT_PATH)
assert SCRIPT_SPEC is not None and SCRIPT_SPEC.loader is not None
lineage_module = importlib.util.module_from_spec(SCRIPT_SPEC)
SCRIPT_SPEC.loader.exec_module(lineage_module)
validate_probe_state_lineage = lineage_module.validate_probe_state_lineage


def _inputs():
    probe = {
        "schema_version": 1,
        "source_id": "sportsapipro",
        "sample_run_id": "44894720364",
        "resolved_season_tournament_ids": ["12006"],
        "season_metadata_by_tournament_id": {
            "12006": {
                "tournament_id": 12006,
                "season_id": 102221,
                "event_id": "17534056",
                "retrieved_at_utc": "2026-11-21T12:16:13Z",
            }
        },
    }
    sample_manifest = {
        "source_id": "sportsapipro",
        "source_run_id": "44799888244",
        "frame_sha256": "d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec",
    }
    target_manifest = dict(sample_manifest)
    return probe, sample_manifest, target_manifest


def test_probe_state_lineage_is_enriched_after_exact_source_frame_match():
    probe, sample, target = _inputs()
    result = validate_probe_state_lineage(
        probe,
        sample,
        target,
        expected_sample_run_id="44894720364",
        sample_manifest_sha256="b" * 64,
    )
    assert result["lineage_verified"] is True
    assert result["source_run_id"] == "44799888244"
    assert result["frame_sha256"] == sample["frame_sha256"]
    assert result["sample_manifest_sha256"] == "b" * 64


def test_probe_state_lineage_rejects_wrong_sample_artifact_run():
    probe, sample, target = _inputs()
    with pytest.raises(ValueError, match="sample_run_id does not match"):
        validate_probe_state_lineage(
            probe, sample, target,
            expected_sample_run_id="999",
            sample_manifest_sha256="b" * 64,
        )


def test_probe_state_lineage_rejects_different_source_snapshot():
    probe, sample, target = _inputs()
    target["source_run_id"] = "another-run"
    with pytest.raises(ValueError, match="source_run_id does not match"):
        validate_probe_state_lineage(
            probe, sample, target,
            expected_sample_run_id="44894720364",
            sample_manifest_sha256="b" * 64,
        )


def test_probe_state_lineage_rejects_different_frozen_frame():
    probe, sample, target = _inputs()
    target["frame_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="frame_sha256 does not match"):
        validate_probe_state_lineage(
            probe, sample, target,
            expected_sample_run_id="44894720364",
            sample_manifest_sha256="b" * 64,
        )


def test_layer9_audit_workflow_downloads_and_validates_probe_artifact_lineage():
    from pathlib import Path

    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "replicated-layer9-event-context-audit.yml"
    ).read_text(encoding="utf-8")
    assert "probe_run_id:" in workflow
    assert "probe_sample_run_id:" in workflow
    assert "sportsapipro-match-detail-probe-${{ env.PROBE_RUN_ID }}" in workflow
    assert "sportsapipro-stratified-fixture-sample-${{ env.PROBE_SAMPLE_RUN_ID }}" in workflow
    assert "scripts/validate_probe_state_lineage.py" in workflow
    assert "--probe-state \"$OUTPUT_DIR/probe_state_validated.json\"" in workflow
    assert "Validate probe-state source-run and frozen-frame lineage" in workflow
