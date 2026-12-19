from __future__ import annotations

from collections import Counter
from pathlib import Path

from openfooty.source_capability_reconciliation import reconcile_matrix


def matrix():
    return {
        "sources": [
            {
                "source_id": "espn",
                "control": {"status": "QUARANTINE_ONLY"},
                "implementation": {"canonical_ingestion": False},
            },
            {
                "source_id": "pitchapi",
                "control": {"status": "QUARANTINE_ONLY"},
                "implementation": {"canonical_ingestion": True},
            },
        ]
    }


def test_control_and_observed_rows_replace_stale_matrix_values(tmp_path):
    controls_path = tmp_path / "controls.json"
    controls_path.write_text("{}", encoding="utf-8")
    matrix_path = tmp_path / "matrix.json"
    matrix_path.write_text("{}", encoding="utf-8")
    result = reconcile_matrix(
        matrix(),
        controls={
            "espn": {"enabled": True, "status": "DOWNSTREAM_USE_APPROVED"},
            "pitchapi": {"enabled": True, "status": "DOWNSTREAM_USE_APPROVED"},
        },
        counts={"match_statistics": Counter({"espn": 10})},
        generated_at_utc="2026-12-19T00:00:00Z",
        baseline_commit="abc123",
        source_controls_path=controls_path,
        capability_matrix_path=matrix_path,
    )
    espn, pitchapi = result["sources"]
    assert espn["control"]["status"] == "DOWNSTREAM_USE_APPROVED"
    assert espn["implementation"]["canonical_ingestion"] is True
    assert espn["canonical_output"] == {
        "rows": {"match_statistics": 10},
        "total_rows": 10,
        "observed": True,
    }
    assert pitchapi["implementation"]["canonical_ingestion"] is False
    assert pitchapi["implementation"]["canonical_ingestion_evidence"] == "NO_CANONICAL_ROWS"
    assert result["reconciliation"]["approved_sources_without_canonical_rows"] == ["pitchapi"]


def test_reconciliation_does_not_mutate_input(tmp_path):
    original = matrix()
    controls_path = tmp_path / "controls.json"
    controls_path.write_text("{}", encoding="utf-8")
    matrix_path = tmp_path / "matrix.json"
    matrix_path.write_text("{}", encoding="utf-8")
    reconcile_matrix(
        original,
        controls={"espn": {"enabled": True, "status": "DOWNSTREAM_USE_APPROVED"}},
        counts={},
        generated_at_utc="2026-12-19T00:00:00Z",
        baseline_commit="abc123",
        source_controls_path=controls_path,
        capability_matrix_path=matrix_path,
    )
    assert original["sources"][0]["control"]["status"] == "QUARANTINE_ONLY"
    assert "canonical_output" not in original["sources"][0]
