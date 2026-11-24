import json

import pytest

from openfooty.activity_gate import ActivityGateError, require_records_activity
from openfooty.source_control import operation_is_allowed


def _controls(tmp_path, *, source_a_status="COLLECTION_APPROVED", training=False, prediction=False):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "source-a": {
                "enabled": True,
                "status": source_a_status,
                "approved_use_scope": "Test source scope.",
                "model_readiness": {"training": training, "prediction": prediction},
                "canonical_ingestion_authorized": False,
                "redistribution_authorized": False,
            },
            "source-b": {
                "enabled": True,
                "status": "DOWNSTREAM_USE_APPROVED",
                "approved_use_scope": "Test downstream scope.",
                "model_readiness": {"training": True, "prediction": True},
                "canonical_ingestion_authorized": False,
                "redistribution_authorized": False,
            },
        },
    }), encoding="utf-8")
    return path


def test_collection_approved_source_cannot_enter_canonical_ingestion(tmp_path):
    path = _controls(tmp_path)
    assert not operation_is_allowed("source-a", "canonical_ingestion", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "canonical_ingestion", control_path=str(path))


def test_collection_approved_source_cannot_train_even_if_flag_is_true(tmp_path):
    path = _controls(tmp_path, training=True)
    assert not operation_is_allowed("source-a", "training", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))


def test_downstream_approved_source_with_readiness_can_train(tmp_path):
    path = _controls(tmp_path)
    result = require_records_activity([{"source_id": "source-b"}], "training", control_path=str(path))
    assert result == {
        "activity": "training", "authorized": True, "record_count": 1,
        "source_ids": ["source-b"],
    }


def test_quarantine_source_cannot_train_even_when_flags_are_true(tmp_path):
    path = _controls(tmp_path, source_a_status="QUARANTINE_ONLY", training=True)
    assert not operation_is_allowed("source-a", "training", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))


def test_all_contributing_sources_must_pass_before_any_batch_is_authorized(tmp_path):
    path = _controls(tmp_path, source_a_status="QUARANTINE_ONLY", training=True)
    with pytest.raises(ActivityGateError, match="source-a"):
        require_records_activity(
            [{"source_id": "source-b"}, {"evidence_refs": [{"source_id": "source-a"}]}],
            "training",
            control_path=str(path),
        )


def test_public_redistribution_remains_a_separate_project_decision(tmp_path):
    path = _controls(tmp_path)
    assert not operation_is_allowed("source-b", "redistribution", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-b"}], "redistribution", control_path=str(path))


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


def test_source_switch_off_does_not_block_offline_training_for_downstream_source(tmp_path):
    path = _controls(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["source-b"]["enabled"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    result = require_records_activity([{"source_id": "source-b"}], "training", control_path=str(path))
    assert result["authorized"] is True


@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_held_and_rejected_sources_cannot_be_used_offline(tmp_path, status):
    path = _controls(tmp_path, source_a_status=status, training=True)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))
