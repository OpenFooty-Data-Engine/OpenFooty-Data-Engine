import json
from pathlib import Path


def test_player_availability_snapshot_audit_preserves_unknowns_and_staleness():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/datasportsapi_player_availability_snapshot_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["decision"] == "PASS_SINGLE_SNAPSHOT_COVERAGE_ONLY"
    assert audit["summary"]["squad_snapshots"] == 14
    assert audit["summary"]["players"] == 403
    assert audit["summary"]["unique_provider_player_ids"] == 403
    assert audit["summary"]["players_with_listed_injury"] == 34
    assert audit["summary"]["players_without_listed_injury"] == 369
    assert audit["summary"]["injury_status_counts"] == {"out": 29, "dayToDay": 5}
    assert audit["summary"]["injury_records_with_since"] == 34
    assert audit["summary"]["injury_records_with_expected_return"] == 34
    assert audit["summary"]["injury_records_with_updated_at"] == 34
    assert audit["summary"]["injury_updates_older_than_7_days"] == 17
    assert audit["summary"]["injury_updates_older_than_14_days"] == 6
    assert len(audit["teams"]) == 14
    assert len(audit["injury_records"]) == 34
    assert len(audit["suspension_records"]) == 1
    assert all(team["raw_hash_verified"] and len(team["sha256"]) == 64 for team in audit["teams"])
    assert audit["model_readiness"] == {
        "player_availability_feature_ready": False,
        "team_impact_score_ready": False,
        "training": False,
        "prediction": False,
    }
