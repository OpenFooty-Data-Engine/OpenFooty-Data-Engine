import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "diagnostics" / "model_feature_readiness_review_2026-11-30.json"
CATALOGUE = ROOT / "diagnostics" / "competition_season_scope_catalogue_2026-11-30.json"
WEIGHTS = ROOT / "config" / "model_feature_weights.json"
LAYER6 = ROOT / "data" / "verification" / "layer6_standings_validation_update_2026-11-29.json"
LAYER6_RAW = ROOT / "data" / "verification" / "layer6_provider_standings_raw_manifest_2026-11-30.json"
LAYER6_RULES = ROOT / "data" / "verification" / "layer6_official_rules_adjudication_2026-11-30.json"
LAYER6_PRIMERA = ROOT / "data" / "verification" / "layer6_rfef_primera_rule_extract_2026-12-01.json"
LAYER7 = ROOT / "data" / "verification" / "datasportsapi_official_statistics_consolidated_2026-11-28.json"
LAYER7_RAW = ROOT / "data" / "verification" / "layer7_full_metric_raw_lineage_2026-11-30.json"
LAYER8 = ROOT / "data" / "verification" / "layer8_prematch_availability_aggregate_2026-11-29.json"
LAYER8_TIMELINE = ROOT / "data" / "verification" / "layer8_availability_timeline_2026-11-30.json"
IDENTITY = ROOT / "data" / "identity" / "openfootball_seed_2026-11-29" / "identity_registry.v1.snapshot.json"
IDENTITY_DECISIONS = ROOT / "data" / "identity" / "openfootball_seed_2026-11-29" / "official_club_profile_decisions.v1.json"
TACTICAL = ROOT / "data" / "verification" / "tactical_compatibility_validation_2026-11-27.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_readiness_review_preserves_original_model_weights_and_history_policy():
    report = read(REPORT)
    weights = read(WEIGHTS)
    model = report["model_contract"]

    assert model["model_weights_percent"] == weights["model_weights"]
    assert model["tactical_subweights_percent"] == weights["tactical_subweights"]
    assert model["history_window_matches"] == weights["history_window"] == 10
    assert model["latest_five_weight"] == weights["latest_five_weight"] == 0.6
    assert model["preceding_five_weight"] == weights["preceding_five_weight"] == 0.4
    assert model["weight_config_policy"] == weights["policy"]


