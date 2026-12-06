import json
from datetime import datetime, timezone

import pytest

from openfooty.model_feature_record import (
    TACTICAL_GROUP_METRICS,
    build_unified_pre_match_feature_record,
    load_model_weights,
    write_feature_record,
)


def _target():
    return {
        "fixture_id": "eng.1:TARGET-1",
        "competition_id": "eng.1",
        "season_id": "2026",
        "kickoff_utc": "2026-11-30T20:00:00Z",
        "home_team_id": "team-home",
        "away_team_id": "team-away",
        "source_id": "espn",
        "source_record_id": "TARGET-1",
        "record_hash": "e" * 64,
        "source_url": "https://site.api.espn.com/scoreboard?dates=20261130",
        "retrieved_at_utc": "2026-11-30T18:00:00Z",
    }


def _policy_temporal():
    return {
        "current_season_id": "2026",
        "previous_season_id": "2025",
        "target_fixtures_current_season_only": True,
        "strictly_before_target_kickoff": True,
        "older_season_fallback": False,
    }


def _temporal_team(team_id, complete=True):
    weighted = {
        "weighted_points_rate": 1.8,
        "weighted_goals_for_per_match": 1.7,
        "weighted_goals_against_per_match": 0.9,
        "weighted_goal_difference_per_match": 0.8,
    } if complete else None
    provenance = [{
        "match_id": f"eng.1:HIST-{team_id}",
        "kickoff_utc": "2026-11-28T15:00:00Z",
        "retrieved_at_utc": "2026-11-29T10:00:00Z",
        "record_hash": "a" * 64,
    }]
    return {
        "team_id": team_id,
        "history": {
            "coverage_complete": complete,
            "weighted_features": weighted,
            "form_last_10": "WWDLWWDWWW" if complete else "WWDL",
            "provenance": provenance,
        },
        "venue_history": {
            "coverage_complete": complete,
            "weighted_features": weighted,
            "provenance": provenance,
        },
    }


def _temporal(complete=True):
    return {
        "feature_version": "pre-match-team-features-v1",
        "target_fixture": _target(),
        "history_policy": _policy_temporal(),
        "home_team": _temporal_team("team-home", complete),
        "away_team": _temporal_team("team-away", complete),
    }


def _strength_team(team_id):
    return {
        "team_id": team_id,
        "team_history_complete": True,
        "opponent_ratings_complete": True,
        "weighted_strength_of_schedule": 0.52,
        "provenance": [{
            "match_id": f"eng.1:SOS-{team_id}",
            "kickoff_utc": "2026-11-28T15:00:00Z",
            "retrieved_at_utc": "2026-11-29T10:00:00Z",
            "record_hash": "b" * 64,
        }],
    }


def _strength():
    return {
        "feature_version": "opponent-strength-asof-v1",
        "target_fixture": {
            key: _target()[key]
            for key in (
                "fixture_id",
                "competition_id",
                "season_id",
                "kickoff_utc",
                "source_id",
                "source_record_id",
                "record_hash",
                "source_url",
                "retrieved_at_utc",
            )
        },
        "history_policy": {
            "current_season_id": "2026",
            "previous_season_id": "2025",
            "target_fixtures_current_season_only": True,
            "strict_kickoff_and_retrieval_time_boundaries": True,
            "opponent_strength_as_of_historical_match_kickoff": True,
            "older_season_fallback": False,
        },
        "home_team": _strength_team("team-home"),
        "away_team": _strength_team("team-away"),
    }


def _tactical_team(team_id):
    coverage = {
        metric: {"complete": True, "available_values": 10, "required_values": 10}
        for metrics in TACTICAL_GROUP_METRICS.values()
        for metric in metrics
    }
    return {
        "team_id": team_id,
        "history_complete": True,
        "feature_coverage": coverage,
        "playing_style": {"possession_percent": 55.0},
        "defensive_structure": {"tackles": 15.0},
        "attacking_approach": {"shots": 12.0, "tracked_xg": 1.2},
    }


def _tactical():
    return {
        "feature_version": "tactical-features-v1",
        "source": {"source_id": "11footy", "archive_sha256": "c" * 64},
        "target_fixture": _target(),
        "history_policy": _policy_temporal(),
        "home_team": _tactical_team("team-home"),
        "away_team": _tactical_team("team-away"),
        "tactical_matchup": {
            "compatibility_score": None,
            "compatibility_status": "NOT_CALCULATED_PENDING_VALIDATION_AND_CALIBRATION",
            "home_minus_away": {},
        },
        "readiness": {
            "prediction_ready": False,
            "latest_selected_source_retrieval_utc": "2026-11-29T10:00:00Z",
        },
    }


