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
