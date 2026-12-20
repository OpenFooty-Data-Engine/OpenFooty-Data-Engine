from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from openfooty.neon_ingestion import (
    BatchConflict,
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
            "natural_key": {"competition": "test-league", "home": "Team A",
                            "away": "Team B", "season": "2026"},
            "payload": {"kickoff_utc": "2026-12-21T15:00:00Z", "status": "scheduled"},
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
            },
        }],
    }


def test_valid_submission_is_normalized_and_hashed():
    batch = validate_submission(sample_batch(), now=NOW)
    assert batch["contract_version"] == "neon-ai-ingestion-v1"
    assert len(batch["payload_sha256"]) == 64
    assert batch["items"][0]["evidence"]["classification"] == "provisional"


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
