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
    # Historical sample artifacts store source_run_id in the summary, not manifest.
    sample_manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "d4c4dc263e694bfea6598f36ff942188bad9ef1e1fcc85a5d3556cb675eb2fec",
        "seed": 20261120,
        "sample": [{"event_id": "fixture-1"}],
    }
    sample_summary = {
        "source_id": "sportsapipro",
        "source_run_id": "44799888244",
        "frame_sha256": sample_manifest["frame_sha256"],
        "seed": sample_manifest["seed"],
        "sample_event_count": len(sample_manifest["sample"]),
    }
    target_manifest = {
        "source_id": "sportsapipro",
        "source_run_id": "44799888244",
        "frame_sha256": sample_manifest["frame_sha256"],
        "seed": 20261121,
    }
    return probe, sample_manifest, sample_summary, target_manifest


def _validate(probe, sample, summary, target, expected_sample_run_id="44894720364"):
    return validate_probe_state_lineage(
        probe,
        sample,
        target,
        expected_sample_run_id=expected_sample_run_id,
        sample_manifest_sha256="b" * 64,
        sample_summary=summary,
        sample_summary_sha256="c" * 64,
    )


def test_probe_state_lineage_accepts_source_run_id_from_legacy_sample_summary():
    probe, sample, summary, target = _inputs()
    result = _validate(probe, sample, summary, target)
    assert result["lineage_verified"] is True
    assert result["source_run_id"] == "44799888244"
    assert result["frame_sha256"] == sample["frame_sha256"]
    assert result["sample_manifest_sha256"] == "b" * 64
    assert result["sample_summary_sha256"] == "c" * 64


def test_probe_state_lineage_rejects_wrong_sample_artifact_run():
    probe, sample, summary, target = _inputs()
    with pytest.raises(ValueError, match="sample_run_id does not match"):
        _validate(probe, sample, summary, target, expected_sample_run_id="999")


def test_probe_state_lineage_rejects_different_source_snapshot():
    probe, sample, summary, target = _inputs()
    target["source_run_id"] = "another-run"
    with pytest.raises(ValueError, match="source_run_id does not match"):
        _validate(probe, sample, summary, target)


def test_probe_state_lineage_rejects_different_frozen_frame():
    probe, sample, summary, target = _inputs()
    target["frame_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="frame_sha256 does not match"):
        _validate(probe, sample, summary, target)


def test_probe_state_lineage_rejects_summary_manifest_sample_count_mismatch():
    probe, sample, summary, target = _inputs()
    summary["sample_event_count"] = 2
    with pytest.raises(ValueError, match="sample_event_count does not match"):
        _validate(probe, sample, summary, target)


def test_probe_state_lineage_rejects_summary_manifest_seed_mismatch():
    probe, sample, summary, target = _inputs()
    summary["seed"] = 20261121
    with pytest.raises(ValueError, match="seed does not match"):
        _validate(probe, sample, summary, target)


def test_probe_state_lineage_rejects_conflicting_manifest_and_summary_source_run():
    probe, sample, summary, target = _inputs()
    sample["source_run_id"] = "wrong-run"
    with pytest.raises(ValueError, match="manifest source_run_id conflicts"):
        _validate(probe, sample, summary, target)


def test_layer9_audit_workflow_downloads_and_validates_probe_artifact_lineage():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github"
        / "workflows"
        / "replicated-layer9-event-context-audit.yml"
    ).read_text(encoding="utf-8")
    assert "probe_run_id:" in workflow
    assert "probe_sample_run_id:" in workflow
    assert "sportsapipro-match-detail-probe-${{ env.PROBE_RUN_ID }}" in workflow
    assert "sportsapipro-stratified-fixture-sample-${{ steps.resolve_probe_sample.outputs.sample_run_id }}" in workflow
    assert "scripts/validate_probe_state_lineage.py" in workflow
    assert "--sample-summary data/private-evidence/sportsapipro-probe-sample/fixture_sample_summary.json" in workflow
    assert "--probe-state \"$OUTPUT_DIR/probe_state_validated.json\"" in workflow
    assert "Validate probe-state source-run and frozen-frame lineage" in workflow
    assert "workflow_run:" in workflow
    assert '"SportsAPI Pro sampled match-detail qualification probe"' in workflow
    assert "github.event.workflow_run.id" in workflow
    assert "Resolve sample run ID from completed probe artifact" in workflow
    assert "steps.resolve_probe_sample.outputs.sample_run_id" in workflow
    assert "fixture_sample_summary.json" in workflow
    assert "Resolve audit source-run ID and deterministic seed" in workflow
