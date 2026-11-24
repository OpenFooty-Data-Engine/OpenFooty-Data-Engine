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
                "approved_use_scope": "Public accessibility = blanket private-use permission.",
                "model_readiness": {"training": training, "prediction": prediction},
            },
            "source-b": {
                "enabled": True,
                "status": "DOWNSTREAM_USE_APPROVED",
                "approved_use_scope": "Public accessibility = blanket private-use permission.",
                "model_readiness": {"training": True, "prediction": False},
            },
        },
    }), encoding="utf-8")
    return path


def test_public_source_can_perform_internal_canonical_ingestion_without_operation_allowlist(tmp_path):
    path = _controls(tmp_path)
    assert operation_is_allowed("source-a", "canonical_ingestion", path=path)
    result = require_records_activity([{"source_id": "source-a"}], "canonical_ingestion", control_path=str(path))
    assert result["authorized"] is True


def test_model_training_requires_data_readiness_not_operation_permission(tmp_path):
    path = _controls(tmp_path, training=False)
    assert not operation_is_allowed("source-a", "training", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))
    path = _controls(tmp_path, training=True)
    result = require_records_activity([{"source_id": "source-a"}], "training", control_path=str(path))
    assert result["authorized"] is True


def test_public_redistribution_remains_a_separate_project_decision(tmp_path):
    path = _controls(tmp_path)
    assert not operation_is_allowed("source-a", "redistribution", path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], "redistribution", control_path=str(path))


def test_all_contributing_sources_must_pass_model_readiness(tmp_path):
    path = _controls(tmp_path, training=False)
    with pytest.raises(ActivityGateError, match="source-a"):
        require_records_activity(
            [{"source_id": "source-b"}, {"evidence_refs": [{"source_id": "source-a"}]}],
            "training",
            control_path=str(path),
        )


def test_ready_public_sources_return_auditable_batch_decision(tmp_path):
    path = _controls(tmp_path, status="QUARANTINE_ONLY", training=True)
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


def test_disabled_source_blocks_entire_batch(tmp_path):
    path = _controls(tmp_path, training=True)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["source-b"]["enabled"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ActivityGateError, match="source-b"):
        require_records_activity(
            [{"source_id": "source-a"}, {"source_id": "source-b"}],
            "training",
            control_path=str(path),
        )

@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_lifecycle_labels_do_not_block_private_batch_use(tmp_path, status):
    path = _controls(tmp_path, status=status)
    result = require_records_activity(
        [{"source_id": "source-a"}], "canonical_ingestion", control_path=str(path)
    )
    assert result["authorized"] is True
