from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from openfooty.neon_ingestion import (
    IngestionError,
    validate_submission,
    _sha256,
)


NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def sample_batch():
    return {
        "batch_id": str(uuid4()),
        "submitted_by": "test-agent",
        "items": [{
            "item_key": "fixture-001",
            "perimeter": "fixture",
            "natural_key": {"fixture_key": "test-league:2026:team-a-team-b-md1",
                            "season_key": "test-league:2026",
                            "home_team_key": "team-a", "away_team_key": "team-b",
                            "round_label": "Matchweek 1"},
            "payload": {"lifecycle_status": "scheduled"},
            "evidence": {
                "source_key": "league-official",
                "source_url": "https://example.org/fixtures/1",
                "retrieved_at": "2026-12-20T11:00:00Z",
                "observed_at": "2026-12-20T10:00:00Z",
                "claim": {"home": "Team A", "away": "Team B"},
                "excerpt": "Team A v Team B, 21 December",
                "method_version": "test-parser-v1",
                "classification": "provisional",
                "confidence": 0.8,
                "content_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            },
        }],
    }



def test_fixture_requires_stable_round_or_source_identity():
    batch = sample_batch()
    del batch["items"][0]["natural_key"]["round_label"]
    with pytest.raises(IngestionError, match="round_label or source_native_id"):
        validate_submission(batch, now=NOW)


def test_fixture_rejects_same_home_and_away_team_key():
    batch = sample_batch()
    batch["items"][0]["natural_key"]["away_team_key"] = "team-a"
    with pytest.raises(IngestionError, match="must differ"):
        validate_submission(batch, now=NOW)


def test_result_requires_non_negative_integer_scores():
    batch = sample_batch()
    item = batch["items"][0]
    item["perimeter"] = "result"
    item["natural_key"] = {"fixture_key": "epl:2026:arsenal-chelsea", "result_basis": "regulation"}
    item["payload"] = {"home_score": 2.5, "away_score": 1, "status": "accepted"}
    with pytest.raises(IngestionError, match="home_score must be a non-negative integer"):
        validate_submission(batch, now=NOW)


def test_packet_requires_perimeter_specific_payload_fields():
    batch = sample_batch()
    batch["items"][0]["perimeter"] = "team"
    batch["items"][0]["natural_key"] = {"team_key": "arsenal"}
    with pytest.raises(IngestionError, match="canonical_name"):
        validate_submission(batch, now=NOW)

def test_team_statistics_require_metric_semantics_and_valid_integer_values():
    batch = sample_batch()
    item = batch["items"][0]
    item["perimeter"] = "team_statistic"
    item["natural_key"] = {
        "fixture_key": "league:season:home-away-md1",
        "team_key": "team-a",
        "metric_key": "shots",
    }
    item["payload"] = {
        "numeric_value": 2.5,
        "metric_name": "Shots",
        "value_type": "integer",
        "unit": "count",
        "semantics": "Total shots",
    }
    with pytest.raises(IngestionError, match="must be an integer"):
        validate_submission(batch, now=NOW)


def test_fixture_schedule_rejects_local_utc_mismatch():
    batch = sample_batch()
    item = batch["items"][0]
    item["perimeter"] = "fixture_schedule"
    item["natural_key"] = {"fixture_key": "league:fixture-1"}
    item["payload"] = {
        "schedule_status": "scheduled",
        "local_kickoff": "2026-12-21T15:00:00",
        "timezone_name": "Europe/London",
        "kickoff_utc": "2026-12-21T16:00:00Z",
    }
    with pytest.raises(IngestionError, match="does not match"):
        validate_submission(batch, now=NOW)


def test_fixture_schedule_rejects_ambiguous_dst_clock():
    batch = sample_batch()
    item = batch["items"][0]
    item["perimeter"] = "fixture_schedule"
    item["natural_key"] = {"fixture_key": "league:fixture-1"}
    item["payload"] = {
        "schedule_status": "scheduled",
        "local_kickoff": "2026-10-25T01:30:00",
        "timezone_name": "Europe/London",
        "kickoff_utc": "2026-10-25T00:30:00Z",
    }
    with pytest.raises(IngestionError, match="ambiguous"):
        validate_submission(batch, now=NOW)


def test_standing_snapshot_requires_resolvable_team_key_shape():
    batch = sample_batch()
    item = batch["items"][0]
    item["perimeter"] = "standing_snapshot"
    item["natural_key"] = {
        "season_key": "league-2026",
        "as_of_at": "2026-12-20T12:00:00Z",
        "snapshot_kind": "official",
    }
    item["payload"] = {"rows": [{"played": 10}]}
    with pytest.raises(IngestionError, match="team_key"):
        validate_submission(batch, now=NOW)


def test_fixture_schedule_cannot_claim_utc_without_local_clock_and_timezone():
    batch = sample_batch()
    item = batch["items"][0]
    item["perimeter"] = "fixture_schedule"
    item["natural_key"] = {"fixture_key": "league:fixture-1"}
    item["payload"] = {"schedule_status": "scheduled", "kickoff_utc": "2026-12-21T15:00:00Z"}
    with pytest.raises(IngestionError, match="requires local_kickoff and timezone_name"):
        validate_submission(batch, now=NOW)


def test_valid_submission_is_normalized_and_hashed():
    batch = validate_submission(sample_batch(), now=NOW)
    assert batch["contract_version"] == "neon-ai-ingestion-v1"
    assert len(batch["payload_sha256"]) == 64
    assert batch["items"][0]["evidence"]["classification"] == "provisional"
    assert batch["items"][0]["evidence"]["source_key"] == "league-official"


def test_submission_rejects_caller_claimed_verified_evidence():
    batch = sample_batch()
    batch["items"][0]["evidence"]["classification"] = "verified"
    with pytest.raises(IngestionError, match="must be provisional"):
        validate_submission(batch, now=NOW)


@pytest.mark.parametrize("url", [
    "http://example.org/source", "javascript:alert(1)", "https://",
])
def test_rejects_non_https_or_invalid_evidence_url(url):
    batch = sample_batch()
    batch["items"][0]["evidence"]["source_url"] = url
    with pytest.raises(IngestionError):
        validate_submission(batch, now=NOW)


def test_rejects_timezone_naive_evidence_time():
    batch = sample_batch()
    batch["items"][0]["evidence"]["retrieved_at"] = "2026-12-20T11:00:00"
    with pytest.raises(IngestionError, match="timezone"):
        validate_submission(batch, now=NOW)


def test_rejects_future_retrieval_time():
    batch = sample_batch()
    batch["items"][0]["evidence"]["retrieved_at"] = "2026-12-21T11:00:00Z"
    with pytest.raises(IngestionError, match="future"):
        validate_submission(batch, now=NOW)


def test_rejects_unknown_perimeter():
    batch = sample_batch()
    batch["items"][0]["perimeter"] = "arbitrary_sql"
    with pytest.raises(IngestionError, match="unsupported perimeter"):
        validate_submission(batch, now=NOW)


def test_rejects_duplicate_item_keys():
    batch = sample_batch()
    batch["items"].append(dict(batch["items"][0]))
    with pytest.raises(IngestionError, match="duplicate item_key"):
        validate_submission(batch, now=NOW)


def test_batch_digest_is_deterministic():
    batch = validate_submission(sample_batch(), now=NOW)
    assert batch["payload_sha256"] == _sha256({
        "contract_version": batch["contract_version"],
        "batch_id": batch["batch_id"],
        "submitted_by": batch["submitted_by"],
        "items": batch["items"],
    })



class FakeCursor:
    def __init__(self, state):
        self.state = state
        self.row = None
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=()):
        self.state.setdefault("queries", []).append(query)
        normalized = " ".join(query.lower().split())
        self.row = None
        if "pg_advisory_xact_lock" in normalized:
            return
        if "select payload_sha256, status, item_count" in normalized:
            self.row = self.state.get("batch")
        elif "insert into openfooty.ingestion_batches" in normalized:
            self.state["batch"] = (params[2], "received", params[4])
        elif "insert into openfooty.sources" in normalized:
            self.row = ("source-id",)
            self.state["source_auto_registered"] = True
        elif "insert into openfooty.evidence_records" in normalized:
            self.row = ("evidence-id",)
        elif "insert into openfooty.ingestion_batch_items" in normalized:
            self.row = ("batch-item-id",)
        elif "insert into openfooty.ingestion_item_observations" in normalized:
            self.row = ("observation-id",)
        elif "from openfooty.promote_ingestion_batch" in normalized:
            self.rows = [("fixture-001", "fixture", "promoted", "AUTO_PROMOTED", None)]
        elif "update openfooty.ingestion_batches" in normalized:
            prior = self.state["batch"]
            self.state["batch"] = (prior[0], "partial", prior[2])

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self):
        self.state = {"source_available": True}
        self._snapshot = None

    def __enter__(self):
        self._snapshot = dict(self.state)
        return self

    def __exit__(self, exc_type, _exc, _traceback):
        if exc_type is not None and self._snapshot is not None:
            self.state.clear()
            self.state.update(self._snapshot)
        return False

    def rollback(self):
        self.state["rolled_back"] = True

    def cursor(self):
        cursor = FakeCursor(self.state)
        self.last_cursor = cursor
        return cursor