def _availability():
    return {
        "schema_version": "fpl-pre-match-availability-observations-v1",
        "source_id": "fpl",
        "fixture_id": "eng.1:TARGET-1",
        "competition_id": "eng.1",
        "as_of_kickoff_utc": "2026-11-30T20:00:00Z",
        "snapshot": {
            "retrieved_at_utc": "2026-11-29T12:00:00Z",
            "snapshot_sha256": "d" * 64,
            "payload_sha256": "f" * 64,
        },
        "home_team": {"canonical_team_id": "team-home"},
        "away_team": {"canonical_team_id": "team-away"},
        "coverage_status": "observed",
        "team_impact_score": None,
        "prediction_use": False,
    }


def _build(**kwargs):
    return build_unified_pre_match_feature_record(
        kwargs.get("temporal", _temporal()),
        kwargs.get("strength", _strength()),
        kwargs.get("tactical", _tactical()),
        kwargs.get("availability", _availability()),
        now=datetime(2026, 11, 30, 19, 0, tzinfo=timezone.utc),
    )


def test_original_model_weights_are_exact_and_not_applied():
    config = load_model_weights()
    assert sum(config["model_weights"].values()) == 100
    assert sum(config["tactical_subweights"].values()) == 30
    assert config["model_weights"] == {
        "recent_form": 20,
        "goals_scored": 10,
        "goals_conceded": 10,
        "home_away": 10,
        "strength_of_schedule": 15,
        "player_availability": 5,
        "tactical_analysis": 30,
    }
    assert config["policy"]["apply_weights"] is False


def test_assembler_preserves_components_but_never_predicts():
    record = _build()
    assert record["components"]["recent_form"]["status"]["complete"] is True
    assert record["components"]["goals_scored"]["status"]["complete"] is True
    assert record["components"]["goals_conceded"]["status"]["complete"] is True
    assert record["components"]["home_away"]["status"]["complete"] is True
    assert record["components"]["strength_of_schedule"]["status"]["complete"] is True
    assert record["components"]["player_availability"]["status"]["complete"] is False
    assert record["components"]["tactical_analysis"]["status"]["complete"] is False
    assert record["components"]["tactical_analysis"]["playing_style"]["status"]["complete"] is True
    assert record["components"]["tactical_analysis"]["tactical_compatibility"]["score"] is None
    assert record["feature_record_complete"] is False
    assert record["prediction_ready"] is False
    assert record["prediction_score"] is None
    assert record["prediction_probabilities"] is None
    assert record["weights_applied"] is False
    assert record["missing_component_renormalization_applied"] is False


def test_hash_is_stable_across_generated_at_times():
    first = _build()
    second = build_unified_pre_match_feature_record(
        _temporal(),
        _strength(),
        _tactical(),
        _availability(),
        now=datetime(2026, 11, 30, 19, 59, tzinfo=timezone.utc),
    )
    assert first["feature_record_sha256"] == second["feature_record_sha256"]


def test_exact_fixture_identity_mismatch_is_rejected():
    tactical = _tactical()
    tactical["target_fixture"]["fixture_id"] = "eng.1:OTHER"
    with pytest.raises(ValueError, match="target fixture identity"):
        _build(tactical=tactical)


def test_home_away_team_identity_mismatch_is_rejected():
    strength = _strength()
    strength["away_team"]["team_id"] = "wrong-team"
    with pytest.raises(ValueError, match="home/away team identity"):
        _build(strength=strength)


def test_post_kickoff_source_retrieval_is_rejected():
    temporal = _temporal()
    temporal["home_team"]["history"]["provenance"][0]["retrieved_at_utc"] = (
        "2026-11-30T20:00:00Z"
    )
    with pytest.raises(ValueError, match="at/after target kickoff"):
        _build(temporal=temporal)


def test_incomplete_history_is_preserved_and_not_renormalized():
    record = _build(temporal=_temporal(complete=False))
    assert record["components"]["recent_form"]["status"]["complete"] is False
    assert record["components"]["goals_scored"]["home_weighted_goals_for_per_match"] is None
    assert record["components"]["goals_conceded"]["away_weighted_goals_against_per_match"] is None
    assert record["components"]["recent_form"]["weight_percent"] == 20
    assert record["weights_applied"] is False
    assert record["prediction_ready"] is False


def test_unvalidated_tactical_compatibility_score_is_rejected():
    tactical = _tactical()
    tactical["tactical_matchup"]["compatibility_score"] = 0.7
    with pytest.raises(ValueError, match="without validation metadata"):
        _build(tactical=tactical)


