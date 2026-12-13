from __future__ import annotations

import csv
import json

import pytest
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from openfooty.canonical_fixture_identity import FIXTURE_IDENTITY_REGISTRY_VERSION
from openfooty.fixture_readiness_evidence import SCHEDULE_EVIDENCE_REGISTRY_VERSION
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION
from openfooty.prediction_response_v2 import build_prediction_response_v2
from openfooty.prediction_contract_v2 import (
    PredictionContractV2Error,
    validate_prediction_response_v2,
)

NOW = "2026-11-29T18:00:00Z"
HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"
FIXTURE = "20000000-0000-4000-8000-000000000001"
SOURCE = "openfootball_football_json"
HASH = "a" * 64


def team(team_id: str, name: str) -> dict:
    return {
        "canonical_team_id": team_id, "canonical_name": name,
        "identity_status": "evidence_reviewed", "created_at_utc": NOW,
        "created_by": "test", "identity_evidence_refs": ["evidence:team"],
        "reviewed_at_utc": NOW, "reviewer_id": "reviewer",
        "country_alpha2": "GB", "association_scope": "England",
        "gender": "unknown", "age_group": "senior", "team_scope": "first_team",
        "canonical_club_id": None,
    }


def link(link_id: str, source_team_id: str, canonical_team_id: str) -> dict:
    return {
        "link_id": link_id, "source_id": SOURCE,
        "source_team_id": source_team_id, "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27", "canonical_team_id": canonical_team_id,
        "observed_team_name": source_team_id, "link_status": "approved",
        "decision_basis": "reviewed exact source identity",
        "evidence_refs": ["evidence:link"], "created_at_utc": NOW,
        "created_by": "test", "reviewer_id": "reviewer", "decided_at_utc": NOW,
    }


def team_registry() -> dict:
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION, "generated_at_utc": NOW,
        "canonical_teams": [team(HOME, "Home FC"), team(AWAY, "Away FC")],
        "source_links": [
            link("30000000-0000-4000-8000-000000000001", "home", HOME),
            link("30000000-0000-4000-8000-000000000002", "away", AWAY),
        ],
        "alias_evidence": [], "team_competition_memberships": [], "identity_events": [],
    }


def fixture_registry() -> dict:
    return {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_fixtures": [{
            "canonical_fixture_id": FIXTURE, "source_id": SOURCE,
            "source_fixture_id": "legacy-fixture-1", "source_record_hash": HASH,
            "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
            "home_canonical_team_id": HOME, "away_canonical_team_id": AWAY,
            "identity_status": "evidence_reviewed", "evidence_refs": ["evidence:fixture"],
            "created_at_utc": NOW, "created_by": "test",
            "reviewer_id": "reviewer", "reviewed_at_utc": NOW,
        }],
    }


def schedule_registry(**changes) -> dict:
    record = {
        "source_id": SOURCE, "source_fixture_id": "legacy-fixture-1",
        "source_record_hash": HASH, "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "lifecycle_status": "scheduled",
        "confirmation_status": "confirmed", "evidence_refs": ["official:fixture"],
        "source_publisher": "Competition organiser",
        "source_url": "https://official.example/fixture",
        "retrieved_at_utc": NOW,
        "payload_sha256": "b" * 64,
        "retained_artifact_ref": "artifact:official-schedule:5678",
        "kickoff_date": "2026-11-30", "kickoff_time_local": "19:00",
        "kickoff_timezone": "Europe/London", "kickoff_at_utc": None,
        "reviewer_id": "reviewer", "reviewed_at_utc": NOW,
    }
    return {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": NOW, "schedule_evidence": [{**record, **changes}],
    }


def source_fixture(**changes) -> dict:
    row = {
        "source_id": SOURCE, "fixture_id": "legacy-fixture-1",
        "record_hash": HASH, "source_record_id": "target-source-record", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "home", "away_team_id": "away",
        "kickoff_date": "2026-11-30", "kickoff_time_local": "19:00",
        "kickoff_timezone": "Europe/London", "status": "scheduled",
        "source_url": "https://example.org/fixture", "retrieved_at_utc": NOW,
        "parser_version": "1.0",
    }
    return {**row, **changes}


