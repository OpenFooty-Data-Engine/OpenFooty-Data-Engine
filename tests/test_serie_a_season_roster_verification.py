from __future__ import annotations

import json
from pathlib import Path

from openfooty.identity_registry import validate_identity_registry_snapshot
from openfooty.serie_a_season_roster_verification import (
    add_serie_a_season_roster_evidence,
)


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/identity/openfootball_seed_2026-11-29"
SNAPSHOT_PATH = DATA / "identity_registry.v1.snapshot.json"
MEMBERSHIP_REPORT_PATH = DATA / "official_membership_decisions.v1.json"
CATALOG_PATH = ROOT / "data/identity/official_competition_source_catalog_2026-11-29.v1.json"
REPORT_PATH = DATA / "serie_a_2026_27_roster_verification.v1.json"


def test_serie_a_2026_27_official_schedule_supplement_is_reproducible():
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    membership_report = json.loads(MEMBERSHIP_REPORT_PATH.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    committed_report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    updated, report = add_serie_a_season_roster_evidence(
        snapshot,
        membership_report,
        catalog,
        reviewed_at_utc=committed_report["generated_at_utc"],
        reviewer_id=committed_report["reviewer_id"],
        catalog_git_blob_sha1=committed_report["official_catalog_git_blob_sha1"],
    )
    assert updated == snapshot
    assert report == committed_report
    assert report["summary"]["official_catalog_team_count"] == 20
    assert report["summary"]["unique_matchday_teams"] == 20
    assert report["summary"]["matched_catalog_teams"] == 20
    assert report["summary"]["unmatched_catalog_teams"] == 0
    assert report["summary"]["unmatched_matchday_teams"] == 0
    assert report["summary"]["membership_status_changes"] == 0
    assert len(report["fixtures"]) == 10
    assert len(report["decisions"]) == 20
    assert validate_identity_registry_snapshot(snapshot)["valid"] is True
    assert all(row["membership_status"] == "confirmed" for row in snapshot["team_competition_memberships"] if row["competition_id"] == "it-serie-a")
    assert sum(row["identity_status"] == "evidence_reviewed" for row in snapshot["canonical_teams"]) == 106
    serie_a_openfootball = [
        row for row in snapshot["source_links"]
        if row["source_id"] == "openfootball_football_json"
        and row["source_competition_id"] == "it-serie-a"
    ]
    assert len(serie_a_openfootball) == 20
    assert sum(row["link_status"] == "approved" for row in serie_a_openfootball) == 20
    assert sum(row["link_status"] == "candidate" for row in serie_a_openfootball) == 0


def test_serie_a_schedule_team_set_exactly_matches_official_catalog():
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    assert set(report["observed_teams"]) == set(catalog["competitions"]["it-serie-a"]["team_names"])
