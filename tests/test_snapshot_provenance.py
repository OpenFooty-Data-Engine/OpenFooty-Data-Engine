import json
from pathlib import Path

from jsonschema import Draft202012Validator

from openfooty.snapshot_provenance import (
    SELECTION_POLICY,
    attach_source_snapshot,
    build_source_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]


def test_validated_snapshot_records_exact_run_and_artifact_identity():
    snapshot = build_source_snapshot(
        status="validated",
        run_id="46219666784",
        head_sha="a" * 40,
        created_at_utc="2026-11-29T03:17:16Z",
        updated_at_utc="2026-11-29T03:17:44Z",
        artifact_id="15293800014",
        artifact_name="openfooty-csv-46219666784",
        artifact_digest="sha256:" + "b" * 64,
        age_hours=4.5,
    )
    assert snapshot["collection_run_id"] == "46219666784"
    assert snapshot["artifact_id"] == "15293800014"
    assert snapshot["artifact_digest"] == "sha256:" + "b" * 64
    assert snapshot["selection_policy"] == SELECTION_POLICY


def test_unavailable_snapshot_preserves_reason_without_inventing_identity():
    snapshot = build_source_snapshot(
        status="unavailable",
        reason="Latest successful canonical snapshot is older than 36 hours.",
    )
    assert snapshot["collection_run_id"] is None
    assert snapshot["artifact_id"] is None
    assert snapshot["reason"] == (
        "Latest successful canonical snapshot is older than 36 hours."
    )


def test_validated_snapshot_cannot_include_a_rejection_reason():
    import pytest

    with pytest.raises(ValueError, match="cannot include a rejection reason"):
        build_source_snapshot(
            status="validated",
            run_id="46219666784",
            head_sha="a" * 40,
            created_at_utc="2026-11-29T03:17:16Z",
            updated_at_utc="2026-11-29T03:17:44Z",
            artifact_id="15293800014",
            artifact_name="openfooty-csv-46219666784",
            reason="Canonical snapshot validation failed.",
        )


def test_unavailable_snapshot_requires_a_rejection_reason():
    import pytest

    with pytest.raises(ValueError, match="requires a reason"):
        build_source_snapshot(status="unavailable")


def test_snapshot_provenance_is_attached_without_changing_football_response():
    response = {
        "response_status": "DATA_INCOMPLETE",
        "diagnostics": {"missing_fields": ["fixture.kickoff_timezone_missing"]},
    }
    snapshot = build_source_snapshot(
        status="invalid", reason="Canonical validation failed."
    )
    result = attach_source_snapshot(response, snapshot)
    assert result["response_status"] == "DATA_INCOMPLETE"
    assert result["diagnostics"]["missing_fields"] == [
        "fixture.kickoff_timezone_missing"
    ]
    assert result["diagnostics"]["source_snapshot"] == snapshot

def test_source_snapshot_metadata_matches_both_public_response_schemas():
    snapshot = build_source_snapshot(
        status="validated",
        run_id="46219666784",
        head_sha="a" * 40,
        created_at_utc="2026-11-29T03:17:16Z",
        updated_at_utc="2026-11-29T03:17:44Z",
        artifact_id="15293800014",
        artifact_name="openfooty-csv-46219666784",
        artifact_digest="sha256:" + "b" * 64,
        age_hours=4.5,
    )
    for filename in (
        "prediction-data-response.v1.schema.json",
        "fixture-catalogue-response.v1.schema.json",
    ):
        schema = json.loads(
            (ROOT / "contracts" / filename).read_text(encoding="utf-8")
        )
        nested = schema["properties"]["diagnostics"]["properties"]["source_snapshot"]
        Draft202012Validator(nested).validate(snapshot)
