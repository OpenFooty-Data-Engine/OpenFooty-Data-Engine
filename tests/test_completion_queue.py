from __future__ import annotations

import json

import pytest

from openfooty.completion_queue import build_completion_queue, write_completion_queue
from openfooty.csv_store import CsvStore


def _store(tmp_path) -> CsvStore:
    store = CsvStore(tmp_path)
    store.write("seasons", [{
        "season_id": "eng-pl:2026-27",
        "competition_id": "eng-pl",
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "home", "name": "Home FC"},
        {"team_id": "away", "name": "Away FC"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "",
        "status": "scheduled",
        "venue": "",
        "round": "1",
    }])
    store.write("results", [{
        "fixture_id": "f1",
        "home_score": "",
        "away_score": "",
        "half_time_home_score": "",
        "half_time_away_score": "",
        "result_status": "",
    }])
    store.write("source_observations", [
        {
            "observation_id": "o1", "dataset": "results", "entity_key": "m1",
            "field_name": "home_score", "observed_value": "2", "source_id": "srcA",
        },
        {
            "observation_id": "o2", "dataset": "results", "entity_key": "m1",
            "field_name": "home_score", "observed_value": "3", "source_id": "srcB",
        },
    ])
    return store


def _items(queue):
    return {
        (item["dataset"], item["entity_key"], item["field_name"]): item
        for item in queue["items"]
    }


def test_queue_classifies_missing_conflicting_and_local_inference_warnings(tmp_path):
    queue = build_completion_queue(_store(tmp_path), generated_at_utc="2026-12-13T00:00:00Z")
    items = _items(queue)

    timezone = items[("fixtures", "f1", "kickoff_timezone")]
    assert timezone["state"] == "MISSING"
    assert timezone["inference_warning"] == "TIMEZONE_NOT_INFERABLE_FROM_LOCAL_TIME"
    assert timezone["abstain_reason"] == ""

    result_status = items[("results", "f1", "result_status")]
    assert result_status["state"] == "MISSING"
    assert result_status["inference_warning"] == "RESULT_STATUS_NOT_INFERABLE_FROM_DATE"
    assert result_status["abstain_reason"] == ""

    conflict = items[("results", "m1", "home_score")]
    assert conflict["state"] == "CONFLICTING"
    assert conflict["observed_values"] == ["2", "3"]
    assert conflict["source_id"] == "srcA,srcB"


