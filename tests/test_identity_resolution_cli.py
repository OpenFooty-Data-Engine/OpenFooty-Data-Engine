from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_identity_resolution_queue.py"
SPEC = importlib.util.spec_from_file_location("build_identity_resolution_queue", SCRIPT)
assert SPEC and SPEC.loader
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


def test_cli_passes_optional_external_season_evidence_to_builder(tmp_path, monkeypatch):
    manifest = tmp_path / "manifest.json"
    records = tmp_path / "records.json"
    evidence = tmp_path / "external-season-evidence.json"
    output = tmp_path / "output"
    manifest.write_text("{}", encoding="utf-8")
    records.write_text("[]", encoding="utf-8")
    packet = {"schema_version": 1, "evidence": []}
    evidence.write_text(json.dumps(packet), encoding="utf-8")

    captured = {}

    def fake_builder(manifest_arg, records_arg, **kwargs):
        captured.update(kwargs)
        return {"entities": []}, {"items": []}, {"provider_requests_attempted": 0}

    monkeypatch.setattr(builder, "build_identity_resolution_outputs", fake_builder)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(SCRIPT),
            "--manifest", str(manifest),
            "--records", str(records),
            "--external-season-evidence", str(evidence),
            "--output-dir", str(output),
        ],
    )

    builder.main()

    assert captured["external_season_evidence"] == packet
    assert (output / "identity_resolution_register.json").exists()
    assert (output / "unresolved_identity_queue.json").exists()
    assert (output / "identity_resolution_summary.json").exists()


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_replicated_audit_consumes_external_season_evidence():
    workflow = (REPO_ROOT / ".github" / "workflows" / "replicated-layer9-event-context-audit.yml").read_text(encoding="utf-8")
    assert "external_competition_season_evidence.json" in workflow
    assert "--external-season-evidence" in workflow
    assert "probe_state_validated.json" in workflow


def test_single_stratum_audit_does_not_consume_replicated_sample_evidence():
    workflow = (REPO_ROOT / ".github" / "workflows" / "stratified-fixture-audit.yml").read_text(encoding="utf-8")
    assert "external_competition_season_evidence.json" not in workflow
    assert "--external-season-evidence" not in workflow


def test_replicated_evidence_changes_do_not_trigger_an_unprobed_push_audit():
    workflow = (REPO_ROOT / ".github" / "workflows" / "replicated-layer9-event-context-audit.yml").read_text(encoding="utf-8")
    push_section = workflow.split("  workflow_dispatch:", 1)[0]
    assert '.github/workflows/replicated-layer9-event-context-audit.yml' not in push_section
    assert "external_competition_season_evidence.json" not in push_section


def test_evidence_and_workflow_wiring_changes_do_not_launch_unprobed_push_audits():
    single = (REPO_ROOT / ".github" / "workflows" / "stratified-fixture-audit.yml").read_text(encoding="utf-8")
    single_push = single.split("  workflow_dispatch:", 1)[0]
    assert "external_competition_season_evidence.json" not in single_push
    assert ".github/workflows/stratified-fixture-audit.yml" not in single_push
    assert "tests/test_identity_resolution_cli.py" not in single_push
