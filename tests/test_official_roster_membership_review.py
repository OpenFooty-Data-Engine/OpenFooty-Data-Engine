from __future__ import annotations

import json
from pathlib import Path

from openfooty.identity_registry import validate_identity_registry_snapshot
from openfooty.official_roster_membership_review import (
    review_official_competition_memberships,
)


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/identity/openfootball_seed_2026-11-29"
SNAPSHOT_PATH = DATA / "identity_registry.v1.snapshot.json"
CATALOG_PATH = ROOT / "data/identity/official_competition_source_catalog_2026-11-29.v1.json"
REPORT_PATH = DATA / "official_membership_decisions.v1.json"


def test_official_roster_membership_decisions_are_complete_and_reproducible():
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    committed_report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    updated, report = review_official_competition_memberships(
        snapshot,
        catalog,
        reviewed_at_utc=committed_report["generated_at_utc"],
        reviewer_id=committed_report["reviewer_id"],
        catalog_path=committed_report["official_catalog_path"],
        catalog_git_blob_sha1=committed_report["official_catalog_git_blob_sha1"],
        source_artifact_id=committed_report["source_artifact_id"],
        source_artifact_sha256=committed_report["source_artifact_sha256"],
    )

    assert updated == snapshot
    assert report == committed_report
    assert report["summary"] == {
        "membership_candidates": 156,
        "memberships_confirmed": 156,
        "exact_name_matches": 55,
        "explicit_variant_matches": 101,
        "unmatched": 0,
        "duplicate_official_targets": 0,
        "identity_decisions_made": 0,
        "source_links_approved": 0,
        "aliases_accepted": 0,
    }
    validation = validate_identity_registry_snapshot(snapshot)
    assert validation["valid"] is True
    assert validation["canonical_team_count"] == 156
    assert validation["source_link_count"] == 294
    assert validation["membership_count"] == 156
    assert validation["identity_event_count"] == 457
    assert all(row["membership_status"] == "confirmed" for row in snapshot["team_competition_memberships"])
    assert sum(row["identity_status"] == "evidence_reviewed" for row in snapshot["canonical_teams"]) == 138
    assert sum(row["identity_status"] == "source_seeded_unreviewed" for row in snapshot["canonical_teams"]) == 18
    assert sum(row["link_status"] == "approved" for row in snapshot["source_links"]) == 276
    assert sum(row["link_status"] == "candidate" for row in snapshot["source_links"]) == 18
    assert len(snapshot["alias_evidence"]) == 138
    assert all(row["decision_status"] == "accepted" for row in snapshot["alias_evidence"])


def test_membership_review_uses_only_exact_or_explicit_variant_matches():
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    assert {row["name_match_basis"] for row in report["decisions"]} == {
        "exact", "explicit_variant"
    }
    assert len({
        (row["competition_id"], row["official_team_name"])
        for row in report["decisions"]
    }) == 156
