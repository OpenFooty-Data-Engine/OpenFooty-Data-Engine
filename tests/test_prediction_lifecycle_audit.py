from openfooty.prediction_lifecycle_audit import (
    audit_prediction_lifecycle,
    render_lifecycle_audit_markdown,
    _stage_fingerprint,
)


def _stage(
    fixture_id="fixture-1",
    stage="final",
    predicted_at="2026-11-09T10:00:00Z",
    kickoff="2026-11-10T15:00:00Z",
    model_version="openfooty-weighted-model-scoring-v1",
    mapping_id="openfooty-v1-logistic-baseline-v1",
    evidence_ids=None,
    record_sha256=None,
):
    row = {
        "fixture_id": fixture_id,
        "stage": stage,
        "predicted_at_utc": predicted_at,
        "kickoff_at_utc": kickoff,
        "model_version": model_version,
        "mapping_id": mapping_id,
        "mapping_sha256": "c" * 64,
        "feature_schema_version": "prediction-feature-record-v1",
        "evidence_ids": evidence_ids if evidence_ids is not None else ["evidence-1"],
        "status": "scheduled",
    }
    row["record_sha256"] = record_sha256 if record_sha256 is not None else _stage_fingerprint(row)
    return row


def _result(
    fixture_id="fixture-1",
    observed="2026-11-10T17:00:00Z",
    status="completed",
    home_goals=2,
    away_goals=0,
    superseded=False,
    result_id="result-1",
):
    return {
        "fixture_id": fixture_id,
        "result_id": result_id,
        "kickoff_at_utc": "2026-11-10T15:00:00Z",
        "status": status,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "result_observed_at_utc": observed,
        "source_id": "espn",
        "source_url": "https://example.org/result",
        "record_hash": "b" * 64,
        "superseded": superseded,
    }


def _clean_stages():
    return [
        _stage(stage="early", predicted_at="2026-11-03T10:00:00Z", evidence_ids=["evidence-early"]),
        _stage(
            stage="updated", predicted_at="2026-11-06T10:00:00Z", evidence_ids=["evidence-updated"]
        ),
        _stage(stage="final", predicted_at="2026-11-09T10:00:00Z", evidence_ids=["evidence-final"]),
    ]


def test_clean_lifecycle_has_no_findings():
    audit = audit_prediction_lifecycle(
        _clean_stages(),
        [_result()],
        evidence_retrieved_at={
            "evidence-early": "2026-11-03T09:00:00Z",
            "evidence-updated": "2026-11-06T09:00:00Z",
            "evidence-final": "2026-11-09T09:00:00Z",
        },
    )
    assert audit["summary"]["fixtures_clean"] == 1
    assert audit["summary"]["fixtures_violated"] == 0
    assert audit["boundaries"]["rows_written"] is False
    assert audit["boundaries"]["results_modified"] is False


def test_forecast_at_or_after_kickoff_is_flagged():
    audit = audit_prediction_lifecycle(
        [_stage(predicted_at="2026-11-10T15:00:00Z")],
        [_result()],
    )
    fixture = audit["fixtures"][0]
    assert "forecast_at_or_after_kickoff" in fixture["findings"]
    assert "final_forecast_at_or_after_kickoff" in fixture["findings"]


def test_record_sha256_mismatch_detected():
    tampered = _stage()
    tampered["predicted_at_utc"] = "2026-11-09T11:00:00Z"  # content changes, hash not recomputed
    audit = audit_prediction_lifecycle([tampered], [_result()])
    findings = audit["fixtures"][0]["findings"]
    assert "record_sha256_mismatch" in findings


def test_evidence_after_forecast_is_flagged():
    audit = audit_prediction_lifecycle(
        [_stage()],
        [_result()],
        evidence_retrieved_at={"evidence-1": "2026-11-09T12:00:00Z"},
    )
    assert "evidence_retrieved_after_forecast" in audit["fixtures"][0]["findings"]


def test_conflicting_repeat_stage_is_flagged():
    first = _stage(stage="final")
    second = _stage(stage="final", predicted_at="2026-11-09T13:00:00Z")
    audit = audit_prediction_lifecycle([first, second], [_result()])
    assert "conflicting_repeat_stage:final" in audit["fixtures"][0]["findings"]


def test_identical_repeat_stage_is_idempotent():
    audit = audit_prediction_lifecycle([_stage(), _stage()], [_result()])
    assert audit["summary"]["fixtures_violated"] == 0


def test_missing_final_stage_flagged():
    audit = audit_prediction_lifecycle([_stage(stage="early")], [_result()])
    assert "missing_final_stage" in audit["fixtures"][0]["findings"]


def test_missing_model_version_flagged():
    audit = audit_prediction_lifecycle([_stage(model_version="")], [_result()])
    assert "missing_model_version" in audit["fixtures"][0]["findings"]


def test_result_before_kickoff_flagged():
    audit = audit_prediction_lifecycle([_stage()], [_result(observed="2026-11-10T14:00:00Z")])
    result_findings = audit["result_rows"][0]["findings"]
    assert "result_observed_before_kickoff" in result_findings


def test_non_final_result_status_flagged():
    result = _result(status="scheduled")
    audit = audit_prediction_lifecycle([_stage()], [result])
    assert "non_final_result_status" in audit["result_rows"][0]["findings"]


def test_missing_result_provenance_flagged():
    result = _result()
    result.pop("source_url")
    audit = audit_prediction_lifecycle([_stage()], [result])
    assert "missing_result_source_url" in audit["result_rows"][0]["findings"]


def test_duplicate_accepted_results_flagged():
    audit = audit_prediction_lifecycle(
        [_stage()],
        [_result(result_id="result-1"), _result(result_id="result-2")],
    )
    assert "final_stage_without_unique_accepted_result:2" in audit["fixtures"][0]["findings"]


def test_superseded_results_do_not_break_reconciliation():
    audit = audit_prediction_lifecycle(
        [_stage()],
        [_result(result_id="result-old", superseded=True), _result(result_id="result-new")],
    )
    assert audit["summary"]["fixtures_violated"] == 0


def test_markdown_renders_summary():
    audit = audit_prediction_lifecycle([_stage()], [_result()])
    markdown = render_lifecycle_audit_markdown(audit)
    assert "No lifecycle violations found." in markdown
    audit_bad = audit_prediction_lifecycle(
        [_stage(predicted_at="2026-11-10T16:00:00Z")], [_result()]
    )
    markdown_bad = render_lifecycle_audit_markdown(audit_bad)
    assert "final_forecast_at_or_after_kickoff" in markdown_bad
