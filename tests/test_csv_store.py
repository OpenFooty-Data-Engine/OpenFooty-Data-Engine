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


def test_append_preserves_previous_observations(tmp_path):
    store = CsvStore(tmp_path)
    first = {"observation_id": "obs-1", "dataset": "fixtures", "entity_key": "fixture-1"}
    second = {"observation_id": "obs-2", "dataset": "fixtures", "entity_key": "fixture-1"}
    assert store.append("source_observations", [first]) == 1
    assert store.append("source_observations", [second]) == 2
    assert len(store.read("source_observations")) == 2


def test_upsert_recalculates_record_hash_after_update(tmp_path):
    store = CsvStore(tmp_path)
    store.upsert("teams", [{"team_id": "ars", "name": "Arsenal"}], ("team_id",))
    before = store.read("teams")[0]["record_hash"]
    store.upsert("teams", [{"team_id": "ars", "name": "Arsenal FC"}], ("team_id",))
    after = store.read("teams")[0]["record_hash"]
    assert before != after
    assert store.read("teams")[0]["name"] == "Arsenal FC"
