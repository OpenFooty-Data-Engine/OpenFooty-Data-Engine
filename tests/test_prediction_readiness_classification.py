from openfooty.prediction_readiness_classification import (
    classify_diagnostics,
    classify_fixture,
)


def _assessment(
    fixture_id="fixture-1",
    competition_id="eng.1",
    prediction_ready=True,
    primary_blocker="",
    secondary_blockers=None,
    missing_inputs=None,
):
    return {
        "fixture_id": fixture_id,
        "competition_id": competition_id,
        "prediction_ready": prediction_ready,
        "primary_blocker": primary_blocker,
        "secondary_blockers": secondary_blockers or [],
        "missing_inputs": missing_inputs or [],
    }


def test_ready_fixture_is_classified_ready():
    result = classify_fixture(_assessment())
    assert result["classification"] == "READY"
    assert result["blocked_reason"] is None
    assert result["explanations"][0]["code"] == "READY"


def test_ready_with_approved_limitation():
    result = classify_fixture(_assessment(), approved_limitations=["HISTORY_BELOW_TEN"])
    assert result["classification"] == "READY_WITH_APPROVED_LIMITATIONS"
    assert result["approved_limitations"] == ["HISTORY_BELOW_TEN"]


def test_blocked_fixture_reports_precise_reasons():
    result = classify_fixture(
        _assessment(
            prediction_ready=False,
            primary_blocker="INSUFFICIENT_HISTORY",
            secondary_blockers=["MISSING_VENUE"],
        )
    )
    assert result["classification"] == "BLOCKED"
    codes = [entry["code"] for entry in result["explanations"]]
    assert "INSUFFICIENT_HISTORY" in codes
    assert "MISSING_VENUE" in codes
    assert any("history" in entry["explanation"] for entry in result["explanations"])
    assert result["blocked_reason"] == "INSUFFICIENT_HISTORY"


def test_away_statistics_blocker_preferred_when_marked_missing():
    result = classify_fixture(
        _assessment(
            prediction_ready=False,
            missing_inputs=["AWAY_INSUFFICIENT_STATISTICS"],
            primary_blocker="",
        )
    )
    assert result["classification"] == "BLOCKED"
    assert result["explanations"][0]["code"] == "AWAY_INSUFFICIENT_STATISTICS"


def test_all_core_inputs_false_is_blocked():
    assessment = _assessment(prediction_ready=False, primary_blocker="")
    assessment["all_core_inputs_ready"] = False
    result = classify_fixture(assessment)
    assert result["classification"] == "BLOCKED"
    assert "ALL_CORE_INPUTS_READY_FALSE" in [e["code"] for e in result["explanations"]]


def test_blocked_recovery_hints_present():
    result = classify_fixture(
        _assessment(prediction_ready=False, primary_blocker="INSUFFICIENT_HISTORY")
    )
    assert result["explanations"][0]["recovery_hint"].startswith("collect-football-data")


def test_classify_diagnostics_aggregates_counts_and_is_read_only():
    batch = classify_diagnostics(
        [
            _assessment("f1"),
            _assessment("f2", prediction_ready=False, primary_blocker="MISSING_TIMEZONE"),
            _assessment("f3"),
        ],
        approved_limitations_by_fixture={"f3": ["SHORT_HISTORY"]},
    )
    assert batch["summary"]["READY"] >= 1
    assert batch["summary"]["READY_WITH_APPROVED_LIMITATIONS"] == 1
    assert batch["summary"]["BLOCKED"] == 1
    assert batch["boundaries"]["rows_written"] is False
    assert batch["boundaries"]["classification_impacted_production"] is False
