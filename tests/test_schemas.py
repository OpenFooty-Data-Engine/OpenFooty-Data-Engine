from openfooty.schemas import SCHEMA_VERSION, SCHEMAS


def test_all_datasets_have_unique_columns():
    assert SCHEMA_VERSION == "13"
    assert SCHEMAS
    for columns in SCHEMAS.values():
        assert len(columns) == len(set(columns))


def test_completion_candidates_are_an_append_only_overlay():
    columns = SCHEMAS["completion_candidates"]
    assert "validator_outcome" in columns
    assert "proposed_value" in columns
    assert "quoted_evidence" in columns
    assert "completion_candidates" not in ("fixtures", "results")
    # The overlay must not become a canonical fixture/result writer input.
    assert "fixture_id" not in columns
    assert "home_score" not in columns


def test_availability_is_a_canonical_dataset_with_evidence_columns():
    columns = SCHEMAS["availability"]
    for name in (
        "fixture_id", "team_id", "player_id", "player_name", "availability",
        "starting_xi", "goalkeeper", "importance", "reason",
        "source_id", "source_url", "retrieved_at_utc", "record_hash",
    ):
        assert name in columns
    assert columns == (
        "fixture_id", "team_id", "player_id", "player_name", "availability",
        "starting_xi", "goalkeeper", "importance", "reason",
        "source_id", "source_record_id", "source_url", "retrieved_at_utc",
        "record_hash", "parser_version",
    )


def test_players_is_a_canonical_dataset_with_provenance():
    columns = SCHEMAS["players"]
    for name in (
        "player_id", "team_id", "season_id", "player_name", "shirt_number",
        "position", "nationality", "date_of_birth", "roster_status", "status_detail",
        "source_id", "source_url", "retrieved_at_utc", "record_hash",
    ):
        assert name in columns


def test_provider_observations_are_separate_from_canonical_results():
    assert "provider_match_observations" in SCHEMAS
    assert "match_results_json" in SCHEMAS["provider_match_observations"]
    assert "result_verification_status" in SCHEMAS["provider_match_observations"]
    assert "provider_match_observations" not in ("fixtures", "results")
    assert "model_feature_kickoff_utc" in SCHEMAS["model_feature_match_observations"]


def test_fixture_identity_and_reference_additions_are_separate_datasets():
    assert "provider_fixture_identity_audits" in SCHEMAS
    assert "fixture_identity_status" in SCHEMAS["provider_fixture_identity_audits"]
    assert "model_feature_fixture_additions" in SCHEMAS
    assert "kickoff_timezone" in SCHEMAS["model_feature_fixture_additions"]
    assert "kickoff_utc" in SCHEMAS["model_feature_fixture_additions"]


def test_roster_audits_are_a_separate_derived_dataset():
    assert "provider_roster_audits" in SCHEMAS
    assert "roster_status" in SCHEMAS["provider_roster_audits"]
    assert "reference_url" in SCHEMAS["provider_roster_audits"]
    assert "provider_roster_audits" not in ("fixtures", "results")
