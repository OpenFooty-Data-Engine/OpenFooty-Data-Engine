import json

import pytest

from openfooty.completion_prediction import build_prediction_completion_queue_from_store
from openfooty.csv_store import CsvStore
from openfooty.identity_overlay import (
    APPROVED,
    CONFLICT,
    DISPUTED,
    UNREVIEWED,
    IdentityOverlayError,
    build_identity_overlay,
    load_identity_overlay,
)


def _snapshot():
    return {
        "registry_version": "identity-registry-v1",
        "generated_at_utc": "2026-12-01T00:00:00Z",
        "canonical_teams": [
            {"canonical_team_id": "uuid-a", "canonical_name": "A", "identity_status": "evidence_reviewed"},
            {"canonical_team_id": "uuid-b", "canonical_name": "B", "identity_status": "source_seeded_unreviewed"},
            {"canonical_team_id": "uuid-c", "canonical_name": "C", "identity_status": "disputed"},
            {"canonical_team_id": "uuid-d", "canonical_name": "D", "identity_status": "evidence_reviewed"},
        ],
        "source_links": [
            {"source_team_id": "openfootball:team:a", "canonical_team_id": "uuid-a", "link_status": "approved"},
            {"source_team_id": "openfootball:team:b", "canonical_team_id": "uuid-b", "link_status": "approved"},
            {"source_team_id": "openfootball:team:c", "canonical_team_id": "uuid-c", "link_status": "approved"},
            {"source_team_id": "openfootball:team:d", "canonical_team_id": "uuid-d", "link_status": "candidate"},
            {"source_team_id": "openfootball:team:e", "canonical_team_id": "uuid-a", "link_status": "approved"},
            {"source_team_id": "openfootball:team:e", "canonical_team_id": "uuid-b", "link_status": "approved"},
        ],
    }


def test_projects_only_approved_links_with_registry_status():
    overlay = build_identity_overlay(_snapshot())
    assert overlay["team_resolution"] == {
        "openfootball:team:a": APPROVED,
        "openfootball:team:b": UNREVIEWED,
        "openfootball:team:c": DISPUTED,
        "openfootball:team:e": CONFLICT,
    }
    assert overlay["canonical_team_id_by_source_team_id"] == {
        "openfootball:team:a": "uuid-a",
        "openfootball:team:b": "uuid-b",
        "openfootball:team:c": "uuid-c",
    }
    assert overlay["summary"] == {
        "source_links_projected": 4,
        "approved": 1,
        "unreviewed": 1,
        "disputed": 1,
        "retired": 0,
        "conflict": 1,
    }


def test_approved_link_to_unknown_team_fails_closed():
    snapshot = _snapshot()
    snapshot["source_links"].append({
        "source_team_id": "openfootball:team:x",
        "canonical_team_id": "uuid-missing",
        "link_status": "approved",
    })
    with pytest.raises(IdentityOverlayError, match="unknown canonical team"):
        build_identity_overlay(snapshot)


def test_loads_snapshot_and_unblocks_only_reviewed_teams(tmp_path):
    path = tmp_path / "identity_registry.v1.snapshot.json"
    path.write_text(json.dumps(_snapshot()), encoding="utf-8")
    overlay = load_identity_overlay(path)
    assert overlay["summary"]["approved"] == 1

    store = CsvStore(tmp_path / "data")
    store.write("teams", [
        {"team_id": "openfootball:team:a", "name": "A", "country": "England", "competition_id": "eng-pl"},
        {"team_id": "openfootball:team:b", "name": "B", "country": "England", "competition_id": "eng-pl"},
    ])
    queue = build_prediction_completion_queue_from_store(
        store,
        generated_at_utc="2026-12-01T00:00:00Z",
        identity_registry_path=path,
    )
    by_team = {}
    for item in queue["items"]:
        by_team.setdefault(item["entity_key"], set()).add(item["dependency_status"])
    assert by_team["openfootball:team:a"] == {"READY"}
    assert by_team["openfootball:team:b"] == {"BLOCKED_BY_DEPENDENCY"}
    assert queue["identity_overlay"]["summary"]["approved"] == 1


def test_committed_registry_projects_without_conflicts():
    from pathlib import Path

    path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "identity"
        / "openfootball_seed_2026-11-29"
        / "identity_registry.v1.snapshot.json"
    )
    overlay = load_identity_overlay(path)
    summary = overlay["summary"]
    assert summary["conflict"] == 0
    assert summary["approved"] > 0
    assert summary["source_links_projected"] == sum(
        summary[key]
        for key in ("approved", "unreviewed", "disputed", "retired", "conflict")
    )
