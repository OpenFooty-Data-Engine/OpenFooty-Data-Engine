from openfooty.audit import _fixture_result_errors
from openfooty.fixture_status_reconciliation import (
    FixtureStatusConflict,
    reconcile_fixture_statuses,
)


def _fixture(fixture_id="fixture-1", status="unknown"):
    return {"fixture_id": fixture_id, "status": status}


def _result(fixture_id="fixture-1", status="final"):
    return {
        "fixture_id": fixture_id,
        "result_status": status,
        "home_score": "2",
        "away_score": "1",
    }


def test_final_result_promotes_unresolved_fixture_status():
    report = reconcile_fixture_statuses(
        [_fixture()],
        [_result()],
    )
    assert report["fixtures"][0]["status"] == "completed"
    assert report["fixtures"][0]["record_hash"] == ""
    assert report["summary"]["fixtures_updated"] == 1
    assert report["changes"][0]["result_status"] == "final"


def test_non_final_or_incomplete_result_does_not_change_status():
    report = reconcile_fixture_statuses(
        [_fixture()],
        [{"fixture_id": "fixture-1", "result_status": "final", "home_score": "", "away_score": "1"}],
    )
    assert report["fixtures"][0]["status"] == "unknown"
    assert report["summary"]["fixtures_updated"] == 0


def test_terminal_status_conflict_fails_closed():
    try:
        reconcile_fixture_statuses([_fixture(status="cancelled")], [_result()])
    except FixtureStatusConflict as error:
        assert "fixture-1" in str(error)
    else:
        raise AssertionError("expected FixtureStatusConflict")


def test_audit_accepts_completed_as_a_final_fixture_status():
    errors = _fixture_result_errors(
        [{"fixture_id": "fixture-1", "status": "completed"}],
        {"fixture-1": _result()},
    )
    assert errors == []


def test_audit_rejects_a_result_on_a_non_final_fixture():
    errors = _fixture_result_errors(
        [{"fixture_id": "fixture-1", "status": "scheduled"}],
        {"fixture-1": _result()},
    )
    assert errors == ["Fixture fixture-1 has a result but is not finished"]