def test_readiness_review_reconciles_layer6_layer7_and_layer8_evidence():
    report = read(REPORT)
    layer6 = read(LAYER6)
    layer6_raw = read(LAYER6_RAW)
    layer6_rules = read(LAYER6_RULES)
    layer6_primera = read(LAYER6_PRIMERA)
    layer7 = read(LAYER7)
    layer7_raw = read(LAYER7_RAW)
    layer8 = read(LAYER8)
    layer8_timeline = read(LAYER8_TIMELINE)
    identity = read(IDENTITY)
    identity_decisions = read(IDENTITY_DECISIONS)

    assert report["layer6_evidence"]["status"] == layer6["decision"]["layer6_status"]
    assert report["layer6_evidence"]["same_date_official"]["rows"] == layer6["comparison_sets"][0]["rows"]
    assert report["layer7_evidence"]["completed_fixtures"] == layer7["scope"]["total_fixtures"]
    assert report["layer7_evidence"]["competitions"] == layer7["scope"]["unique_competitions"]
    assert report["layer7_evidence"]["comparison_records"]["total"] == layer7["totals"]["comparison_records"]
    assert report["layer7_evidence"]["comparison_records"]["conflicting"] == layer7["totals"]["conflicting_records"]
    assert report["layer7_evidence"]["scalar_values"]["conflicting"] == layer7["totals"]["conflicting_scalar_values"]
    assert report["layer8_evidence"]["datasportsapi"]["squad_player_records"] == layer8["totals"]["squad_player_records"]
    assert report["layer8_evidence"]["datasportsapi"]["players_with_injury_object"] == layer8["totals"]["players_with_injury_object"]
    assert report["layer8_evidence"]["datasportsapi"]["players_without_injury_object"] == layer8["totals"]["players_without_injury_object"]
    assert report["layer6_evidence"]["raw_lineage"]["snapshot_count"] == layer6_raw["summary"]["snapshot_count"] == 13
    assert report["layer6_evidence"]["raw_lineage"]["standing_rows"] == layer6_raw["summary"]["total_standing_rows"] == 282
    assert report["layer6_evidence"]["raw_lineage"]["all_hashes_verified"] is True
    assert report["layer7_evidence"]["raw_lineage"]["comparison_records"] == layer7_raw["summary"]["comparison_records"] == 75
    assert report["layer7_evidence"]["raw_lineage"]["metric_link_rows"] == layer7_raw["summary"]["metric_link_rows"] == 73
    assert report["layer7_evidence"]["raw_lineage"]["unique_raw_item_links"] == 51
    assert report["layer7_evidence"]["raw_lineage"]["ambiguous_raw_item_links"] == 22
    assert report["layer7_evidence"]["raw_lineage"]["comparison_records_without_metric_detail"] == 0
    assert report["layer8_evidence"]["fpl"]["archived_snapshots"] == layer8_timeline["summary"]["snapshot_count"] == 5
    assert report["layer8_evidence"]["fpl"]["player_records"] == layer8_timeline["summary"]["latest_player_count"] == 675
    assert report["layer8_evidence"]["fpl"]["missing_news_timestamps"] == 275
    assert report["team_identity_evidence"]["canonical_teams"] == len(identity["canonical_teams"]) == 156
    assert report["team_identity_evidence"]["evidence_reviewed_teams"] == 63
    assert sum(
        row["identity_status"] == "evidence_reviewed" for row in identity["canonical_teams"]
    ) == 138
    assert sum(
        row["identity_status"] == "source_seeded_unreviewed" for row in identity["canonical_teams"]
    ) == 18
    assert report["team_identity_evidence"]["source_seeded_unreviewed_teams"] == 93
    assert report["team_identity_evidence"]["source_links"] == 219
    assert report["team_identity_evidence"]["approved_source_links"] == 126
    assert report["team_identity_evidence"]["accepted_aliases"] == 63
    assert report["team_identity_evidence"]["missing_official_profile_references"] == 34
    assert identity_decisions["summary"]["candidates_reviewed"] == 138
    assert identity_decisions["summary"]["openfootball_source_links_approved"] == 138
    assert identity_decisions["summary"]["official_profile_source_links_approved"] == 138
    assert identity_decisions["summary"]["provider_api_links_approved"] == 0


    rule_evidence = report["layer6_evidence"]["official_rules_adjudication"]
    assert rule_evidence["competition_snapshots"] == layer6_rules["summary"]["competition_snapshots"] == 13
    assert rule_evidence["verified_current_rule_scopes"] == layer6_rules["summary"]["verified_current_rule_scopes"] == 4
    assert rule_evidence["partial_or_final_only_current_rule_scopes"] == layer6_rules["summary"]["partial_or_final_only_current_rule_scopes"] == 3
    assert rule_evidence["canonical_rule_eligible"] == layer6_rules["summary"]["canonical_rule_eligible"] == 0
    assert rule_evidence["official_scope_not_extracted"] == layer6_rules["summary"]["official_scope_not_extracted"] == 0
    assert layer6_primera["articles"]["6"]["grouping"] == "SINGLE_GROUP"
    assert layer6_primera["articles"]["10"]["classification_scope"] == "FINAL_COMPETITION_CLASSIFICATION"
    assert rule_evidence["upstream_publisher_known"] is False
    assert rule_evidence["official_publisher_as_of_known"] is False
    assert {row["competition"] for row in rule_evidence["competition_rule_statuses"]} == {
        row["competition"] for row in layer6_rules["competitions"]
    }

    assert report["layer6_evidence"]["lineage_asof_register"]["snapshot_count"] == 13
    assert report["layer6_evidence"]["lineage_asof_register"]["standing_rows"] == 282
    assert report["layer6_evidence"]["lineage_asof_register"]["upstream_lineage_unresolved"] == 13
    assert report["layer7_evidence"]["semantic_registry"]["metric_family_count"] == 17
    assert report["layer7_evidence"]["semantic_registry"]["raw_metric_link_rows"] == 73
    assert report["layer7_evidence"]["semantic_registry"]["ambiguous_raw_item_links"] == 22
    assert report["layer7_evidence"]["semantic_registry"]["semantic_equivalence_approved"] == 0
    assert report["layer8_evidence"]["player_impact_contract"]["timeline_snapshots"] == 5
    assert report["layer8_evidence"]["player_impact_contract"]["latest_missing_news_timestamps"] == 275
    assert report["layer8_evidence"]["player_impact_contract"]["player_impact_validated"] is False


