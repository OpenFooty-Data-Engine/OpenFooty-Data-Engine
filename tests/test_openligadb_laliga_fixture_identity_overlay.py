import json
from pathlib import Path


OVERLAY_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "corrections"
    / "openligadb_laliga_fixture_identity_overlay_2026-11-24.json"
)


def test_laliga_identity_overlay_classifies_provider_rows_without_permission_gate():
    overlay = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))

    assert overlay["provider"]["provider_rows"] == 380
    assert overlay["summary"]["roster_match_fixture_count"] == 240
    assert overlay["summary"]["out_of_roster_fixture_count"] == 140
    assert len(overlay["out_of_roster_provider_event_ids"]) == 140
    assert len(set(overlay["out_of_roster_provider_event_ids"])) == 140
    assert overlay["fixture_statuses"]["roster_match"] == "ROSTER_MATCH"
    assert overlay["fixture_statuses"]["out_of_roster"] == "OUT_OF_ROSTER_TEAM"
    assert overlay["model_feature_handling"]["raw_observations_preserved"] is True
    assert overlay["model_feature_handling"]["no_time_imputation"] is True
    assert "permission" in overlay["fixture_statuses"]["semantics"].lower()
    assert "allowed_operations" not in overlay

    assert overlay["identity_outcome_counts"] == {
        "PROVISIONAL_EREDIVISIE_CANDIDATE": 1,
        "SCHEDULE_PAIRING_MISMATCH": 11,
        "UNRESOLVED_OTHER_COMPETITION": 127,
        "WRONG_LALIGA_FIXTURE_IDENTITY": 1,
    }
    outcomes = overlay["fixture_identity_outcomes"]
    assert len(outcomes) == 140
    assert len({str(row["source_event_id"]) for row in outcomes}) == 140
    assert next(row for row in outcomes if row["source_event_id"] == 85382)[
        "classification"
    ] == "WRONG_LALIGA_FIXTURE_IDENTITY"
    assert next(row for row in outcomes if row["source_event_id"] == 85670)[
        "classification"
    ] == "PROVISIONAL_EREDIVISIE_CANDIDATE"

    reference = overlay["reference_only_additions"]
    assert reference["count"] == 140
    assert reference["explicit_local_kickoff_times"] == 32
    assert reference["date_only_rows"] == 108
    assert reference["status"] == "REFERENCE_ONLY_CANDIDATE"
