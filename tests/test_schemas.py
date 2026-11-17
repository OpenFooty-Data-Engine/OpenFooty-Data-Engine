from openfooty.schemas import SCHEMA_VERSION, SCHEMAS


def test_all_datasets_have_unique_columns():
    assert SCHEMA_VERSION == "3"
    assert SCHEMAS
    for columns in SCHEMAS.values():
        assert len(columns) == len(set(columns))


def test_provider_observations_are_separate_from_canonical_results():
    assert "provider_match_observations" in SCHEMAS
    assert "match_results_json" in SCHEMAS["provider_match_observations"]
    assert "result_verification_status" in SCHEMAS["provider_match_observations"]
    assert "provider_match_observations" not in ("fixtures", "results")