def test_tactical_compatibility_and_player_impact_remain_fail_closed():
    report = read(REPORT)
    tactical = read(TACTICAL)
    compatibility = report["tactical_compatibility_evidence"]

    assert compatibility["decision"] == tactical["decision"]
    assert compatibility["training_matches"] == tactical["candidate_formula_v1"]["training_matches"]
    assert compatibility["holdout_matches"] == tactical["candidate_formula_v1"]["holdout_matches"]
    assert compatibility["compatibility_score_generated"] is False
    assert compatibility["tactical_compatibility_component_activated"] is False
    assert report["feature_components"]["player_availability"]["status"] == "OBSERVATIONS_ONLY_IMPACT_NOT_VALIDATED"
    assert report["layer8_evidence"]["fpl"]["player_records"] == 675
    assert report["layer8_evidence"]["fpl"]["missing_news_timestamps"] == 275
    assert report["layer8_evidence"]["fpl"]["latest_adjacent_comparison"]["status_changes"] == 25


def test_model_readiness_remains_disabled_and_no_weights_or_values_are_changed():
    report = read(REPORT)
    controls = report["controls"]
    unified = report["unified_feature_record_readiness"]

    assert report["decision"] == "NOT_PREDICTION_READY; KEEP_WEIGHTED_SCORING_TRAINING_AND_PREDICTION_DISABLED"
    assert controls["original_model_weights_unchanged"] is True
    assert controls["missing_values_imputed"] is False
    assert controls["missing_component_weights_renormalized"] is False
    assert controls["training_enabled"] is False
    assert controls["prediction_enabled"] is False
    assert controls["production_feature_activation"] is False
    assert unified["weighted_scoring_implemented"] is False
    assert unified["prediction_ready"] is False
    assert unified["prediction_score"] is None
    assert unified["prediction_probabilities"] is None


def test_competition_catalogue_pins_official_rule_report_and_readiness_report():
    catalogue = read(CATALOGUE)
    rules_bytes = LAYER6_RULES.read_bytes()
    readiness_bytes = REPORT.read_bytes()

    def git_blob_sha(payload):
        header = f"blob {len(payload)}\0".encode("utf-8")
        return hashlib.sha1(header + payload).hexdigest()

    assert catalogue["source_files"]["layer6_official_rules_adjudication"]["git_blob_sha1"] == git_blob_sha(rules_bytes)
    assert catalogue["source_files"]["model_readiness"]["git_blob_sha1"] == git_blob_sha(readiness_bytes)
    rule_summary = catalogue["layer6_official_rules_adjudication"]
    assert rule_summary["verified_current_rule_scopes"] == 4
    assert rule_summary["partial_or_final_only_current_rule_scopes"] == 3
    assert rule_summary["canonical_rule_eligible"] == 0
    assert rule_summary["scope"] == "GLOBAL_ADJUDICATION_NOT_JOINED_TO_CANONICAL_ENGINE_COMPETITION_SEASON_ROWS"
    assert catalogue["feature_evidence_scope"] == "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED"
