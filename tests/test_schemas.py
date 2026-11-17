from openfooty.schemas import SCHEMAS, SCHEMA_VERSION


def test_all_datasets_have_unique_columns():
    assert SCHEMA_VERSION == "1"
    assert SCHEMAS
    for columns in SCHEMAS.values():
        assert len(columns) == len(set(columns))
