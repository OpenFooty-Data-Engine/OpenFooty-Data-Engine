from openfooty.schemas import SCHEMA_VERSION, SCHEMAS


def test_all_datasets_have_unique_columns():
    assert SCHEMA_VERSION == "9"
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