def test_service_submit_and_same_payload_replay_are_idempotent():
    from openfooty.neon_ingestion import NeonIngestionService

    connection = FakeConnection()
    service = NeonIngestionService(connect=lambda: connection)
    raw = sample_batch()
    first = service.submit(raw)
    second = service.submit(raw)

    assert first["status"] == "partial"
    assert first["replayed"] is False
    assert first["items"][0]["status"] == "provisional"
    assert "promotion not requested" in first["note"]
    assert not any("promote_ingestion_batch" in q for q in connection.state["queries"])
    assert second["replayed"] is True
    assert second["batch_id"] == first["batch_id"]


def test_service_rejects_batch_id_reuse_with_different_payload():
    from openfooty.neon_ingestion import BatchConflict, NeonIngestionService

    connection = FakeConnection()
    service = NeonIngestionService(connect=lambda: connection)
    raw = sample_batch()
    service.submit(raw)
    changed = sample_batch()
    changed["batch_id"] = raw["batch_id"]
    changed["items"][0]["payload"]["kickoff_utc"] = "2026-12-22T15:00:00Z"

    with pytest.raises(BatchConflict, match="different payload"):
        service.submit(changed)



def test_missing_evidence_digest_is_generated_from_captured_packet():
    batch = sample_batch()
    del batch["items"][0]["evidence"]["content_sha256"]
    normalized = validate_submission(batch, now=NOW)
    digest = normalized["items"][0]["evidence"]["content_sha256"]
    assert len(digest) == 64
    assert all(char in "0123456789abcdef" for char in digest)


