"""Versioned CSV contracts for normalized football datasets."""

SCHEMA_VERSION = "12"

COMMON_PROVENANCE = (
    "source_id",
    "source_url",
    "retrieved_at_utc",
    "parser_version",
    "source_record_id",
    "record_hash",
)

SCHEMAS = {
    "competitions": ("competition_id", "name", "country", "competition_type", "gender", "age_group", "is_active", *COMMON_PROVENANCE),
    "seasons": ("season_id", "competition_id", "season_name", "start_date", "end_date", "is_current", *COMMON_PROVENANCE),
    "teams": ("team_id", "name", "country", "gender", "age_group", *COMMON_PROVENANCE),
    "team_aliases": ("team_id", "source_team_id", "alias", "competition_id", "season_id", *COMMON_PROVENANCE),
    "players": (
        "player_id", "team_id", "season_id", "player_name", "shirt_number",
        "position", "nationality", "date_of_birth", "roster_status", "status_detail",
        *COMMON_PROVENANCE,
    ),
    "team_home_venues": (
        "team_home_venue_id", "team_id", "season_id", "venue_id", "venue_name",
        "ground_type", "valid_from", "valid_to", "venue_verification_status",
        *COMMON_PROVENANCE,
    ),
    "availability": (
        "fixture_id", "team_id", "player_id", "player_name", "availability",
        "starting_xi", "goalkeeper", "importance", "reason",
        "source_id", "source_record_id", "source_url", "retrieved_at_utc",
        "record_hash", "parser_version",
    ),
    "fixtures": (
        "fixture_id", "competition_id", "season_id", "home_team_id", "away_team_id",
        "kickoff_date", "kickoff_time_local", "kickoff_timezone", "status", "venue",
        "venue_id", "venue_name", "venue_classification", "venue_owner_team_id",
        "is_neutral_venue", "venue_source_id", "venue_verification_status",
        "round", *COMMON_PROVENANCE,
    ),
    "results": ("fixture_id", "home_score", "away_score", "half_time_home_score", "half_time_away_score", "result_status", *COMMON_PROVENANCE),
    "standings": (
        "competition_id", "season_id", "team_id", "position", "played", "won", "drawn",
        "lost", "goals_for", "goals_against", "goal_difference", "points",
        "ranking_method", "is_official", *COMMON_PROVENANCE,
    ),
    "team_performance": (
        "competition_id", "season_id", "team_id",
        "matches_played", "wins", "draws", "losses", "goals_for", "goals_against",
        "goal_difference", "points",
        "home_matches_played", "home_wins", "home_draws", "home_losses",
        "home_goals_for", "home_goals_against",
        "away_matches_played", "away_wins", "away_draws", "away_losses",
        "away_goals_for", "away_goals_against",
        "clean_sheets", "failed_to_score", "average_goals_for", "average_goals_against",
        "form_last_5", "form_last_10", *COMMON_PROVENANCE,
    ),
    "match_statistics": ("fixture_id", "team_id", "statistic", "value", "unit", *COMMON_PROVENANCE),
    "source_observations": ("observation_id", "dataset", "entity_key", "field_name", "observed_value", "observed_at_utc", *COMMON_PROVENANCE),
    "fixture_field_provenance": (
        "fixture_id", "field_name", "field_value_hash", "source_id", "source_url",
        "source_record_id", "evidence_observation_id", "promotion_id", "authority_class",
        "verified_at_utc", "valid_from_utc", "valid_to_utc", "provenance_status",
        "record_hash",
    ),
    "collection_runs": ("run_id", "mode", "source_id", "competition_id", "dataset", "started_at_utc", "finished_at_utc", "status", "records_seen", "records_written", "error_summary"),
    # Provider-native compatibility export; collected fields are also flattened into shared source_observations.
    "provider_match_observations": (
        "source_id", "league_id", "league_name", "league_shortcut", "league_season",
        "match_id", "kickoff_utc", "match_finished_flag",
        "team1_id", "team1_name", "team2_id", "team2_name",
        "match_results_json", "result_type_ids_json", "result_type_catalogue_json", "last_update_utc",
        "result_verification_status", "source_url", "retrieved_at_utc",
        "parser_version", "source_record_id", "record_hash",
    ),
    # Derived identity-membership decisions are separate from immutable provider observations.
    "provider_roster_audits": (
        "source_id", "league_shortcut", "league_season", "match_id",
        "team1_id", "team1_name", "team2_id", "team2_name",
        "roster_status", "roster_issues_json", "reference_id", "reference_url",
        "source_url", "retrieved_at_utc", "parser_version", "source_record_id", "record_hash",
    ),
    # Fixture-specific identity outcomes are separate from broad roster membership
    # and immutable provider-native observations.
    "provider_fixture_identity_audits": (
        "source_id", "league_shortcut", "league_season", "match_id",
        "provider_team1_name", "provider_team2_name", "roster_status",
        "fixture_identity_status", "fixture_identity_reason",
        "fixture_identity_reference", "source_url", "retrieved_at_utc",
        "parser_version", "source_record_id", "record_hash",
    ),
    # CC0 reference-only fixture candidates are kept separate from provider rows.
    "model_feature_fixture_additions": (
        "source_id", "competition_id", "season_id", "source_record_id",
        "source_line", "home_team", "away_team", "kickoff_date",
        "kickoff_time_local", "kickoff_timezone", "kickoff_utc",
        "kickoff_precision", "fixture_identity_status", "source_license",
        "source_url", "source_blob_sha", "retrieved_at_utc",
        "parser_version", "record_hash",
    ),
    # Corrected features are stored separately; raw observations remain immutable.
    "model_feature_match_observations": (
        "source_id", "league_shortcut", "league_season", "match_id",
        "home_team", "away_team", "kickoff_utc", "model_feature_kickoff_utc", "raw_status",
        "raw_match_is_finished", "raw_full_time_score_json",
        "raw_half_time_score_json", "raw_result_quality_flags_json",
        "fixture_identity_status", "model_feature_status",
        "model_feature_score_json", "model_feature_half_time_score_json",
        "model_feature_correction_json", "model_feature_quality_flags_json",
        "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    ),
    # AI-proposed completion candidates are an append-only audit overlay. Raw
    # provider observations and canonical fixtures/results are never rewritten;
    # a separate, owner-approved promotion step is required to use a candidate.
    "completion_candidates": (
        "candidate_id", "dataset", "entity_key", "field_name",
        "current_state", "current_value", "proposed_value",
        "source_url", "retrieved_at_utc", "quoted_evidence", "evidence_sha256",
        "timezone_source",
        "model_id", "prompt_sha256", "response_sha256", "confidence",
        "validator_outcome", "validator_reason", "reviewer_status",
        "created_at_utc", "evidence_id", "record_hash",
    ),
    # Direct ChatGPT submissions are evidence-first. A canonical row is written
    # only when this registry records a VERIFIED observation for it.
    "data_evidence": (
        "evidence_id", "batch_id", "dataset", "entity_key", "field_name",
        "observed_value", "source_name", "source_url", "source_publication_date",
        "retrieved_at_utc", "observed_at_utc", "quoted_evidence", "evidence_sha256",
        "classification", "confidence", "prediction_cutoff_utc", "created_at_utc",
        "record_hash",
    ),
    "chatgpt_data_batches": (
        "batch_id", "submitted_at_utc", "payload_sha256", "status",
        "records_total", "records_inserted", "records_updated", "records_unchanged",
        "records_provisional", "records_conflicted", "records_rejected",
        "result_json", "record_hash",
    ),
    "chatgpt_data_audit": (
        "audit_id", "batch_id", "event", "dataset", "entity_key", "field_name",
        "outcome", "reason", "record_hash_before", "record_hash_after",
        "evidence_id", "created_at_utc", "record_hash",
    ),
}
