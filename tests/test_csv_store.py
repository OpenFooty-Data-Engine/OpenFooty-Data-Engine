import csv

import pytest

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


def test_legacy_fixtures_header_is_widened_with_empty_venue_columns(tmp_path):
    """A snapshot produced before the venue columns existed stays readable.

    The canonical artifact of 2026-12-19 wrote 17 fixture columns. Refusing it
    deadlocked collection, because each run seeds itself from the previous
    snapshot. Widening is lossless: the venue columns become empty, which is
    the unknown state completion work exists to fill.
    """
    store = CsvStore(tmp_path)
    dataset = "fixtures"
    venue_columns = {
        "venue_id", "venue_name", "venue_classification", "venue_owner_team_id",
        "is_neutral_venue", "venue_source_id", "venue_verification_status",
    }
    legacy_columns = [column for column in SCHEMAS[dataset] if column not in venue_columns]
    legacy_row = {column: "" for column in legacy_columns}
    legacy_row.update({
        "fixture_id": "openfootball:2026-27/it.2:1",
        "competition_id": "it-serie-a",
        "season_id": "it-serie-a:2026-27",
        "kickoff_date": "2026-08-22",
        "status": "scheduled",
    })
    old_hash = CsvStore.record_hash(
        legacy_row, tuple(column for column in legacy_columns if column != "record_hash")
    )
    legacy_row["record_hash"] = old_hash
    with store.path_for(dataset).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=legacy_columns)
        writer.writeheader()
        writer.writerow(legacy_row)

    migrated = store.read(dataset)

    assert len(migrated) == 1
    assert migrated[0]["fixture_id"] == "openfootball:2026-27/it.2:1"
    assert migrated[0]["competition_id"] == "it-serie-a"
    assert migrated[0]["kickoff_date"] == "2026-08-22"
    for column in venue_columns:
        assert migrated[0][column] == ""
    assert migrated[0]["record_hash"] != old_hash
    assert list(migrated[0]) == list(SCHEMAS[dataset])
    assert list(store.read(dataset)[0]) == list(SCHEMAS[dataset])


def test_unrecognised_fixtures_header_is_still_refused(tmp_path):
    store = CsvStore(tmp_path)
    columns = [column for column in SCHEMAS["fixtures"] if column != "venue_id"]
    with store.path_for("fixtures").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow({column: "" for column in columns})

    with pytest.raises(ValueError, match="Invalid header"):
        store.read("fixtures")


def test_availability_round_trips_with_evidence_and_player_context(tmp_path):
    store = CsvStore(tmp_path)
    row = {
        "fixture_id": "fixture-1",
        "team_id": "team-1",
        "player_id": "player-1",
        "player_name": "Mikel Merino",
        "availability": "unavailable",
        "starting_xi": "false",
        "goalkeeper": "false",
        "importance": "75",
        "reason": "knee injury",
        "source_id": "premierleague",
        "source_record_id": "player-1",
        "source_url": "https://www.premierleague.com/players/1",
        "retrieved_at_utc": "2026-12-19T12:00:00Z",
        "parser_version": "test-v1",
    }
    assert store.write("availability", [row]) == 1
    saved = store.read("availability")[0]
    assert saved["player_name"] == "Mikel Merino"
    assert saved["availability"] == "unavailable"
    assert saved["importance"] == "75"
    assert len(saved["record_hash"]) == 64
    assert list(saved) == list(SCHEMAS["availability"])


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



def test_multi_dataset_transaction_commits_all_replacements(tmp_path):
    store = CsvStore(tmp_path)
    counts = store.write_many_atomic({
        "competitions": [{"competition_id": "eng-pl", "name": "Premier League"}],
        "seasons": [{"season_id": "eng-pl:2026-27", "competition_id": "eng-pl"}],
    })
    assert counts == {"competitions": 1, "seasons": 1}
    assert store.read("competitions")[0]["name"] == "Premier League"
    assert store.read("seasons")[0]["season_id"] == "eng-pl:2026-27"
    assert not list((tmp_path / ".transactions").glob("*"))


