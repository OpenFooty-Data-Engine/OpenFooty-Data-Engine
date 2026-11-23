import json

import pytest

from openfooty.activity_gate import ActivityGateError, require_records_activity
from openfooty.source_control import operation_is_allowed


def _controls(tmp_path, *, status="COLLECTION_APPROVED", operations=None):
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "source-a": {
                "enabled": True,
                "status": status,
                "allowed_operations": operations if operations is not None else ["qualification", "collection"],
                "approved_use_scope": "test",
                "model_readiness": {"training": "training" in (operations if operations is not None else []), "prediction": "prediction" in (operations if operations is not None else [])},
            },
            "source-b": {
                "enabled": True,
                "status": "DOWNSTREAM_USE_APPROVED",
                "allowed_operations": ["canonical_ingestion", "training"],
                "approved_use_scope": "explicit test scope",
                "model_readiness": {"training": True, "prediction": False},
            },
        },
    }), encoding="utf-8")
    return path


@pytest.mark.parametrize("activity", ["canonical_ingestion", "training", "redistribution"])
def test_collection_approved_source_cannot_enter_downstream_activities(tmp_path, activity):
    path = _controls(tmp_path)
    assert not operation_is_allowed("source-a", activity, path=path)
    with pytest.raises(ActivityGateError, match="blocked"):
        require_records_activity([{"source_id": "source-a"}], activity, control_path=str(path))


@pytest.mark.parametrize("activity", ["canonical_ingestion", "training"])
def test_downstream_source_requires_exact_operation_allowlist(tmp_path, activity):
    path = _controls(tmp_path, status="DOWNSTREAM_USE_APPROVED", operations=["qualification", "collection"])
    with pytest.raises(ActivityGateError, match="not allowed"):
        require_records_activity([{"source_id": "source-a"}], activity, control_path=str(path))


def test_all_contributing_sources_must_be_authorized(tmp_path):
    path = _controls(tmp_path)
    with pytest.raises(ActivityGateError, match="source-a"):
        require_records_activity(
            [{"source_id": "source-b"}, {"evidence_refs": [{"source_id": "source-a"}]}],
            "training",
            control_path=str(path),
        )


def test_explicitly_authorized_sources_return_auditable_batch_decision(tmp_path):
    path = _controls(tmp_path, status="DOWNSTREAM_USE_APPROVED",
                     operations=["qualification", "collection", "canonical_ingestion", "training"])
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
    path = _controls(tmp_path, status="DOWNSTREAM_USE_APPROVED",
                     operations=["qualification", "collection", "training"])
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"]["source-b"]["enabled"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ActivityGateError, match="source-b"):
        require_records_activity(
            [{"source_id": "source-a"}, {"source_id": "source-b"}],
            "training",
            control_path=str(path),
        )
