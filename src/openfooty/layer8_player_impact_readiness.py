"""Build a fail-closed Layer 8 player-impact readiness contract from retained offline audits."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping


class Layer8ImpactContractError(ValueError):
    """Retained Layer 8 evidence does not satisfy the aggregate contract."""


def _utc(value: object) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0


def build_layer8_player_impact_readiness(
    timeline: Mapping[str, Any],
    availability: Mapping[str, Any],
    *,
    generated_at_utc: str,
) -> dict[str, Any]:
    """Summarize current evidence and explicitly block unvalidated player-impact scoring."""
    if not _utc(generated_at_utc):
        raise Layer8ImpactContractError("generated_at_utc must be an explicit UTC timestamp")
    snapshots = timeline.get("snapshots")
    adjacent = timeline.get("adjacent_comparisons")
    if not isinstance(snapshots, list) or not isinstance(adjacent, list):
        raise Layer8ImpactContractError("timeline snapshots and adjacent comparisons are required")
    if len(snapshots) != 5 or len(adjacent) != 4:
        raise Layer8ImpactContractError("current retained timeline contract expects five snapshots and four adjacent comparisons")
    totals = availability.get("totals") or {}
    interpretation = availability.get("interpretation") or {}
    if totals.get("squad_player_records") != 118:
        raise Layer8ImpactContractError("retained four-fixture squad record total does not match expected audit")
    if totals.get("players_with_injury_object") + totals.get("players_without_injury_object") != totals.get("squad_player_records"):
        raise Layer8ImpactContractError("injury-object and null-object counts do not reconcile")

    timeline_summary = timeline.get("summary") or {}
    latest = snapshots[-1]
    adjacent_totals = {
        key: sum(int(row.get(key) or 0) for row in adjacent)
        for key in (
            "status_changed_players",
            "chance_this_round_changed_players",
            "chance_next_round_changed_players",
            "news_timestamp_changed_players",
            "minutes_changed_players",
            "starts_changed_players",
            "team_id_changed_players",
            "element_type_changed_players",
            "added_players",
            "removed_players",
        )
    }
    official = availability.get("official_comparison") or {}
    aberdeen = official.get("aberdeen") or {}
    liverpool = official.get("liverpool") or {}
    napoli = official.get("napoli") or {}
    wolves = official.get("wolves") or {}
    missing_news = int(latest.get("missing_news_timestamp_count") or 0)
    future_news = int(latest.get("future_news_timestamp_count") or 0)
    missing_minutes = int(latest.get("missing_minutes_count") or 0)
    missing_starts = int(latest.get("missing_starts_count") or 0)

    blockers = [
        "player_role_and_team_tactical_role_importance_not_validated",
        "minutes_and_starts_are_historical_participation_not_player_quality",
        "player_to_team_outcome_impact_not_validated_prospectively",
        "replacement_adjusted_impact_not_validated",
        "official_starting_xi_and_role_evidence_not_available_in_retained_timeline",
        "provider_upstream_independence_not_established",
        "suspension_completeness_not_verified",
    ]
    if missing_news:
        blockers.append("missing_news_timestamps_prevent_complete_pre_kickoff_freshness_assessment")
    if future_news:
        blockers.append("future_news_timestamps_require_quarantine")
    if interpretation.get("null_injury_object_means_fit") is not False:
        blockers.append("null_injury_object_semantics_not_fail_closed")

    return {
        "schema_version": 1,
        "contract_id": "layer8-player-impact-readiness-contract-2026-11-30",
        "generated_at_utc": generated_at_utc,
        "sources": {
            "availability_timeline": "data/verification/layer8_availability_timeline_2026-11-30.json",
            "datasportsapi_availability_aggregate": "data/verification/layer8_prematch_availability_aggregate_2026-11-29.json",
        },
        "retained_evidence": {
            "timeline_snapshot_count": len(snapshots),
            "unique_player_count": timeline_summary.get("unique_player_count"),
            "player_record_count": timeline_summary.get("player_record_count"),
            "latest_team_count": timeline_summary.get("latest_team_count"),
            "latest_player_count": timeline_summary.get("latest_player_count"),
            "latest_missing_news_timestamp_count": missing_news,
            "latest_future_news_timestamp_count": future_news,
            "latest_missing_minutes_count": missing_minutes,
            "latest_missing_starts_count": missing_starts,
            "adjacent_change_totals": adjacent_totals,
            "datasportsapi_team_audits": totals.get("teams"),
            "datasportsapi_fixture_audits": totals.get("fixtures"),
            "datasportsapi_squad_player_records": totals.get("squad_player_records"),
            "datasportsapi_players_with_injury_object": totals.get("players_with_injury_object"),
            "datasportsapi_players_without_injury_object": totals.get("players_without_injury_object"),
            "datasportsapi_suspension_entries": totals.get("suspension_entries"),
            "missing_chance_value_count": None,
            "missing_chance_value_status": "NOT_REPORTED_AS_A_COUNT_IN_RETAINED_TIMELINE",
        },
        "official_comparison": {
            "aberdeen_positive_injury_records_correlated": official.get("aberdeen_positive_injury_records_correlated", aberdeen.get("positive_records_correlated")),
            "aberdeen_positive_injury_records_not_assessed": official.get("aberdeen_positive_injury_records_not_assessed", aberdeen.get("positive_records_not_assessed")),
            "liverpool_positive_injury_records_reviewed": official.get("liverpool_positive_injury_records_reviewed", liverpool.get("positive_records_reviewed")),
            "liverpool_provider_status_counts": official.get("liverpool_provider_status_counts", liverpool.get("provider_status_counts")),
            "liverpool_official_assessment_counts": official.get("liverpool_official_assessment_counts", liverpool.get("official_assessment_counts")),
            "napoli_official_callup_names_matched": official.get("napoli_official_callup_names_matched", napoli.get("official_callup_names_matched")),
            "napoli_injury_objects_absent_from_callup": official.get("napoli_injury_objects_absent_from_callup", napoli.get("injury_object_players_absent_from_callup")),
            "napoli_null_injury_objects_in_callup": official.get("napoli_null_injury_objects_in_callup", napoli.get("null_injury_object_players_in_callup")),
            "napoli_null_injury_objects_absent_from_callup": official.get("napoli_null_injury_objects_absent_from_callup", napoli.get("null_injury_object_players_absent_from_callup")),
            "wolves_positive_injury_records_correlated": official.get("wolves_positive_injury_records_correlated", wolves.get("positive_records_correlated")),
            "wolves_null_injury_records_contradicted_by_official_update": official.get("wolves_null_injury_records_contradicted_by_official_update", wolves.get("null_injury_records_contradicted_by_official_update")),
            "wolves_other_null_records_not_assessed": official.get("wolves_other_null_records_not_assessed", wolves.get("other_null_records_not_assessed")),
        },
        "impact_methodology_contract": {
            "availability_status": {
                "provider_status_is_preserved_as_raw_code": True,
                "null_injury_object_means_unknown": True,
                "absence_from_callup_proves_injury": False,
                "matchday_callup_confirms_starting_xi": False,
                "provider_expected_return_is_confirmed_return_date": False,
                "official_pre_kickoff_timestamp_required": True,
            },
            "role_and_importance": {
                "provider_position_code_changes_observed": adjacent_totals["element_type_changed_players"],
                "provider_team_id_changes_observed": adjacent_totals["team_id_changed_players"],
                "position_code_mapping_to_official_role_approved": False,
                "tactical_role_evidence_available": False,
                "minutes_and_starts_are_participation_context_only": True,
                "importance_score_validated": False,
            },
            "team_impact": {
                "with_without_player_outcome_comparison_validated": False,
                "replacement_quality_adjustment_validated": False,
                "opponent_and_venue_context_adjustment_validated": False,
                "prospective_multi_round_evaluation_completed": False,
                "player_to_team_impact_score_generated": False,
            },
            "history_contract": {
                "matches_per_team_window": 10,
                "most_recent_five_weight_percent": 60,
                "preceding_five_weight_percent": 40,
                "player_specific_weights_added": False,
            },
        },
        "model_contract": {
            "player_availability_weight_percent": 5,
            "feature_activated": False,
            "model_weights_changed": False,
            "score_generated": False,
            "training_enabled": False,
            "prediction_enabled": False,
        },
        "readiness": {
            "status": "PARTIAL",
            "player_impact_validated": False,
            "feature_ready": False,
            "blockers": blockers,
        },
        "guardrails": {
            "natural_collection_performed": False,
            "provider_requests_performed": 0,
            "player_names_exported": False,
            "free_text_injury_descriptions_exported": False,
            "missing_values_imputed": False,
            "null_injury_objects_marked_fit": False,
            "absence_from_callup_marked_injured": False,
            "model_weights_changed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--availability", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    timeline = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
    availability = json.loads(Path(args.availability).read_text(encoding="utf-8"))
    report = build_layer8_player_impact_readiness(
        timeline, availability, generated_at_utc=args.generated_at_utc
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["readiness"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