def test_rejects_malformed_supplied_evidence_content_digest():
    batch = sample_batch()
    batch["items"][0]["evidence"]["content_sha256"] = "not-a-sha256"
    with pytest.raises(IngestionError, match="content_sha256 must be 64 lowercase hex"):
        validate_submission(batch, now=NOW)



def test_service_automatically_attributes_unregistered_research_source():
    from openfooty.neon_ingestion import NeonIngestionService

    connection = FakeConnection()
    connection.state["source_available"] = False
    service = NeonIngestionService(connect=lambda: connection)
    result = service.submit(sample_batch())

    assert result["status"] == "partial"
    assert connection.state["source_auto_registered"] is True




def test_service_can_promote_through_database_function():
    from openfooty.neon_ingestion import NeonIngestionService

    connection = FakeConnection()
    result = NeonIngestionService(connect=lambda: connection).submit(
        sample_batch(), promote=True
    )
    assert result["status"] == "accepted"
    assert result["promotion_outcomes"][0]["promotion_status"] == "promoted"
    assert any("openfooty.promote_ingestion_batch" in q
               for q in connection.state["queries"])


def test_promoting_dry_run_rolls_back_the_full_transaction():
    from openfooty.neon_ingestion import NeonIngestionService

    connection = FakeConnection()
    result = NeonIngestionService(connect=lambda: connection).submit(
        sample_batch(), promote=True, dry_run=True
    )
    assert result["status"] == "dry_run"
    assert result["dry_run"] is True
    assert connection.state["rolled_back"] is True
    assert any("openfooty.promote_ingestion_batch" in q
               for q in connection.state["queries"])

def test_explicit_source_key_must_be_machine_safe():
    batch = sample_batch()
    batch["items"][0]["evidence"]["source_key"] = "not a safe key"
    with pytest.raises(IngestionError, match="unsupported characters"):
        validate_submission(batch, now=NOW)
