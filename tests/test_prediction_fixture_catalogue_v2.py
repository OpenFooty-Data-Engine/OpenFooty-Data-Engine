from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from openfooty.canonical_fixture_identity import FIXTURE_IDENTITY_REGISTRY_VERSION
from openfooty.fixture_readiness_evidence import SCHEDULE_EVIDENCE_REGISTRY_VERSION
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION
from openfooty.prediction_fixture_catalogue_v2 import build_fixture_selection_catalogue_v2
from tests.test_prediction_fixture_catalogue import NOW, REQUEST, make_store

HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"
FIXTURE = "20000000-0000-4000-8000-000000000001"
SOURCE = "openfootball"


def team(team_id, name):
    return {
        "canonical_team_id": team_id, "canonical_name": name,
        "identity_status": "evidence_reviewed", "created_at_utc": "2026-11-28T10:00:00Z",
        "created_by": "test", "identity_evidence_refs": ["evidence:team"],
        "reviewed_at_utc": "2026-11-28T10:00:00Z", "reviewer_id": "reviewer",
        "country_alpha2": "GB", "association_scope": "England",
        "gender": "unknown", "age_group": "senior", "team_scope": "first_team",
        "canonical_club_id": None,
    }


def link(link_id, source_team_id, canonical_team_id):
    return {
        "link_id": link_id, "source_id": SOURCE,
        "source_team_id": source_team_id, "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27", "canonical_team_id": canonical_team_id,
        "observed_team_name": source_team_id, "link_status": "approved",
        "decision_basis": "reviewed exact source identity",
        "evidence_refs": ["evidence:link"], "created_at_utc": "2026-11-28T10:00:00Z",
        "created_by": "test", "reviewer_id": "reviewer", "decided_at_utc": "2026-11-28T10:00:00Z",
    }




def _source_record_payload(timezone_value="Europe/London"):
    """Mirror the provider-native CSV fields emitted by make_store for future-1."""
    return {
        "source_id": SOURCE,
        "source_url": "https://github.com/openfootball/football.json",
        "retrieved_at_utc": "2026-11-28T10:00:00Z",
        "parser_version": "openfootball-parser-v1",
        "source_record_id": "",
        "fixture_id": "future-1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "ars",
        "away_team_id": "che",
        "kickoff_date": "2026-12-01",
        "kickoff_time_local": "20:00",
        "kickoff_timezone": timezone_value,
        "status": "scheduled",
        "venue": "",
        "round": "15",
    }


