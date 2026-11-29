from __future__ import annotations

import json

import jsonschema
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATALOGUE_PATH = ROOT / "data" / "source_discovery_catalogue.v1.json"
SCHEMA_PATH = ROOT / "schemas" / "source_discovery_catalogue.v1.schema.json"


def test_source_discovery_catalogue_has_unique_sources_and_required_metadata():
    catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(catalogue, schema)
    entries = catalogue["entries"]
    ids = [entry["source_id"] for entry in entries]
    assert len(entries) >= 50
    assert len(ids) == len(set(ids))
    assert catalogue["discovery_source"]["commit"] == "f292bebc567fc5c61842324da9ea0a2392399e31"
    assert "blanket permission" in catalogue["project_use_rule"].lower()
    assert "technical access controls" in catalogue["project_use_rule"].lower()
    assert schema["properties"]["entries"]["minItems"] >= 50
    for entry in entries:
        assert entry["url"].startswith(("https://", "http://"))
        assert entry["next_step"].strip()
        assert entry["source_declared_terms"] is not None
        assert entry["technical_constraints"] is not None
        assert entry["privacy_scope"] is not None
        assert entry["evidence_refs"]


def test_catalogue_keeps_tools_distinct_from_data_sources():
    catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    entries = {entry["source_id"]: entry for entry in catalogue["entries"]}
    for source_id in ("kloppy", "socceraction", "mplsoccer", "campos", "quickstatements", "soccernet-devkit"):
        assert entries[source_id]["data_source"] is False
    assert entries["statsbomb-open-data"]["data_source"] is True
    assert entries["club-elo"]["data_source"] is True


def test_sensitive_and_access_limited_sources_are_scoped_without_dropping_discovery():
    catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    entries = {entry["source_id"]: entry for entry in catalogue["entries"]}
    assert "soccermon" in entries
    assert any("wellness" in item.lower() for item in entries["soccermon"]["privacy_scope"])
    assert entries["pff-fc-2022-world-cup"]["access_status"] == "access_request_required"
    assert entries["soccernet"]["access_status"] == "public_labels_only_video_requires_nda"
    assert entries["rsssf"]["access_status"] == "browse_only"
