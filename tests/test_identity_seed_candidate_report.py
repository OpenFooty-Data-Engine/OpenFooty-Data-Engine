from __future__ import annotations

import csv
import hashlib
import json

import pytest

from scripts.build_identity_seed_candidate_report import (
    SeedCandidateReportError,
    build_seed_candidate_report,
)


TEAM_FIELDS = [
    "team_id", "name", "country", "gender", "age_group", "source_id",
    "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    "record_hash",
]
FIXTURE_FIELDS = [
    "fixture_id", "competition_id", "season_id", "home_team_id", "away_team_id",
]
ARTIFACT_SHA = "a" * 64
NOW = "2026-11-29T12:00:00Z"


def _write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _team(team_id, name):
    return {
        "team_id": f"openfootball:team:{team_id:020x}",
        "name": name,
        "country": "England",
        "gender": "",
        "age_group": "",
        "source_id": "openfootball_football_json",
        "source_url": "https://example.org/league.json",
        "retrieved_at_utc": NOW,
        "parser_version": "2",
        "source_record_id": "",
        "record_hash": hashlib.sha256(name.encode()).hexdigest(),
    }


def _fixture(fixture_id, home, away, competition="eng-pl", season="eng-pl:2026-27"):
    return {
        "fixture_id": fixture_id,
        "competition_id": competition,
        "season_id": season,
        "home_team_id": home,
        "away_team_id": away,
    }


def _snapshot(root, *, fixtures=None):
    teams = [_team(1, "North City FC"), _team(2, "South United FC")]
    fixtures = fixtures or [
        _fixture("fixture-1", teams[0]["team_id"], teams[1]["team_id"]),
    ]
    _write_csv(root / "teams.csv", TEAM_FIELDS, teams)
    _write_csv(root / "fixtures.csv", FIXTURE_FIELDS, fixtures)
    evidence = []
    for name in ("teams.csv", "fixtures.csv"):
        evidence.append({
            "available": True,
            "path": name,
            "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest(),
        })
    (root / "run_123.json").write_text(json.dumps({
        "schema_version": 2,
        "report_id": "123",
        "run": {
            "run_id": "123",
            "commit_sha": "b" * 40,
            "workflow": "Collect Football Data",
            "event": "schedule",
            "job_status": "SUCCESS",
            "finished_at_utc": NOW,
        },
        "evidence": evidence,
    }), encoding="utf-8")
    (root / "openfootball_promotion_report.json").write_text(json.dumps({
        "validated": True,
        "promotion_authorized": True,
        "write_performed": True,
        "record_count": 3,
        "source_ids": ["openfootball"],
    }), encoding="utf-8")
    (root / "openfootball_collection_progress.json").write_text(json.dumps({
        "team_records_observed": 2,
        "fixture_records_observed": 1,
        "source_files_succeeded": 1,
        "source_files_failed": 0,
    }), encoding="utf-8")
    return teams, fixtures


def _build(root):
    return build_seed_candidate_report(
        root,
        artifact_id=123,
        artifact_sha256=ARTIFACT_SHA,
        generated_at_utc=NOW,
    )


def test_report_preserves_legacy_ids_and_never_mints_or_writes(tmp_path):
    teams, _ = _snapshot(tmp_path)
    report = _build(tmp_path)
    assert report["summary"]["seed_candidate_rows"] == 2
    assert report["summary"]["canonical_uuids_minted"] == 0
    assert report["summary"]["source_links_created"] == 0
    assert report["summary"]["registry_writes_performed"] == 0
    assert report["seed_candidates"][0]["canonical_team_id"] is None
    assert report["seed_candidates"][0]["legacy_team_id"] in {
        row["team_id"] for row in teams
    }
    assert report["seed_candidates"][0]["seed_status"] == "source_seeded_unreviewed_candidate"


def test_fixture_participation_is_only_candidate_membership(tmp_path):
    _snapshot(tmp_path)
    report = _build(tmp_path)
    assert all(
        row["membership_status"] == "candidate_fixture_participation_only"
        for row in report["seed_candidates"]
    )
    assert report["summary"]["memberships_confirmed"] == 0


def test_existing_natural_collection_promotion_is_reported_not_repeated(tmp_path):
    _snapshot(tmp_path)
    report = _build(tmp_path)
    promotion = report["existing_openfootball_promotion"]
    assert promotion["write_performed"] is True
    assert promotion["record_count"] == 3
    assert "this report did not perform that write" in promotion["interpretation"]


def test_orphan_fixture_team_reference_fails_closed(tmp_path):
    _snapshot(tmp_path, fixtures=[
        _fixture("fixture-1", "openfootball:team:00000000000000000001", "openfootball:team:ffffffffffffffffffff")
    ])
    with pytest.raises(SeedCandidateReportError, match="Fixture references are missing"):
        _build(tmp_path)


def test_multiple_competition_contexts_are_held_not_confirmed(tmp_path):
    teams, _ = _snapshot(tmp_path)
    fixtures = [
        _fixture("fixture-1", teams[0]["team_id"], teams[1]["team_id"]),
        _fixture(
            "fixture-2", teams[0]["team_id"], teams[1]["team_id"],
            competition="eng-championship", season="eng-championship:2026-27",
        ),
    ]
    _write_csv(tmp_path / "fixtures.csv", FIXTURE_FIELDS, fixtures)
    manifest = json.loads((tmp_path / "run_123.json").read_text(encoding="utf-8"))
    manifest["evidence"] = [
        {
            "available": True,
            "path": name,
            "sha256": hashlib.sha256((tmp_path / name).read_bytes()).hexdigest(),
        }
        for name in ("teams.csv", "fixtures.csv")
    ]
    (tmp_path / "run_123.json").write_text(json.dumps(manifest), encoding="utf-8")

    report = _build(tmp_path)
    assert report["summary"]["teams_with_multiple_competition_season_contexts"] == 2
    assert all(
        row["membership_status"] == "held_context_missing_or_ambiguous"
        for row in report["seed_candidates"]
    )


def test_manifest_hash_mismatch_is_rejected(tmp_path):
    _snapshot(tmp_path)
    manifest = json.loads((tmp_path / "run_123.json").read_text(encoding="utf-8"))
    manifest["evidence"][0]["sha256"] = "0" * 64
    (tmp_path / "run_123.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(SeedCandidateReportError, match="SHA-256 does not match"):
        _build(tmp_path)