def test_unvalidated_availability_impact_score_is_rejected():
    availability = _availability()
    availability["team_impact_score"] = 0.4
    with pytest.raises(ValueError, match="without validation metadata"):
        _build(availability=availability)


def test_content_addressed_record_write_is_idempotent(tmp_path):
    record = _build()
    first = write_feature_record(record, tmp_path)
    second = write_feature_record(record, tmp_path)
    assert first == second
    stored = json.loads(first.read_text())
    assert stored["feature_record_sha256"] == record["feature_record_sha256"]


def test_invalid_weight_totals_are_rejected(tmp_path):
    from openfooty.model_feature_record import DEFAULT_WEIGHTS_PATH

    config = json.loads(DEFAULT_WEIGHTS_PATH.read_text())
    config["model_weights"]["recent_form"] = 19
    path = tmp_path / "weights.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="sum to 100"):
        load_model_weights(path)



def test_unsupported_fpl_competition_remains_unknown_without_team_rows():
    availability = {
        "source_id": "fpl",
        "supported": False,
        "fixture_id": "eng.1:TARGET-1",
        "competition_id": "eng.1",
        "as_of_kickoff_utc": "2026-11-30T20:00:00Z",
        "home_team_id": "team-home",
        "away_team_id": "team-away",
        "team_impact_score": None,
    }
    record = _build(availability=availability)
    assert record["components"]["player_availability"]["status"]["complete"] is False
    assert record["components"]["player_availability"]["observations"]["supported"] is False
    assert record["prediction_ready"] is False


def test_tactical_compatibility_requires_validation_and_calibration():
    tactical = _tactical()
    tactical["tactical_matchup"].update({
        "compatibility_score": 0.7,
        "compatibility_validated": True,
        "formula_version": "compat-v1",
    })
    with pytest.raises(ValueError, match="without validation metadata"):
        _build(tactical=tactical)


def test_availability_impact_requires_validation_and_calibration():
    availability = _availability()
    availability.update({
        "team_impact_score": 0.4,
        "team_impact_validated": True,
        "team_impact_formula_version": "impact-v1",
    })
    with pytest.raises(ValueError, match="without validation metadata"):
        _build(availability=availability)


def test_original_component_weights_are_preserved():
    record = _build()
    assert record["components"]["recent_form"]["weight_percent"] == 20
    assert record["components"]["goals_scored"]["weight_percent"] == 10
    assert record["components"]["goals_conceded"]["weight_percent"] == 10
    assert record["components"]["home_away"]["weight_percent"] == 10
    assert record["components"]["strength_of_schedule"]["weight_percent"] == 15
    assert record["components"]["player_availability"]["weight_percent"] == 5
    assert record["components"]["tactical_analysis"]["weight_percent"] == 30


def test_incomplete_components_disable_prediction_and_training():
    record = _build(temporal=_temporal(complete=False))
    assert record["prediction_ready"] is False
    assert record["prediction_score"] is None
    assert record["prediction_probabilities"] is None
    assert record["weights_applied"] is False
    assert record["missing_component_renormalization_applied"] is False


def test_older_season_fallback_is_rejected_for_temporal():
    temporal = _temporal()
    temporal["history_policy"]["older_season_fallback"] = True
    with pytest.raises(ValueError, match="older-season fallback"):
        _build(temporal=temporal)


def test_older_season_fallback_is_rejected_for_strength():
    strength = _strength()
    strength["history_policy"]["older_season_fallback"] = True
    with pytest.raises(ValueError, match="older-season fallback"):
        _build(strength=strength)


def test_older_season_fallback_is_rejected_for_tactical():
    tactical = _tactical()
    tactical["history_policy"]["older_season_fallback"] = True
    with pytest.raises(ValueError, match="older-season fallback"):
        _build(tactical=tactical)


def test_target_fixtures_current_season_only_is_rejected_for_temporal():
    temporal = _temporal()
    temporal["history_policy"]["target_fixtures_current_season_only"] = False
    with pytest.raises(ValueError, match="does not restrict targets to current season"):
        _build(temporal=temporal)


def test_target_fixtures_current_season_only_is_rejected_for_strength():
    strength = _strength()
    strength["history_policy"]["target_fixtures_current_season_only"] = False
    with pytest.raises(ValueError, match="does not restrict targets to current season"):
        _build(strength=strength)


def test_target_fixtures_current_season_only_is_rejected_for_tactical():
    tactical = _tactical()
    tactical["history_policy"]["target_fixtures_current_season_only"] = False
    with pytest.raises(ValueError, match="does not restrict targets to current season"):
        _build(tactical=tactical)
