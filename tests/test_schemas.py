from openfooty.schemas import SCHEMA_VERSION, SCHEMAS


def test_all_datasets_have_unique_columns():
    assert SCHEMA_VERSION == "1"
    assert SCHEMAS
    for columns in SCHEMAS.values():
        assert len(columns) == len(set(columns))