def _compute_source_record_hash(payload):
    """Return the deterministic SHA-256 of the exact provider-native source row."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def registries(tmp_path, *, include_schedule=True, record_hash=None):
    team_path = tmp_path / "team-registry.json"
    fixture_path = tmp_path / "fixture-registry.json"
    schedule_path = tmp_path / "schedule-evidence.json"
    if record_hash is None:
        record_hash = _compute_source_record_hash(_source_record_payload())
    team_path.write_text(json.dumps({
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": "2026-11-28T10:00:00Z",
        "canonical_teams": [team(HOME, "Arsenal"), team(AWAY, "Chelsea")],
        "source_links": [
            link("30000000-0000-4000-8000-000000000001", "ars", HOME),
            link("30000000-0000-4000-8000-000000000002", "che", AWAY),
        ],
        "alias_evidence": [], "team_competition_memberships": [], "identity_events": [],
    }), encoding="utf-8")
    fixture_path.write_text(json.dumps({
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": "2026-11-28T10:00:00Z",
        "canonical_fixtures": [{
            "canonical_fixture_id": FIXTURE, "source_id": SOURCE,
            "source_fixture_id": "future-1", "source_record_hash": record_hash,
            "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
            "home_canonical_team_id": HOME, "away_canonical_team_id": AWAY,
            "identity_status": "evidence_reviewed", "evidence_refs": ["evidence:fixture"],
            "created_at_utc": "2026-11-28T10:00:00Z", "created_by": "test",
            "reviewer_id": "reviewer", "reviewed_at_utc": "2026-11-28T10:00:00Z",
        }],
    }), encoding="utf-8")
    if include_schedule:
        schedule_path.write_text(json.dumps({
            "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
            "generated_at_utc": "2026-11-28T10:00:00Z",
            "schedule_evidence": [{
                "source_id": SOURCE, "source_fixture_id": "future-1",
                "source_record_hash": record_hash, "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27", "lifecycle_status": "scheduled",
                "confirmation_status": "confirmed", "evidence_refs": ["official:fixture"],
                "source_publisher": "Competition organiser",
                "source_url": "https://official.example/fixture",
                "retrieved_at_utc": "2026-11-28T10:00:00Z",
                "payload_sha256": "b" * 64,
                "retained_artifact_ref": "artifact:official-schedule:5678",
                "kickoff_date": "2026-12-01", "kickoff_time_local": "20:00",
                "kickoff_timezone": "Europe/London", "kickoff_at_utc": None,
                "reviewer_id": "reviewer", "reviewed_at_utc": "2026-11-28T10:00:00Z",
            }],
        }), encoding="utf-8")
    return team_path, fixture_path, schedule_path


def build(tmp_path, *, include_registries=True, include_schedule=True, record_hash=None):
    make_store(tmp_path, timezone_value="Europe/London")
    source_hash = _compute_source_record_hash(_source_record_payload())
    fixtures_path = tmp_path / "fixtures.csv"
    with fixtures_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        if row["fixture_id"] == "future-1":
            row["record_hash"] = source_hash
    with fixtures_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    paths = registries(
        tmp_path, include_schedule=include_schedule, record_hash=record_hash,
    ) if include_registries else (
        tmp_path / "missing-team.json", tmp_path / "missing-fixture.json",
        tmp_path / "missing-schedule.json",
    )
    request = dict(REQUEST, search_term="Arsenal")
    return build_fixture_selection_catalogue_v2(
        request, data_dir=tmp_path, team_registry_path=paths[0],
        fixture_registry_path=paths[1], schedule_evidence_path=paths[2],
        freshness_limit_hours=24, now=NOW,
        snapshot_metadata={"status": "validated", "run_id": "1234", "artifact_id": "5678", "head_sha": "a" * 40},
    )




def test_default_source_record_hash_is_deterministic_sha256(tmp_path):
    _, fixture_path, _ = registries(tmp_path)
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    digest = payload["canonical_fixtures"][0]["source_record_hash"]
    assert digest == _compute_source_record_hash(_source_record_payload())
    assert len(digest) == 64
    assert all(character in "0123456789abcdef" for character in digest)


def test_reviewed_fixture_is_selection_ready_and_schema_valid(tmp_path):
    response = build(tmp_path)
    schema = json.loads((Path(__file__).parents[1] / "contracts" / "fixture-selection-catalogue.v2.schema.json").read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response)
    assert response["response_status"] == "CATALOGUE_AVAILABLE"
    assert response["diagnostics"]["selection_ready_count"] == 1
    row = response["fixtures"][0]
    assert row["canonical_identity"]["fixture_id"] == FIXTURE
    assert row["canonical_identity"]["home_team_id"] == HOME
    assert row["canonical_identity"]["away_team_id"] == AWAY
    assert row["selection_ready"] is True
    assert row["lifecycle"]["confirmation_status"] == "confirmed"
    assert row["kickoff"]["evidence_status"] == "exact"


def test_missing_identity_and_schedule_registries_keep_candidates_blocked(tmp_path):
    response = build(tmp_path, include_registries=False)
    assert response["response_status"] == "NO_SELECTION_READY_FIXTURES"
    assert response["diagnostics"]["selection_ready_count"] == 0
    assert response["fixtures"][0]["canonical_identity"]["fixture_id"] is None
    assert response["fixtures"][0]["selection_ready"] is False
    assert set(response["diagnostics"]["missing_evidence_registries"]) == {
        "team_identity_registry", "reviewed_fixture_identity_registry",
        "reviewed_schedule_evidence_registry",
    }


def test_source_scheduled_status_without_reviewed_schedule_is_not_ready(tmp_path):
    response = build(tmp_path, include_schedule=False)
    row = response["fixtures"][0]
    assert row["lifecycle"]["source_reported_status"] == "scheduled"
    assert row["lifecycle"]["confirmed_status"] == "unknown"
    assert row["lifecycle"]["confirmation_status"] == "unconfirmed"
    assert row["selection_ready"] is False


def test_source_record_hash_conflict_blocks_canonical_fixture(tmp_path):
    response = build(tmp_path, record_hash="b" * 64)
    row = response["fixtures"][0]
    assert row["canonical_identity"]["fixture_id"] is None
    assert row["canonical_identity"]["status"] == "identity_conflict"
    assert row["selection_ready"] is False


def test_v2_catalogue_keeps_source_ids_separate_from_canonical_ids(tmp_path):
    row = build(tmp_path)["fixtures"][0]
    assert row["source_identity"]["source_fixture_id"] == "future-1"
    assert row["canonical_identity"]["fixture_id"] == FIXTURE
    assert row["source_identity"]["source_fixture_id"] != row["canonical_identity"]["fixture_id"]


def test_fixture_catalogue_v2_does_not_approve_or_write(tmp_path):
    response = build(tmp_path)
    assert response["diagnostics"]["source_snapshot"]["status"] == "validated"
    assert response["diagnostics"]["selection_ready_count"] == 1
    assert response["diagnostics"]["warnings"]


def test_fixture_catalogue_workflow_uses_adp01_freshness_and_v2_schedule_registry():
    root = Path(__file__).parents[1]
    for workflow_name in (
        "prediction-fixture-catalogue.yml", "prediction-fixture-request.yml",
    ):
        workflow = (root / ".github" / "workflows" / workflow_name).read_text()
        assert "--freshness-limit-hours 24" in workflow
        assert "fixture_schedule_evidence.v2.snapshot.json" in workflow



def test_v2_catalogue_returns_every_matching_fixture_without_a_count_cap(tmp_path):
    make_store(tmp_path, timezone_value="Europe/London")
    fixtures_path = tmp_path / "fixtures.csv"
    with fixtures_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)

    template = dict(rows[0])
    for index in range(300):
        row = dict(template)
        row["fixture_id"] = f"unbounded-v2-{index:03d}"
        row["source_record_id"] = row["fixture_id"]
        row["kickoff_date"] = "2026-12-01"
        rows.append(row)

    with fixtures_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    request = dict(REQUEST, search_term="Arsenal")
    response = build_fixture_selection_catalogue_v2(
        request,
        data_dir=tmp_path,
        team_registry_path=tmp_path / "missing-team-registry.json",
        fixture_registry_path=tmp_path / "missing-fixture-registry.json",
        schedule_evidence_path=tmp_path / "missing-schedule-evidence.json",
        freshness_limit_hours=24,
        now=NOW,
    )

    schema = json.loads(
        (Path(__file__).parents[1] / "contracts" / "fixture-selection-catalogue.v2.schema.json")
        .read_text(encoding="utf-8")
    )
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response)

    assert response["diagnostics"]["matched_count"] == 301
    assert response["diagnostics"]["returned_count"] == 301
    assert len(response["fixtures"]) == 301
    assert response["diagnostics"]["selection_ready_count"] == 0
    assert response["diagnostics"]["blocked_count"] == 301
    assert all(row["selection_ready"] is False for row in response["fixtures"])
