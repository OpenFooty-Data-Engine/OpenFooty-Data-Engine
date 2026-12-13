from __future__ import annotations

import json

import pytest

from openfooty.prediction_feature_bundle_v1 import (
    PredictionFeatureBundleError,
    build_prediction_feature_bundle_v1,
)
from openfooty.strength_of_schedule import build_strength_of_schedule_features
from tests.test_prediction_response_v2 import build as build_v2_response


def _table_ranking(as_of: str = "2026-11-30T18:00:00Z") -> dict:
    return {
        "contract_version": "openfooty-table-ranking-v1",
        "competition": "Premier League",
        "season": "2026/27",
        "as_of_utc": as_of,
        "ranking_status": "BLOCKED_RULE_EVIDENCE_OR_INPUT",
        "blocked_reasons": ["official_tie_break_rules_not_verified"],
        "rows": [],
        "rule_evidence_ref": None,
        "rule_id": None,
        "classification_stage": None,
        "canonical_standings_eligible": False,
        "model_feature_eligible": False,
    }


def _binding(fixture: dict, *, season_id: str | None = None) -> dict:
    return {
        "fixture_id": fixture["fixture_id"],
        "competition_id": fixture["competition_id"],
        "season_id": season_id or fixture["season_id"],
        "home_team_id": fixture["home_team_id"],
        "away_team_id": fixture["away_team_id"],
        "kickoff_at_utc": fixture["kickoff_at_utc"],
        "source_id": fixture.get("source_id"),
        "source_fixture_id": fixture.get("source_fixture_id"),
        "competition": "Premier League",
        "season": "2026/27",
    }


