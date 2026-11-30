from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from openfooty.layer8_player_impact_readiness import (
    Layer8ImpactContractError,
    build_layer8_player_impact_readiness,
)

ROOT = Path(__file__).resolve().parents[1]
TIMELINE = ROOT / "data/verification/layer8_availability_timeline_2026-11-30.json"
AVAILABILITY = ROOT / "data/verification/layer8_prematch_availability_aggregate_2026-11-29.json"
NOW = "2026-11-30T17:00:00Z"


def _sources():
    return (
        json.loads(TIMELINE.read_text(encoding="utf-8")),
        json.loads(AVAILABILITY.read_text(encoding="utf-8")),
    )


def _build():
    return build_layer8_player_impact_readiness(*_sources(), generated_at_utc=NOW)


def test_retained_timeline_and_availability_coverage_reconcile():
    report = _build()
    evidence = report["retained_evidence"]
    assert evidence["timeline_snapshot_count"] == 5
    assert evidence["unique_player_count"] == 675
    assert evidence["player_record_count"] == 3371
    assert evidence["latest_missing_news_timestamp_count"] == 275
    assert evidence["latest_future_news_timestamp_count"] == 0
    assert evidence["latest_missing_minutes_count"] == 0
    assert evidence["latest_missing_starts_count"] == 0
    assert evidence["datasportsapi_squad_player_records"] == 118
    assert evidence["datasportsapi_players_with_injury_object"] == 17
    assert evidence["datasportsapi_players_without_injury_object"] == 101
    assert evidence["datasportsapi_suspension_entries"] == 0
    assert evidence["missing_chance_value_count"] is None


def test_minutes_and_starts_are_participation_context_not_quality():
    report = _build()
    role = report["impact_methodology_contract"]["role_and_importance"]
    assert role["minutes_and_starts_are_participation_context_only"] is True
    assert role["importance_score_validated"] is False
    assert role["position_code_mapping_to_official_role_approved"] is False
    assert role["tactical_role_evidence_available"] is False


def test_null_injury_and_callup_semantics_remain_unknown():
    report = _build()
    availability = report["impact_methodology_contract"]["availability_status"]
    assert availability["null_injury_object_means_unknown"] is True
    assert availability["absence_from_callup_proves_injury"] is False
    assert availability["matchday_callup_confirms_starting_xi"] is False
    assert availability["provider_expected_return_is_confirmed_return_date"] is False
    assert availability["official_pre_kickoff_timestamp_required"] is True



def test_official_comparison_counts_are_retained_without_collapsing_meanings():
    report = _build()
    official = report["official_comparison"]
    assert official["aberdeen_positive_injury_records_correlated"] == 3
    assert official["aberdeen_positive_injury_records_not_assessed"] == 4
    assert official["liverpool_positive_injury_records_reviewed"] == 4
    assert official["napoli_official_callup_names_matched"] == 19
    assert official["napoli_injury_objects_absent_from_callup"] == 5
    assert official["napoli_null_injury_objects_in_callup"] == 19
    assert official["napoli_null_injury_objects_absent_from_callup"] == 7
    assert official["wolves_null_injury_records_contradicted_by_official_update"] == 1
    assert official["wolves_other_null_records_not_assessed"] == 26

def test_no_player_to_team_impact_score_is_generated_or_validated():
    report = _build()
    impact = report["impact_methodology_contract"]["team_impact"]
    assert impact["with_without_player_outcome_comparison_validated"] is False
    assert impact["replacement_quality_adjustment_validated"] is False
    assert impact["prospective_multi_round_evaluation_completed"] is False
    assert impact["player_to_team_impact_score_generated"] is False
    assert report["model_contract"]["player_availability_weight_percent"] == 5
    assert report["model_contract"]["feature_activated"] is False
    assert report["model_contract"]["score_generated"] is False
    assert report["model_contract"]["training_enabled"] is False
    assert report["model_contract"]["prediction_enabled"] is False


def test_original_ten_match_and_60_40_history_contract_is_preserved():
    history = _build()["impact_methodology_contract"]["history_contract"]
    assert history == {
        "matches_per_team_window": 10,
        "most_recent_five_weight_percent": 60,
        "preceding_five_weight_percent": 40,
        "player_specific_weights_added": False,
    }


def test_player_names_and_free_text_are_not_exported():
    report = _build()
    serialized = json.dumps(report, ensure_ascii=False)
    assert "Hugo Ekitiké" not in serialized
    assert "Achilles Tendon Injury" not in serialized
    assert report["guardrails"]["player_names_exported"] is False
    assert report["guardrails"]["free_text_injury_descriptions_exported"] is False


def test_bad_snapshot_count_is_rejected():
    timeline, availability = _sources()
    broken = copy.deepcopy(timeline)
    broken["snapshots"].pop()
    with pytest.raises(Layer8ImpactContractError, match="five snapshots"):
        build_layer8_player_impact_readiness(broken, availability, generated_at_utc=NOW)


def test_invalid_null_injury_semantics_remain_a_blocker():
    timeline, availability = _sources()
    broken = copy.deepcopy(availability)
    broken["interpretation"]["null_injury_object_means_fit"] = True
    report = build_layer8_player_impact_readiness(timeline, broken, generated_at_utc=NOW)
    assert "null_injury_object_semantics_not_fail_closed" in report["readiness"]["blockers"]


def test_committed_report_is_reproducible():
    committed_path = ROOT / "data/verification/layer8_player_impact_readiness_2026-11-30.json"
    committed = json.loads(committed_path.read_text(encoding="utf-8"))
    rebuilt = build_layer8_player_impact_readiness(
        *_sources(), generated_at_utc=committed["generated_at_utc"]
    )
    assert committed == rebuilt


def test_non_utc_generation_time_is_rejected():
    timeline, availability = _sources()
    with pytest.raises(Layer8ImpactContractError, match="explicit UTC"):
        build_layer8_player_impact_readiness(timeline, availability, generated_at_utc="2026-11-30T20:00:00+03:00")