def setup_inputs(tmp_path: Path, monkeypatch, *, include_registries=True, fixture_changes=None, include_history=False):
    import openfooty.prediction_response_v2 as producer

    monkeypatch.setattr(producer, "validate_request", lambda request: dict(request))
    data_dir = tmp_path / "processed"
    data_dir.mkdir()
    teams = [
        {"team_id": "home", "name": "Home FC"},
        {"team_id": "away", "name": "Away FC"},
    ]
    with (data_dir / "teams.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=teams[0].keys())
        writer.writeheader()
        writer.writerows(teams)
    row = source_fixture(**(fixture_changes or {}))
    fixture_rows = [row]
    result_fields = [
        "source_id", "fixture_id", "home_score", "away_score", "result_status",
        "source_url", "retrieved_at_utc", "parser_version", "source_record_id", "record_hash",
    ]
    statistic_fields = [
        "source_id", "fixture_id", "team_id", "statistic", "value",
        "source_url", "retrieved_at_utc", "parser_version", "source_record_id", "record_hash",
    ]
    result_rows = []
    statistic_rows = []
    if include_history:
        for index in range(1, 11):
            fixture_id = f"past-{index:02d}"
            fixture_rows.append(source_fixture(
                fixture_id=fixture_id, source_record_id=f"fixture-{index:02d}",
                record_hash=f"{index:064x}", kickoff_date=f"2026-11-{index:02d}", status="finished",
            ))
            result_rows.append({
                "source_id": SOURCE, "fixture_id": fixture_id,
                "home_score": str(index % 4), "away_score": str((index + 1) % 3),
                "result_status": "final", "source_url": "https://example.org/results",
                "retrieved_at_utc": NOW, "parser_version": "1.0",
                "source_record_id": f"result-{index:02d}", "record_hash": f"{index + 100:064x}",
            })
            for team_id in ("home", "away"):
                statistic_rows.append({
                    "source_id": SOURCE, "fixture_id": fixture_id,
                    "team_id": team_id, "statistic": "shots",
                    "value": str(10 + index), "source_url": "https://example.org/stats",
                    "retrieved_at_utc": NOW, "parser_version": "1.0",
                    "source_record_id": f"stats-{team_id}-{index:02d}", "record_hash": f"{index + 200:064x}",
                })
    with (data_dir / "fixtures.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=row.keys())
        writer.writeheader()
        writer.writerows(fixture_rows)
    with (data_dir / "results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=result_fields)
        writer.writeheader()
        writer.writerows(result_rows)
    with (data_dir / "match_statistics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=statistic_fields)
        writer.writeheader()
        writer.writerows(statistic_rows)

    paths = {
        "team": tmp_path / "team-registry.json",
        "fixture": tmp_path / "fixture-registry.json",
        "schedule": tmp_path / "schedule-evidence.json",
    }
    if include_registries:
        for key, value in (
            ("team", team_registry()),
            ("fixture", fixture_registry()),
            ("schedule", schedule_registry()),
        ):
            paths[key].write_text(json.dumps(value), encoding="utf-8")
    return data_dir, paths


def request() -> dict:
    return {
        "request_id": "request:openfooty:20261129:0001",
        "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
        "home_team": "Home FC", "away_team": "Away FC",
        "kickoff_date": "2026-11-30",
    }


def build(tmp_path, monkeypatch, *, include_registries=True, fixture_changes=None):
    data_dir, paths = setup_inputs(
        tmp_path, monkeypatch, include_registries=include_registries,
        fixture_changes=fixture_changes,
    )
    return build_prediction_response_v2(
        request(), data_dir=data_dir, team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"], schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24, now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
        snapshot_metadata={"run_id": "1234", "artifact_id": "5678", "head_sha": "a" * 40},
    )


def test_reviewed_fixture_response_is_selection_ready_but_prediction_blocked(tmp_path, monkeypatch):
    response = build(tmp_path, monkeypatch)
    schema_path = Path(__file__).resolve().parents[1] / "contracts" / "prediction-data-response.v2.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response)
    assert response["response_status"] == "DATA_AVAILABLE"
    assert response["request_correlation_id"] == request()["request_id"]
    assert response["fixture"]["canonical_identity"] == {
        "fixture_id": FIXTURE, "home_team_id": HOME, "away_team_id": AWAY,
        "status": "evidence_reviewed",
    }
    assert response["fixture"]["source_identity"]["source_fixture_id"] == "legacy-fixture-1"
    assert response["fixture_readiness"]["selection_ready"] is True
    assert response["home_away_evidence"]["feature_version"] == "home-away-performance-evidence-v2"
    assert response["home_away_evidence"]["home_team"]["history_match_count"] == 0
    assert response["home_away_evidence"]["away_team"]["history_match_count"] == 0
    assert response["home_away_evidence"]["home_team"]["home_venue"]["match_count"] == 0
    assert response["home_away_evidence"]["home_team"]["away_venue"]["match_count"] == 0
    assert response["home_away_evidence"]["history_policy"]["model_score_computed"] is False
    assert response["prediction_action_ready"] is False
    assert response["model_readiness"]["status"] == "blocked"
    assert response["team_profiles"]["home"]["canonical_team_id"] == HOME
    assert response["team_profiles"]["away"]["canonical_team_id"] == AWAY
    assert response["team_profiles"]["home"]["recent_matches"] == []
    assert "team_profiles_home_history_incomplete" in response["diagnostics"]["blockers"]


def test_missing_reviewed_registries_returns_incomplete_without_minted_ids(tmp_path, monkeypatch):
    response = build(tmp_path, monkeypatch, include_registries=False)
    assert response["response_status"] == "DATA_AVAILABLE"
    assert response["fixture"]["canonical_identity"]["fixture_id"] is None
    assert response["fixture"]["canonical_identity"]["home_team_id"] is None
    assert response["fixture_readiness"]["selection_ready"] is False
    assert "reviewed_fixture_identity_registry_missing" in response["fixture_readiness"]["blockers"]
    assert "reviewed_schedule_evidence_registry_missing" in response["fixture_readiness"]["blockers"]
    assert response["prediction_action_ready"] is False


def test_source_status_alone_never_confirms_schedule(tmp_path, monkeypatch):
    import openfooty.prediction_response_v2 as producer

    data_dir, paths = setup_inputs(tmp_path, monkeypatch, include_registries=True)
    paths["schedule"].unlink()
    response = producer.build_prediction_response_v2(
        request(), data_dir=data_dir, team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"], schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24, now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
    )
    assert response["fixture"]["lifecycle"]["source_reported_status"] == "scheduled"
    assert response["fixture"]["lifecycle"]["confirmed_status"] == "unknown"
    assert response["fixture"]["lifecycle"]["confirmation_status"] == "unconfirmed"
    assert response["fixture_readiness"]["selection_ready"] is False


def test_record_hash_mismatch_blocks_fixture_identity(tmp_path, monkeypatch):
    response = build(tmp_path, monkeypatch, fixture_changes={"record_hash": "b" * 64})
    assert response["response_status"] == "DATA_AVAILABLE"
    assert response["fixture"]["canonical_identity"]["fixture_id"] is None
    assert response["fixture"]["canonical_identity"]["status"] == "identity_conflict"
    assert response["fixture_readiness"]["selection_ready"] is False


def test_prediction_response_v2_never_marks_action_ready(tmp_path, monkeypatch):
    response = build(tmp_path, monkeypatch)
    assert response["prediction_action_ready"] is False
    assert response["model_readiness"]["approved_evidence_ref"] is None


def test_missing_history_datasets_remain_explicit_without_failing_fixture_envelope(tmp_path, monkeypatch):
    data_dir, paths = setup_inputs(tmp_path, monkeypatch)
    (data_dir / "results.csv").unlink()
    (data_dir / "match_statistics.csv").unlink()

    response = build_prediction_response_v2(
        request(), data_dir=data_dir, team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"], schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24,
        now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
    )

    assert response["response_status"] == "DATA_AVAILABLE"
    assert response["team_profiles"]["home"]["recent_matches"] == []
    assert "team_history.results_dataset" in response["diagnostics"]["missing_fields"]
    assert "team_history.match_statistics_dataset" in response["diagnostics"]["missing_fields"]
    assert "team_profiles_home_history_incomplete" in response["diagnostics"]["blockers"]


def test_complete_engine_response_contains_ten_verified_histories_for_both_teams(tmp_path, monkeypatch):
    import openfooty.prediction_response_v2 as producer

    data_dir, paths = setup_inputs(tmp_path, monkeypatch, include_history=True)
    response = producer.build_prediction_response_v2(
        request(), data_dir=data_dir, team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"], schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24, now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
        snapshot_metadata={"run_id": "history-test-run", "artifact_id": "history-test-artifact", "head_sha": "a" * 40},
    )
    schema_path = Path(__file__).resolve().parents[1] / "contracts" / "prediction-data-response.v2.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(response)

    for side in ("home", "away"):
        profile = response["team_profiles"][side]
        assert profile["history_match_count"] == 10
        assert profile["history_complete"] is True
        assert len(profile["recent_matches"]) == 10
        assert [row["source_fixture_id"] for row in profile["recent_matches"]] == [
            f"past-{index:02d}" for index in range(1, 11)
        ]
        assert all(len(row["source_provenance"]) >= 2 for row in profile["recent_matches"])
        assert all(row["statistics"] == {"shots": float(10 + index)} for index, row in enumerate(profile["recent_matches"], 1))

    assert response["fixture_readiness"]["selection_ready"] is True
    assert response["home_away_evidence"] is not None, response["diagnostics"]["invalid_observations"]
    assert response["home_away_evidence"]["home_team"]["history_match_count"] == 10
    assert response["home_away_evidence"]["away_team"]["history_match_count"] == 10
    assert response["home_away_evidence"]["home_team"]["home_venue"]["match_count"] == 10
    assert response["home_away_evidence"]["home_team"]["away_venue"]["match_count"] == 0
    assert response["home_away_evidence"]["away_team"]["home_venue"]["match_count"] == 0
    assert response["home_away_evidence"]["away_team"]["away_venue"]["match_count"] == 10
    assert response["home_away_evidence"]["history_policy"]["model_score_computed"] is False
    assert response["prediction_action_ready"] is False
    assert response["model_readiness"]["status"] == "blocked"



def test_embedded_home_away_evidence_is_bound_to_exact_v2_fixture_identity(tmp_path, monkeypatch):
    response = build(
        tmp_path, monkeypatch, include_registries=True,
    )
    assert response["home_away_evidence"] is not None
    response["home_away_evidence"]["target_fixture"]["canonical_home_team_id"] = AWAY
    with pytest.raises(PredictionContractV2Error, match="home/away evidence is invalid"):
        validate_prediction_response_v2(response)


def test_previous_season_resolution_uses_immediately_preceding_competition_season():
    from openfooty.prediction_response_v2 import _previous_season_id

    seasons = [
        {"competition_id": "eng-pl", "season_id": "2024-25", "start_date": "2024-08-01", "end_date": "2025-05-31"},
        {"competition_id": "eng-pl", "season_id": "2025-26", "start_date": "2025-08-01", "end_date": "2026-05-31"},
        {"competition_id": "eng-pl", "season_id": "2026-27", "start_date": "2026-08-01", "end_date": "2027-05-31"},
        {"competition_id": "eng-cup", "season_id": "2025-26-cup", "start_date": "2025-08-01", "end_date": "2026-05-31"},
    ]

    assert _previous_season_id(seasons, "eng-pl", "2026-27") == "2025-26"
    assert _previous_season_id(seasons, "eng-pl", "missing") is None


def test_previous_season_resolution_fails_closed_on_ambiguous_latest_season():
    from openfooty.prediction_response_v2 import _previous_season_id

    seasons = [
        {"competition_id": "eng-pl", "season_id": "current", "start_date": "2026-08-01", "end_date": "2027-05-31"},
        {"competition_id": "eng-pl", "season_id": "previous-a", "start_date": "2025-08-01", "end_date": "2026-05-31"},
        {"competition_id": "eng-pl", "season_id": "previous-b", "start_date": "2025-08-01", "end_date": "2026-05-31"},
    ]

    assert _previous_season_id(seasons, "eng-pl", "current") is None
