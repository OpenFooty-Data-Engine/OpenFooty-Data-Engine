import json

import pytest

from openfooty.activity_gate import ActivityGateError, require_records_activity


PERMISSION_KEYS = (
    "discovery", "technical_evaluation", "quarantine_collection",
    "quarantine_retention", "collection_retention", "canonical_ingestion",
    "analytics", "training", "evaluation", "prediction",
    "redistribution", "commercial_use",
)


def permissions(**overrides):
    result = {key: False for key in PERMISSION_KEYS}
    result.update(overrides)
    return result


def write_controls(tmp_path, sources):
    path = tmp_path / "source_controls.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "global": {"enabled": True},
                "sources": sources,
            }
        ),
        encoding="utf-8",
    )
    return path


def source(
    *,
    status="DOWNSTREAM_USE_APPROVED",
    enabled=True,
    activity_permissions=None,
    readiness=None,
    public_access_evidence=None,
):
    return {
        "enabled": enabled,
        "status": status,
        "rights_status": "SOURCE_SPECIFIC_TERMS_REVIEWED",
        "approved_use_scope": "Only the explicitly listed activities are approved.",
        "activity_permissions": activity_permissions
        or permissions(
            discovery=True,
            technical_evaluation=True,
            canonical_ingestion=True,
            analytics=True,
            training=True,
            evaluation=True,
            prediction=True,
        ),
        "model_readiness": readiness or {"training": True, "prediction": True},
        "source_register": {"public_access_evidence": public_access_evidence or []},
    }


def test_authorizes_every_source_contributing_to_batch(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "openligadb": source(),
            "openfootball": source(),
        },
    )
    result = require_records_activity(
        [
            {"record_id": "a", "source_id": "openligadb"},
            {"record_id": "b", "source_ids": ["openfootball"]},
            {"record_id": "c", "evidence_refs": [{"source_id": "openligadb"}]},
        ],
        "training",
        control_path=str(path),
    )
    assert result == {
        "activity": "training",
        "authorized": True,
        "record_count": 3,
        "source_ids": ["openfootball", "openligadb"],
    }


def test_public_access_does_not_override_missing_activity_permission(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "public-page": source(
                status="DOWNSTREAM_USE_APPROVED",
                activity_permissions=permissions(
                    discovery=True,
                    technical_evaluation=True,
                ),
                readiness={"training": True, "prediction": True},
                public_access_evidence=["https://public.example/fixtures"],
            )
        },
    )
    for activity in ("training", "prediction", "canonical_ingestion", "evaluation"):
        with pytest.raises(ActivityGateError):
            require_records_activity(
                [{"record_id": "x", "source_id": "public-page"}],
                activity,
                control_path=str(path),
            )


def test_explicit_training_permission_works_without_public_access_evidence(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "licensed-source": source(
                status="DOWNSTREAM_USE_APPROVED",
                activity_permissions=permissions(discovery=True, training=True),
                readiness={"training": False, "prediction": False},
                public_access_evidence=[],
            )
        },
    )
    result = require_records_activity(
        [{"record_id": "x", "source_id": "licensed-source"}],
        "training",
        control_path=str(path),
    )
    assert result["authorized"] is True


def test_mixed_source_batch_fails_before_any_authorization_is_returned(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "allowed": source(),
            "held": source(
                status="HELD",
                activity_permissions=permissions(
                    discovery=True,
                    technical_evaluation=True,
                    training=True,
                ),
                readiness={"training": True, "prediction": True},
            ),
        },
    )
    with pytest.raises(ActivityGateError, match="held"):
        require_records_activity(
            [
                {"record_id": "a", "source_id": "allowed"},
                {"record_id": "b", "source_id": "held"},
            ],
            "training",
            control_path=str(path),
        )


def test_rejects_missing_or_unknown_provenance(tmp_path):
    path = write_controls(tmp_path, {"openligadb": source()})
    with pytest.raises(ActivityGateError, match="empty record batch"):
        require_records_activity([], "training", control_path=str(path))
    with pytest.raises(ActivityGateError, match="no explicit source_id"):
        require_records_activity([{"record_id": "missing"}], "training", control_path=str(path))
    with pytest.raises(ActivityGateError, match="Unknown source"):
        require_records_activity([{"source_id": "unknown"}], "training", control_path=str(path))


def test_network_switch_does_not_replace_offline_activity_permission(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "openligadb": source(
                enabled=False,
                activity_permissions=permissions(discovery=True, training=True),
            ),
        },
    )
    result = require_records_activity(
        [{"record_id": "a", "source_id": "openligadb"}],
        "training",
        control_path=str(path),
    )
    assert result["authorized"] is True


def test_model_readiness_is_informational_not_a_permission_gate(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "not-ready": source(
                activity_permissions=permissions(discovery=True, training=True),
                readiness={"training": False, "prediction": False},
            ),
        },
    )
    result = require_records_activity(
        [{"record_id": "a", "source_id": "not-ready"}],
        "training",
        control_path=str(path),
    )
    assert result["authorized"] is True


def test_quarantine_only_source_cannot_enter_model_activity(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "quarantine": source(
                status="QUARANTINE_ONLY",
                activity_permissions=permissions(
                    discovery=True,
                    technical_evaluation=True,
                    quarantine_retention=True,
                    training=True,
                    prediction=True,
                ),
                readiness={"training": True, "prediction": True},
            ),
        },
    )
    with pytest.raises(ActivityGateError, match="does not permit downstream use"):
        require_records_activity(
            [{"record_id": "a", "source_id": "quarantine"}],
            "prediction",
            control_path=str(path),
        )


def test_evaluation_is_a_separate_explicit_permission(tmp_path):
    path = write_controls(
        tmp_path,
        {
            "ground-truth": source(
                activity_permissions=permissions(discovery=True, evaluation=True),
                readiness={"training": False, "prediction": False},
            ),
        },
    )
    result = require_records_activity(
        [{"record_id": "a", "source_id": "ground-truth"}],
        "evaluation",
        control_path=str(path),
    )
    assert result["authorized"] is True
    with pytest.raises(ActivityGateError):
        require_records_activity(
            [{"record_id": "a", "source_id": "ground-truth"}],
            "training",
            control_path=str(path),
        )


def test_unsupported_activity_is_rejected(tmp_path):
    path = write_controls(tmp_path, {"openligadb": source()})
    with pytest.raises(ActivityGateError, match="Unsupported source activity"):
        require_records_activity(
            [{"source_id": "openligadb"}],
            "commercial_use",
            control_path=str(path),
        )
