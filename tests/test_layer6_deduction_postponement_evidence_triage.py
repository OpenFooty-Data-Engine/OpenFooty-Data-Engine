import json
from pathlib import Path


def test_layer6_deduction_and_postponement_evidence_is_row_level_and_scoped():
    root = Path(__file__).parents[1]
    report = json.loads(
        (
            root
            / "data/verification/layer6_deduction_postponement_evidence_triage_2026-12-01.json"
        ).read_text(encoding="utf-8")
    )

    assert report["scope"]["mode"] == "OFFLINE_RETAINED_EVIDENCE_ONLY"
    assert report["scope"]["provider_requests"] == 0
    assert report["decision"] == "ROW_LEVEL_EVENT_IDENTIFICATION_COMPLETE_OFFICIAL_IMPACT_ADJUDICATION_PARTIAL"

    deductions = {item["id"]: item for item in report["points_deduction_findings"]}
    everton = deductions["11footy-everton-2023-24"]
    forest = deductions["11footy-nottingham-forest-2023-24"]
    assert [event["points_delta_to_deducted_total"] for event in everton["ledger_events"]] == [10, -4, 2]
    assert everton["net_points_deducted"] == 8
    assert everton["arithmetic_check"]["exact"] is True
    assert everton["final_standings_row"]["points"] == 40
    assert forest["net_points_deducted"] == 4
    assert forest["arithmetic_check"]["exact"] is True
    assert forest["final_standings_row"]["points"] == 32
    assert deductions["serie-b-juve-stabia-2026-27"]["deduction_points"] == 4

    postponed = report["postponement_findings"][0]
    assert postponed["fixture_count"] == 9
    assert postponed["competition"] == "Saudi Pro League"
    assert postponed["original_kickoff_utc"] == "2026-11-20T17:00:00Z"
    assert len({item["provider_event_id"] for item in postponed["fixtures"]}) == 9
    assert all(item["provider_event_id"] for item in postponed["fixtures"])

    safeguards = report["safeguards"]
    assert safeguards["raw_observations_modified"] is False
    assert safeguards["canonical_standings_written"] is False
    assert safeguards["prediction_enabled"] is False
    assert safeguards["model_weights_changed"] is False
