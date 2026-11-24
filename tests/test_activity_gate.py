import json

import pytest

from openfooty.activity_gate import ActivityGateError, require_records_activity
from openfooty.source_control import operation_is_allowed


def _controls(tmp_path, *, status="COLLECTION_APPROVED", training=False, prediction=False):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "source-a": {
                "enabled": True,
                "status": status,
                "approved_use_scope": "test fixture",
                "model_readiness": {"training": training, "prediction": prediction},
            },
            "source-b": {
                "enabled": True,
                "status": "DOWNSTREAM_USE_APPROVED",
                "approved_use_scope": "test fixture",
                "model_readiness": {"training": True, "prediction": True},
            },
        },
    }), encoding="utf-8")
    return path


def test_canonical_ingestion_requires_downstream_approval(tmp_path):
    path = _controls(tmp_path)
    assert not operation_is_allowed("source-a", "canonical_ingestion", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "canonical_ingestion", control_path=str(path))
    result = require_records_activity([{"source_id": "source-b"}], "canonical_ingestion", control_path=str(path))
    assert result["authorized"] is True


def test_model_training_requires_matching_readiness_flag(tmp_path):
    path = _controls(tmp_path, training=False)
    assert not operation_is_allowed("source-a", "training", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))


def test_public_redistribution_remains_a_separate_project_decision(tmp_path):
    path = _controls(tmp_path)
    assert not operation_is_allowed("source-a", "redistribution", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "redistribution", control_path=str(path))


def test_all_contributing_sources_must_be_model_ready(tmp_path):
    path = _controls(tmp_path, training=True)
    result = require_records_activity(
        [{"source_id": "source-b"}, {"evidence_refs": [{"source_id": "source-a"}]}],
        "training",
        control_path=str(path),
    )
    assert result["authorized"] is True
    assert result["source_ids"] == ["source-a", "source-b"]


def test_quarantine_source_is_blocked_even_if_model_flag_is_true(tmp_path):
    path = _controls(tmp_path, status="QUARANTINE_ONLY", training=True)
    assert not operation_is_allowed("source-a", "training", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity(
            [{"source_id": "source-a"}, {"source_id": "source-b"}],
            "training",
            control_path=str(path),
        )


def test_ready_approved_sources_return_auditable_batch_decision(tmp_path):
    path = _controls(tmp_path, status="COLLECTION_APPROVED", training=True)
    result = require_records_activity(
        [{"source_id": "source-a"}, {"evidence_refs": [{"source_id": "source-b"}]}],
        "training",
        control_path=str(path),
    )
    assert result == {
        "activity": "training", "authorized": True, "record_count": 2,
        "source_ids": ["source-a", "source-b"],
    }


def test_missing_source_provenance_fails_closed(tmp_path):
    path = _controls(tmp_path)
    with pytest.raises(ActivityGateError, match="no explicit"):
        require_records_activity([{"event_id": "fixture-1"}], "canonical_ingestion", control_path=str(path))


def test_empty_batch_and_unknown_activity_fail_closed(tmp_path):
    path = _controls(tmp_path)
    with pytest.raises(ActivityGateError, match="empty"):
        require_records_activity([], "training", control_path=str(path))
    with pytest.raises(ActivityGateError, match="Unsupported"):
        require_records_activity([{"source_id": "source-a"}], "unlisted_activity", control_path=str(path))


def test_source_switch_off_does_not_block_approved_offline_training_batch(tmp_path):
    path = _controls(tmp_path, training=True)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["source-b"]["enabled"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    result = require_records_activity(
        [{"source_id": "source-a"}, {"source_id": "source-b"}],
        "training",
        control_path=str(path),
    )
    assert result["authorized"] is True


@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_held_and_rejected_sources_cannot_be_used_for_training_or_canonical_ingestion(tmp_path, status):
    path = _controls(tmp_path, status=status, training=True)
    assert not operation_is_allowed("source-a", "training", path=path)
    assert not operation_is_allowed("source-a", "canonical_ingestion", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "canonical_ingestion", control_path=str(path))