def test_prediction_critical_fields_are_investigated_before_optional_fields(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["kickoff_time_local"] = ""
    store.write("fixtures", fixtures)

    queue = build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z")
    fields = [item["field_name"] for item in queue["items"] if item["entity_key"] == "f1"]

    assert fields.index("kickoff_time_local") < fields.index("venue")


def test_missing_kickoff_precedes_conflicting_optional_field(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["kickoff_time_local"] = ""
    store.write("fixtures", fixtures)
    store.write("source_observations", [
        {
            "observation_id": "o1", "dataset": "fixtures", "entity_key": "f1",
            "field_name": "round", "observed_value": "2", "source_id": "srcA",
        },
        {
            "observation_id": "o2", "dataset": "fixtures", "entity_key": "f1",
            "field_name": "round", "observed_value": "3", "source_id": "srcB",
        },
    ])

    queue = build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z")
    fields = [item["field_name"] for item in queue["items"] if item["entity_key"] == "f1"]

    assert fields.index("kickoff_time_local") < fields.index("round")


def test_conflicting_field_is_not_also_queued_as_unverified(tmp_path):
    store = _store(tmp_path)
    store.write("source_observations", [
        {
            "observation_id": "o1", "dataset": "fixtures", "entity_key": "f1",
            "field_name": "status", "observed_value": "scheduled", "source_id": "srcA",
        },
        {
            "observation_id": "o2", "dataset": "fixtures", "entity_key": "f1",
            "field_name": "status", "observed_value": "postponed", "source_id": "srcB",
        },
    ])
    queue = build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z")
    status_items = [
        item for item in queue["items"]
        if (item["dataset"], item["entity_key"], item["field_name"]) == ("fixtures", "f1", "status")
    ]
    assert len(status_items) == 1
    assert status_items[0]["state"] == "CONFLICTING"


def test_queue_marks_present_values_without_provenance_as_unverified(tmp_path):
    queue = build_completion_queue(_store(tmp_path), generated_at_utc="2026-12-13T00:00:00Z")
    items = _items(queue)
    status = items[("fixtures", "f1", "status")]
    assert status["state"] == "UNVERIFIED"
    assert status["current_value"] == "scheduled"
    assert status["inference_warning"] == "PRESENT_WITHOUT_SOURCE_URL"
    assert status["abstain_reason"] == ""
    assert items[("fixtures", "f1", "venue")]["state"] == "MISSING"


def test_provider_utc_conflict_is_queued_as_the_canonical_local_clock(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["kickoff_timezone"] = "Europe/London"
    store.write("fixtures", fixtures)
    store.write("source_observations", [{
        "observation_id": "o1", "dataset": "fixtures", "entity_key": "f1",
        "field_name": "kickoff_utc", "observed_value": "2026-12-20T14:00:00Z",
        "source_id": "srcA",
    }])

    items = _items(build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z"))
    conflict = items[("fixtures", "f1", "kickoff_time_local")]
    assert conflict["state"] == "CONFLICTING"
    assert conflict["current_value"] == "15:00"
    assert conflict["observed_values"] == ["14:00", "15:00"]
    assert conflict["source_id"] == "canonical,srcA"
    assert ("fixtures", "f1", "kickoff_utc") not in items


def test_queue_skips_present_values_with_provenance(tmp_path):
    store = _store(tmp_path)
    fixtures = store.read("fixtures")
    fixtures[0]["source_url"] = "https://www.premierleague.com/match/1"
    store.write("fixtures", fixtures)

    items = _items(build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z"))
    assert ("fixtures", "f1", "status") not in items
    assert ("fixtures", "f1", "round") not in items


def test_queue_hash_is_stable_across_runs(tmp_path):
    store = _store(tmp_path)
    first = build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z")
    second = build_completion_queue(store, generated_at_utc="2026-12-14T00:00:00Z")
    assert first["queue_sha256"] == second["queue_sha256"]
    assert first["items"] == second["items"]
    assert first["generated_at_utc"] != second["generated_at_utc"]


def test_queue_writer_is_content_addressed_and_idempotent(tmp_path):
    queue = build_completion_queue(_store(tmp_path), generated_at_utc="2026-12-13T00:00:00Z")
    first = write_completion_queue(queue, tmp_path / "out")
    second = write_completion_queue(queue, tmp_path / "out")
    assert first == second
    assert first.name == f"completion_queue_{queue['queue_sha256'][:16]}.json"
    assert json.loads(first.read_text(encoding="utf-8"))["queue_sha256"] == queue["queue_sha256"]

    altered = dict(queue, queue_sha256="0" * 64)
    other = write_completion_queue(altered, tmp_path / "out")
    assert other != first


def test_queue_writer_rejects_an_incomplete_digest(tmp_path):
    with pytest.raises(ValueError):
        write_completion_queue({"queue_sha256": "abc"}, tmp_path)


def test_result_items_inherit_competition_and_season_from_the_fixture(tmp_path):
    items = _items(build_completion_queue(_store(tmp_path)))
    result_status = items[("results", "f1", "result_status")]
    assert result_status["competition_id"] == "eng-pl"
    assert result_status["season_id"] == "eng-pl:2026-27"


def test_local_kickoff_is_queued_and_utc_is_not_a_queue_field(tmp_path):
    items = _items(build_completion_queue(_store(tmp_path)))
    assert ("fixtures", "f1", "kickoff_utc") not in items
    local = items[("fixtures", "f1", "kickoff_time_local")]
    assert local["state"] == "UNVERIFIED"
    assert local["current_value"] == "15:00"


def test_explicit_season_overrides_a_stale_is_current_flag(tmp_path):
    store = _store(tmp_path)
    store.write("seasons", [
        {
            "season_id": "eng-pl:2026-27",
            "competition_id": "eng-pl",
            "season_name": "2026-27",
            "is_current": "true",
        },
        {
            "season_id": "eng-pl:2027-28",
            "competition_id": "eng-pl",
            "season_name": "2027-28",
            "is_current": "false",
        },
    ])
    store.write("fixtures", [{
        "fixture_id": "f2",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2027-28",
        "kickoff_date": "2027-08-15",
        "kickoff_time_local": "",
        "kickoff_timezone": "",
        "status": "scheduled",
        "venue": "",
        "round": "1",
    }])
    items = _items(build_completion_queue(store, current_season="2027-28"))
    assert ("fixtures", "f2", "kickoff_timezone") in items
    assert ("fixtures", "f1", "kickoff_timezone") not in items


def test_stale_known_fixture_conflicts_are_excluded(tmp_path):
    store = _store(tmp_path)
    store.write("seasons", [
        {
            "season_id": "eng-pl:2026-27",
            "competition_id": "eng-pl",
            "season_name": "2026-27",
            "is_current": "true",
        },
        {
            "season_id": "eng-pl:2025-26",
            "competition_id": "eng-pl",
            "season_name": "2025-26",
            "is_current": "false",
        },
    ])
    store.write("fixtures", [
        {
            "fixture_id": "f1", "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27", "kickoff_date": "2026-12-20",
            "kickoff_time_local": "", "kickoff_timezone": "", "status": "scheduled",
            "venue": "", "round": "1",
        },
        {
            "fixture_id": "f_old", "competition_id": "eng-pl",
            "season_id": "eng-pl:2025-26", "kickoff_date": "2025-12-20",
            "kickoff_time_local": "", "kickoff_timezone": "", "status": "scheduled",
            "venue": "", "round": "1",
        },
    ])
    store.write("source_observations", [
        {
            "observation_id": "o1", "dataset": "fixtures", "entity_key": "f_old",
            "field_name": "status", "observed_value": "scheduled", "source_id": "srcA",
        },
        {
            "observation_id": "o2", "dataset": "fixtures", "entity_key": "f_old",
            "field_name": "status", "observed_value": "postponed", "source_id": "srcB",
        },
    ])
    items = _items(build_completion_queue(store))
    assert ("fixtures", "f_old", "status") not in items


def test_future_fixtures_are_ordered_before_past_fixtures(tmp_path):
    store = _store(tmp_path)
    store.write("fixtures", [
        {
            "fixture_id": "past",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "kickoff_date": "2026-01-01",
            "kickoff_time_local": "15:00",
            "status": "scheduled",
        },
        {
            "fixture_id": "future",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "kickoff_date": "2026-12-20",
            "kickoff_time_local": "15:00",
            "status": "scheduled",
        },
    ])
    queue = build_completion_queue(
        store, generated_at_utc="2026-12-13T00:00:00Z"
    )
    fixture_order = [
        item["entity_key"] for item in queue["items"] if item["dataset"] == "fixtures"
    ]
    assert fixture_order.index("future") < fixture_order.index("past")


def test_unresolved_identity_is_explicitly_blocked_from_model_investigation(tmp_path):
    store = _store(tmp_path)
    teams = store.read("teams")
    teams[0]["name"] = ""
    store.write("teams", teams)

    queue = build_completion_queue(store, generated_at_utc="2026-12-13T00:00:00Z")
    items = _items(queue)
    venue = items[("fixtures", "f1", "venue")]
    assert venue["abstain_reason"] == "BLOCKED_IDENTITY_UNRESOLVED"
    assert queue["summary"]["by_abstain_reason"] == {"BLOCKED_IDENTITY_UNRESOLVED": len(queue["items"])}


def test_provider_team_suffix_variants_map_to_canonical_fixture(tmp_path):
    store = _store(tmp_path)
    queue = build_completion_queue(
        store,
        generated_at_utc="2026-12-13T00:00:00Z",
        observations=[{
            "source_id": "highlightly",
            "source_record_id": "provider-1",
            "competition_id": "eng-pl",
            "home_team": "Home",
            "away_team": "Away",
            "kickoff_date": "2026-12-20",
            "venue": "Provider Stadium",
            "source_url": "https://example.test/match/1",
            "retrieved_at_utc": "2026-12-13T00:00:00Z",
        }],
    )
    venue = _items(queue)[("fixtures", "f1", "venue")]
    assert venue["state"] == "MISSING"
    assert venue["observed_values"] == ["Provider Stadium"]
    assert venue["observations"][0]["source_id"] == "highlightly"
