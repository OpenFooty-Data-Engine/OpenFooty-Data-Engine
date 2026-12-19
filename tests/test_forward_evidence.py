from __future__ import annotations

import hashlib
import json

from openfooty.csv_store import CsvStore
from openfooty.forward_evidence import build_forward_evidence


def _prov(record_id: str) -> dict[str, str]:
    return {
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/football.json",
        "retrieved_at_utc": "2026-01-01T00:00:00Z",
        "parser_version": "2",
        "source_record_id": "",
        "record_hash": hashlib.sha256(record_id.encode("utf-8")).hexdigest(),
    }


def _write_data(root):
    store = CsvStore(root)
    store.write("teams", [
        {"team_id": "h", "name": "Home FC", "country": "England", **_prov("team-h")},
        {"team_id": "a", "name": "Away FC", "country": "England", **_prov("team-a")},
    ])
    store.write("fixtures", [{
        **_prov("fixture-1"),
        "fixture_id": "fixture-1",
        "competition_id": "test-league",
        "season_id": "test-league:2026-27",
        "home_team_id": "h",
        "away_team_id": "a",
        "kickoff_date": "2026-01-03",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "UTC",
        "status": "scheduled",
        "venue": "Stadium",
        "round": "1",
    }])
    store.write("results", [])
    store.write("seasons", [{
        "competition_id": "test-league",
        "season_id": "test-league:2026-27",
        "start_date": "2026-08-01",
        "end_date": "2027-05-31",
    }])


def _registry(tmp_path):
    path = tmp_path / "identity.json"
    path.write_text(json.dumps({
        "registry_version": "openfooty-team-identity-registry-v1",
        "generated_at_utc": "2026-01-01T00:00:00Z",
        "canonical_teams": [],
        "source_links": [],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }), encoding="utf-8")
    return path


def test_build_forward_evidence_creates_reviewed_fixture_and_schedule(tmp_path):
    data = tmp_path / "data"
    _write_data(data)
    summary = build_forward_evidence(
        data_dir=data,
        team_registry_path=_registry(tmp_path),
        history_staging_dir=None,
        now_utc="2026-01-01T08:00:00Z",
        output_dir=tmp_path / "out",
        competitions=["test-league"],
    )
    assert summary["status"] == "COMPLETE"
    assert summary["fixture_records"] == 1
    assert summary["schedule_records"] == 1
    assert summary["canonical_teams_created"] == 2

    identity = json.loads((tmp_path / "out" / "identity_registry.v1.snapshot.json").read_text())
    assert {team["identity_status"] for team in identity["canonical_teams"]} == {"evidence_reviewed"}
    assert all(link["link_status"] == "approved" for link in identity["source_links"])
    assert all(
        any(ref.startswith("owner-approval:") for ref in link["evidence_refs"])
        for link in identity["source_links"]
    )

    fixture_registry = json.loads(
        (tmp_path / "out" / "fixture_identity_registry.v1.snapshot.json").read_text()
    )
    assert fixture_registry["canonical_fixtures"][0]["identity_status"] == "evidence_reviewed"
    schedule = json.loads(
        (tmp_path / "out" / "schedule_evidence.v2.snapshot.json").read_text()
    )
    assert schedule["schedule_evidence"][0]["confirmation_status"] == "confirmed"


def test_forward_corpus_blocks_fixture_missing_from_valid_registry(tmp_path):
    from uuid import NAMESPACE_URL, uuid5

    from openfooty.forward_corpus import build_forward_corpus

    data = tmp_path / "data"
    _write_data(data)
    digest = "a" * 64
    team_a = str(uuid5(NAMESPACE_URL, "team-a"))
    team_b = str(uuid5(NAMESPACE_URL, "team-b"))
    fixture_registry = tmp_path / "fixtures.json"
    fixture_registry.write_text(json.dumps({
        "registry_version": "openfooty-fixture-identity-registry-v1",
        "generated_at_utc": "2026-01-01T00:00:00Z",
        "canonical_fixtures": [{
            "canonical_fixture_id": str(uuid5(NAMESPACE_URL, "other-fixture")),
            "source_id": "openfootball_football_json",
            "source_fixture_id": "other-fixture",
            "source_record_hash": digest,
            "competition_id": "test-league",
            "season_id": "test-league:2026-27",
            "home_canonical_team_id": team_a,
            "away_canonical_team_id": team_b,
            "identity_status": "evidence_reviewed",
            "evidence_refs": ["owner-approval:test"],
            "created_at_utc": "2026-01-01T00:00:00Z",
            "created_by": "owner",
            "reviewer_id": "owner",
            "reviewed_at_utc": "2026-01-01T00:00:00Z",
        }],
    }), encoding="utf-8")
    schedule = tmp_path / "schedule.json"
    schedule.write_text(json.dumps({
        "registry_version": "openfooty-fixture-schedule-evidence-v2",
        "generated_at_utc": "2026-01-01T00:00:00Z",
        "schedule_evidence": [{
            "source_id": "openfootball_football_json",
            "source_fixture_id": "other-fixture",
            "source_record_hash": digest,
            "competition_id": "test-league",
            "season_id": "test-league:2026-27",
            "lifecycle_status": "scheduled",
            "confirmation_status": "confirmed",
            "evidence_refs": ["owner-approval:test"],
            "source_publisher": "OpenFootball",
            "source_url": "https://example.test/football.json",
            "retrieved_at_utc": "2026-01-01T00:00:00Z",
            "payload_sha256": digest,
            "retained_artifact_ref": "fixtures.csv#other-fixture",
            "reviewer_id": "owner",
            "reviewed_at_utc": "2026-01-01T00:00:00Z",
            "kickoff_date": "2026-01-03",
            "kickoff_time_local": "15:00",
            "kickoff_timezone": "UTC",
            "kickoff_at_utc": None,
        }],
    }), encoding="utf-8")

    report = build_forward_corpus(
        data_dir=data,
        team_registry_path=tmp_path / "missing-team.json",
        fixture_registry_path=fixture_registry,
        schedule_evidence_path=schedule,
        now_utc="2026-01-01T08:00:00Z",
    )
    assert "FIXTURE_IDENTITY_UNRESOLVED" in report["records"][0]["block_reasons"]
    assert "SCHEDULE_UNCONFIRMED" in report["records"][0]["block_reasons"]
