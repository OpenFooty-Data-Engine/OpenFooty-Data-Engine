from openfooty.csv_store import CsvStore
from openfooty.schemas import SCHEMAS


def test_write_read_round_trip_and_stable_header(tmp_path):
    store = CsvStore(tmp_path)
    written = store.write("competitions", [{"competition_id": "eng-pl", "name": "Premier League"}])
    assert written == 1
    rows = store.read("competitions")
    assert rows[0]["competition_id"] == "eng-pl"
    assert rows[0]["name"] == "Premier League"
    assert list(rows[0]) == list(SCHEMAS["competitions"])


def test_write_deduplicates_identical_records(tmp_path):
    store = CsvStore(tmp_path)
    row = {"competition_id": "eng-pl", "name": "Premier League"}
    assert store.write("competitions", [row, row]) == 1
    assert len(store.read("competitions")) == 1


def test_unknown_dataset_rejected(tmp_path):
    store = CsvStore(tmp_path)
    try:
        store.write("unknown", [])
    except ValueError as error:
        assert "Unknown dataset" in str(error)
    else:
        raise AssertionError("Unknown dataset should be rejected")


def test_upsert_requires_natural_key(tmp_path):
    store = CsvStore(tmp_path)
    try:
        store.upsert("teams", [{"name": "Arsenal"}], ("team_id",))
    except ValueError as error:
        assert "Missing natural key" in str(error)
    else:
        raise AssertionError("Missing key should be rejected")