def test_bundle_marks_missing_contracts_explicit_and_is_hashable(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    bundle = build_prediction_feature_bundle_v1(response)
    assert bundle["bundle_status"] == "BUNDLE_AVAILABLE"
    assert bundle["fixture_identity"]["fixture_id"] == response["fixture"]["canonical_identity"]["fixture_id"]
    assert {
        name: entry["status"] for name, entry in bundle["contracts"].items()
    } == {
        "strength_of_schedule": "NOT_SUPPLIED",
        "standings_reconstruction": "NOT_SUPPLIED",
        "official_standings_comparison": "NOT_SUPPLIED",
        "table_ranking": "NOT_SUPPLIED",
    }
    assert len(bundle["bundle_sha256"]) == 64
    assert bundle["cross_source_fixture_identity_registry"]["registry_version"] == "openfooty-cross-source-fixture-identity-v1"
    registry_links = bundle["cross_source_fixture_identity_registry"]["links"]
    assert registry_links
    assert all(link["identity_status"] != "approved" for link in registry_links)
    assert all(link["canonical_fixture_id"] is None for link in registry_links)
    assert any(link["identity_status"] == "candidate" for link in registry_links)
    assert all(
        link["kickoff_assumption_review_status"] == "UNREVIEWED"
        for link in registry_links
    )


def test_competition_season_contract_is_schema_validated_but_scope_unverified(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    fixture = {
        "fixture_id": response["fixture"]["canonical_identity"]["fixture_id"],
        "competition_id": response["fixture"]["competition_id"],
        "season_id": response["fixture"]["season_id"],
        "home_team_id": response["fixture"]["canonical_identity"]["home_team_id"],
        "away_team_id": response["fixture"]["canonical_identity"]["away_team_id"],
        "kickoff_at_utc": response["fixture"]["kickoff"]["kickoff_at_utc"],
        "source_id": response["fixture"]["source_identity"]["source_id"],
        "source_fixture_id": response["fixture"]["source_identity"]["source_fixture_id"],
    }
    wrapper = {"binding": _binding(fixture), "payload": _table_ranking()}
    bundle = build_prediction_feature_bundle_v1(
        response, contract_wrappers={"table_ranking": wrapper}
    )
    entry = bundle["contracts"]["table_ranking"]
    assert entry["status"] == "SCOPE_UNVERIFIED"
    assert entry["binding_status"] == "SCOPE_UNVERIFIED"
    assert entry["feature_eligible"] is False
    assert entry["payload"]["model_feature_eligible"] is False


def test_fixture_binding_mismatch_is_not_accepted(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    fixture = {
        "fixture_id": response["fixture"]["canonical_identity"]["fixture_id"],
        "competition_id": response["fixture"]["competition_id"],
        "season_id": response["fixture"]["season_id"],
        "home_team_id": response["fixture"]["canonical_identity"]["home_team_id"],
        "away_team_id": response["fixture"]["canonical_identity"]["away_team_id"],
        "kickoff_at_utc": response["fixture"]["kickoff"]["kickoff_at_utc"],
        "source_id": response["fixture"]["source_identity"]["source_id"],
        "source_fixture_id": response["fixture"]["source_identity"]["source_fixture_id"],
    }
    wrapper = {
        "binding": _binding(fixture, season_id="wrong-season"),
        "payload": _table_ranking(),
    }
    bundle = build_prediction_feature_bundle_v1(
        response, contract_wrappers={"table_ranking": wrapper}
    )
    assert bundle["contracts"]["table_ranking"]["status"] == "MISMATCHED"
    assert bundle["contracts"]["table_ranking"]["feature_eligible"] is False


def test_non_pre_kickoff_contract_is_blocked(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    fixture = {
        "fixture_id": response["fixture"]["canonical_identity"]["fixture_id"],
        "competition_id": response["fixture"]["competition_id"],
        "season_id": response["fixture"]["season_id"],
        "home_team_id": response["fixture"]["canonical_identity"]["home_team_id"],
        "away_team_id": response["fixture"]["canonical_identity"]["away_team_id"],
        "kickoff_at_utc": response["fixture"]["kickoff"]["kickoff_at_utc"],
        "source_id": response["fixture"]["source_identity"]["source_id"],
        "source_fixture_id": response["fixture"]["source_identity"]["source_fixture_id"],
    }
    wrapper = {
        "binding": _binding(fixture),
        "payload": _table_ranking(as_of=fixture["kickoff_at_utc"]),
    }
    bundle = build_prediction_feature_bundle_v1(
        response, contract_wrappers={"table_ranking": wrapper}
    )
    assert bundle["contracts"]["table_ranking"]["status"] == "NOT_PRE_KICKOFF"
    assert bundle["contracts"]["table_ranking"]["feature_eligible"] is False


def test_invalid_contract_schema_is_explicit(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    fixture = {
        "fixture_id": response["fixture"]["canonical_identity"]["fixture_id"],
        "competition_id": response["fixture"]["competition_id"],
        "season_id": response["fixture"]["season_id"],
        "home_team_id": response["fixture"]["canonical_identity"]["home_team_id"],
        "away_team_id": response["fixture"]["canonical_identity"]["away_team_id"],
        "kickoff_at_utc": response["fixture"]["kickoff"]["kickoff_at_utc"],
        "source_id": response["fixture"]["source_identity"]["source_id"],
        "source_fixture_id": response["fixture"]["source_identity"]["source_fixture_id"],
    }
    bundle = build_prediction_feature_bundle_v1(
        response,
        contract_wrappers={
            "table_ranking": {"binding": _binding(fixture), "payload": {}}
        },
    )
    assert bundle["contracts"]["table_ranking"]["status"] == "INVALID"
    assert bundle["contracts"]["table_ranking"]["validation_errors"]


def test_contract_directory_uses_fixture_scoped_files(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    fixture_id = response["fixture"]["canonical_identity"]["fixture_id"]
    folder = tmp_path / fixture_id
    folder.mkdir()
    wrapper = {
        "binding": {
            "fixture_id": fixture_id,
            "competition_id": response["fixture"]["competition_id"],
            "season_id": response["fixture"]["season_id"],
            "home_team_id": response["fixture"]["canonical_identity"]["home_team_id"],
            "away_team_id": response["fixture"]["canonical_identity"]["away_team_id"],
            "kickoff_at_utc": response["fixture"]["kickoff"]["kickoff_at_utc"],
            "source_id": response["fixture"]["source_identity"]["source_id"],
            "source_fixture_id": response["fixture"]["source_identity"]["source_fixture_id"],
            "competition": "Premier League",
            "season": "2026/27",
        },
        "payload": _table_ranking(),
    }
    (folder / "table_ranking.json").write_text(json.dumps(wrapper), encoding="utf-8")
    bundle = build_prediction_feature_bundle_v1(response, contracts_dir=tmp_path)
    assert bundle["contracts"]["table_ranking"]["status"] == "SCOPE_UNVERIFIED"



def test_sos_source_native_fixture_identity_binds_to_canonical_v2_fixture(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    fixture = response["fixture"]
    source_identity = fixture["source_identity"]
    canonical_identity = fixture["canonical_identity"]
    provenance = fixture["provenance"]
    target = {
        "fixture_id": source_identity["source_fixture_id"],
        "competition_id": fixture["competition_id"],
        "season_id": fixture["season_id"],
        "home_team_id": canonical_identity["home_team_id"],
        "away_team_id": canonical_identity["away_team_id"],
        "kickoff_utc": fixture["kickoff"]["kickoff_at_utc"],
        "source_id": source_identity["source_id"],
        "source_record_id": source_identity["source_fixture_id"],
        "record_hash": source_identity["source_record_hash"],
        "source_url": provenance["source_url"],
        "retrieved_at_utc": provenance["retrieved_at_utc"],
    }
    feature = build_strength_of_schedule_features(
        [], [target],
        current_season_id=fixture["season_id"],
        previous_season_id="explicit-previous-season",
    )[0]
    wrapper = {"binding": _binding({
        "fixture_id": canonical_identity["fixture_id"],
        "competition_id": fixture["competition_id"],
        "season_id": fixture["season_id"],
        "home_team_id": canonical_identity["home_team_id"],
        "away_team_id": canonical_identity["away_team_id"],
        "kickoff_at_utc": fixture["kickoff"]["kickoff_at_utc"],
        "source_id": source_identity["source_id"],
        "source_fixture_id": source_identity["source_fixture_id"],
    }), "payload": feature}
    bundle = build_prediction_feature_bundle_v1(
        response, contract_wrappers={"strength_of_schedule": wrapper}
    )
    entry = bundle["contracts"]["strength_of_schedule"]
    assert entry["status"] == "VALIDATED"
    assert entry["binding_status"] == "MATCHED"
    assert entry["feature_eligible"] is False
    assert entry["payload"]["target_fixture"]["fixture_id"] == source_identity["source_fixture_id"]


def test_bundle_hash_is_deterministic_for_same_response_and_contracts(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    first = build_prediction_feature_bundle_v1(response)
    second = build_prediction_feature_bundle_v1(response)
    assert first["bundle_sha256"] == second["bundle_sha256"]



def test_invalid_cross_source_identity_registry_blocks_bundle_build(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    with pytest.raises(PredictionFeatureBundleError, match="Cross-source fixture identity registry"):
        build_prediction_feature_bundle_v1(
            response,
            cross_source_identity_registry={
                "registry_version": "wrong-version",
                "generated_at_utc": "2026-12-02T00:00:00Z",
                "links": [],
            },
        )


def test_supplied_candidate_cross_source_registry_is_preserved(tmp_path, monkeypatch):
    response = build_v2_response(tmp_path, monkeypatch)
    candidate_registry = {
        "registry_version": "openfooty-cross-source-fixture-identity-v1",
        "generated_at_utc": "2026-12-02T00:00:00Z",
        "links": [],
    }
    bundle = build_prediction_feature_bundle_v1(
        response, cross_source_identity_registry=candidate_registry
    )
    assert bundle["cross_source_fixture_identity_registry"] == candidate_registry
