from __future__ import annotations

import hashlib

import pytest

from openfooty.completion_candidates import (
    append_candidates,
    build_candidate_record,
    write_candidate_artifact,
)
from openfooty.completion_evidence import validate_candidate
from openfooty.csv_store import CsvStore

_SHA_A = "a" * 64
_SHA_B = "b" * 64


def _envelope(**overrides):
    base = {
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue",
        "proposed_value": "Emirates Stadium",
        "source_url": "https://www.premierleague.com/match/1",
        "retrieved_at_utc": "2026-12-13T00:00:00Z",
        "quoted_evidence": "Venue: Emirates Stadium",
        "confidence": 0.9,
        "model_id": "gemini-3.8-flash",
        "prompt_sha256": _SHA_A,
        "response_sha256": _SHA_B,
    }
    base.update(overrides)
    return base


def _record(**overrides):
    envelope = _envelope(**overrides)
    return build_candidate_record(
        {"dataset": envelope["dataset"], "entity_key": envelope["entity_key"],
         "field_name": envelope["field_name"], "state": "MISSING"},
        envelope,
        validate_candidate(envelope),
        created_at_utc="2026-12-13T00:00:00Z",
    )


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_append_is_idempotent_and_never_mutates_canonical_datasets(tmp_path):
    store = CsvStore(tmp_path)
    store.write("fixtures", [{"fixture_id": "f1", "venue": ""}])
    store.write("source_observations", [{"observation_id": "o1", "observed_value": "x"}])
    before_fixtures = _digest(store.path_for("fixtures"))
    before_observations = _digest(store.path_for("source_observations"))

    record = _record()
    assert append_candidates(store, [record]) == 1
    assert append_candidates(store, [record]) == 1
    assert len(store.read("completion_candidates")) == 1

    assert _digest(store.path_for("fixtures")) == before_fixtures
    assert _digest(store.path_for("source_observations")) == before_observations
    assert store.read("fixtures")[0]["venue"] == ""


def test_append_refuses_to_rewrite_a_candidate_id_with_different_content(tmp_path):
    store = CsvStore(tmp_path)
    record = _record()
    append_candidates(store, [record])
    tampered = dict(record, proposed_value="Different Stadium")
    with pytest.raises(ValueError):
        append_candidates(store, [tampered])


def test_candidate_artifact_is_content_addressed(tmp_path):
    record = _record()
    first = write_candidate_artifact([record], tmp_path / "out")
    second = write_candidate_artifact([record], tmp_path / "out")
    assert first == second
    assert first.name.startswith("completion_candidates_")
    assert first.suffix == ".json"


def test_rejected_candidate_is_recorded_for_audit(tmp_path):
    envelope = _envelope(source_url="https://evil.example/x")
    record = build_candidate_record(
        {"dataset": "fixtures", "entity_key": "f1", "field_name": "venue", "state": "MISSING"},
        envelope,
        validate_candidate(envelope),
    )
    assert record["validator_outcome"] == "REJECT"
    assert record["validator_reason"] == "evidence host is not allowlisted"
    assert record["reviewer_status"] == "NOT_APPLICABLE"


def test_accepted_candidate_is_pending_reviewer(tmp_path):
    record = _record()
    assert record["validator_outcome"] == "ACCEPT"
    assert record["reviewer_status"] == "PENDING"
