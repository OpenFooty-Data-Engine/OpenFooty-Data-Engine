from __future__ import annotations

from openfooty.data_pipeline_consistency import evaluate_source


def control(status="DOWNSTREAM_USE_APPROVED", enabled=True):
    return {"status": status, "enabled": enabled}


def matrix(status="DOWNSTREAM_USE_APPROVED", canonical=True):
    return {
        "control": {"status": status},
        "implementation": {"canonical_ingestion": canonical},
    }


def test_matrix_stale_flag_is_reported_when_canonical_rows_exist():
    row = evaluate_source(
        "espn",
        control=control(),
        matrix=matrix(canonical=False),
        canonical={"match_statistics": 10},
    )
    assert row["verdict"] == "MATRIX_STALE_CANONICAL_FLAG"


def test_approved_source_without_canonical_rows_is_reported():
    row = evaluate_source(
        "pitchapi",
        control=control(),
        matrix=matrix(canonical=True),
        canonical={},
    )
    assert row["verdict"] == "APPROVED_NO_CANONICAL_ROWS"


def test_canonical_rows_without_control_approval_are_reported():
    row = evaluate_source(
        "cornerflick",
        control=control(status="QUARANTINE_ONLY"),
        matrix=matrix(canonical=True),
        canonical={"match_statistics": 10},
    )
    assert row["verdict"] == "CANONICAL_ROWS_WITHOUT_CONTROL_APPROVAL"


def test_blocked_source_without_rows_is_consistent():
    row = evaluate_source(
        "statsbomb",
        control=control(status="TECHNICAL_TEST_ONLY"),
        matrix=matrix(status="TECHNICAL_TEST_ONLY", canonical=False),
        canonical={},
    )
    assert row["verdict"] == "CONSISTENT_BLOCKED"


def test_approved_and_canonical_with_rows_is_consistent():
    row = evaluate_source(
        "openfootball",
        control=control(),
        matrix=matrix(canonical=True),
        canonical={"fixtures": 10, "results": 8},
    )
    assert row["verdict"] == "CONSISTENT"


def test_source_missing_from_matrix_is_explicit():
    row = evaluate_source(
        "new-source",
        control=control(),
        matrix=None,
        canonical={},
    )
    assert row["verdict"] == "SOURCE_NOT_IN_MATRIX"


def test_quarantine_source_with_matrix_canonical_flag_is_a_disagreement():
    row = evaluate_source(
        "football-data-org",
        control=control(status="QUARANTINE_ONLY"),
        matrix=matrix(status="QUARANTINE_ONLY", canonical=True),
        canonical={},
    )
    assert row["verdict"] == "MATRIX_CONTROL_DISAGREEMENT"