def test_multi_dataset_transaction_rolls_back_on_replacement_error(tmp_path, monkeypatch):
    store = CsvStore(tmp_path)
    store.write("competitions", [{"competition_id": "eng-pl", "name": "Old name"}])
    store.write("seasons", [{"season_id": "eng-pl:2026-27", "competition_id": "eng-pl"}])
    original_replace = __import__("os").replace
    staged_replacements = 0

    def fail_second_staged_replace(source, target):
        nonlocal staged_replacements
        if __import__("pathlib").Path(source).parent.name == "staged":
            staged_replacements += 1
            if staged_replacements == 2:
                raise OSError("simulated disk failure")
        return original_replace(source, target)

    monkeypatch.setattr("openfooty.csv_store.os.replace", fail_second_staged_replace)
    try:
        store.write_many_atomic({
            "competitions": [{"competition_id": "eng-pl", "name": "New name"}],
            "seasons": [{"season_id": "eng-pl:2026-27", "competition_id": "eng-pl", "name": "new"}],
        })
    except OSError as error:
        assert "simulated disk failure" in str(error)
    else:
        raise AssertionError("Injected replacement failure should abort transaction")

    assert store.read("competitions")[0]["name"] == "Old name"
    assert store.read("seasons")[0].get("name", "") == ""
    assert not list((tmp_path / ".transactions").glob("*"))


def test_store_open_recovers_interrupted_multi_dataset_transaction(tmp_path, monkeypatch):
    store = CsvStore(tmp_path)
    store.write("competitions", [{"competition_id": "eng-pl", "name": "Old name"}])
    store.write("seasons", [{"season_id": "eng-pl:2026-27", "competition_id": "eng-pl"}])
    original_replace = __import__("os").replace
    staged_replacements = 0

    def simulate_process_exit(source, target):
        nonlocal staged_replacements
        if __import__("pathlib").Path(source).parent.name == "staged":
            staged_replacements += 1
            if staged_replacements == 2:
                raise SystemExit("simulated process termination")
        return original_replace(source, target)

    monkeypatch.setattr("openfooty.csv_store.os.replace", simulate_process_exit)
    try:
        store.write_many_atomic({
            "competitions": [{"competition_id": "eng-pl", "name": "New name"}],
            "seasons": [{"season_id": "eng-pl:2026-27", "competition_id": "eng-pl", "name": "new"}],
        })
    except SystemExit:
        pass
    else:
        raise AssertionError("Injected process exit should interrupt transaction")

    monkeypatch.setattr("openfooty.csv_store.os.replace", original_replace)
    recovered = CsvStore(tmp_path)
    assert recovered.read("competitions")[0]["name"] == "Old name"
    assert recovered.read("seasons")[0].get("name", "") == ""
    assert not list((tmp_path / ".transactions").glob("*"))

def test_read_migrates_legacy_model_feature_schema_v5_to_v6(tmp_path):
    store = CsvStore(tmp_path)
    dataset = "model_feature_match_observations"
    legacy_columns = [
        column for column in SCHEMAS[dataset]
        if column != "model_feature_kickoff_utc"
    ]
    legacy_row = {column: "" for column in legacy_columns}
    legacy_row.update({
        "source_id": "openligadb",
        "league_shortcut": "la1",
        "league_season": "2026/2027",
        "match_id": "85470",
        "kickoff_utc": "2026-11-29T14:30:00Z",
    })
    old_hash = CsvStore.record_hash(
        legacy_row,
        tuple(column for column in legacy_columns if column != "record_hash"),
    )
    legacy_row["record_hash"] = old_hash
    with store.path_for(dataset).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=legacy_columns)
        writer.writeheader()
        writer.writerow(legacy_row)

    migrated = store.read(dataset)

    assert len(migrated) == 1
    assert migrated[0]["source_id"] == "openligadb"
    assert migrated[0]["match_id"] == "85470"
    assert migrated[0]["kickoff_utc"] == "2026-11-29T14:30:00Z"
    assert migrated[0]["model_feature_kickoff_utc"] == ""
    assert migrated[0]["record_hash"] != old_hash
    assert list(migrated[0]) == list(SCHEMAS[dataset])
