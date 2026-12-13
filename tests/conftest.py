"""Shared test fixtures for isolated source-control scenarios."""
import json
from pathlib import Path

import pytest

import openfooty.source_control as source_control


@pytest.fixture
def openligadb_collection_enabled(tmp_path, monkeypatch):
    """Enable only the temporary test config for fake-fetch adapter tests.

    Production source_controls.json remains OFF, so no real OpenLigaDB
    collection is enabled by this fixture.
    """
    project_root = Path(__file__).resolve().parents[1]
    controls = json.loads(
        (project_root / "config" / "source_controls.json").read_text(
            encoding="utf-8"
        )
    )
    controls["sources"]["openligadb"]["enabled"] = True
    test_config = tmp_path / "source_controls.json"
    test_config.write_text(
        json.dumps(controls, indent=2) + chr(10),
        encoding="utf-8",
    )
    monkeypatch.setattr(source_control, "CONFIG_PATH", test_config)
    return test_config
