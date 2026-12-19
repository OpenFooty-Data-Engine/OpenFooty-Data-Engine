import json
from pathlib import Path


def test_layer4_completion_checklist_records_open_requirements():
    path = (
        Path(__file__).resolve().parents[1]
        / "docs/LAYER4_COMPLETION_CHECKLIST.md"
    )
    text = path.read_text(encoding="utf-8")
    assert "Status: IN PROGRESS" in text
    assert "Upcoming fixtures collected from verified sources" in text
    assert "Source provenance preserved" in text
    assert "Conflicting kickoff information flagged" in text
    assert "AFCON 2027" in text
    assert "Matchday 24" in text
    assert "Football.TXT" in text
    assert "11footy" in text
    assert "11/11" in text
    assert "51 kickoff differences" in text
    assert "55 status gaps" in text
    assert "all five source files" in text
    assert "917 future-date candidates" in text
    assert "No permission requests or third-party outreach are sent." in text



def test_thesportsdb_is_approved_with_scope_exclusions():
    root = Path(__file__).resolve().parents[1]
    controls = json.loads(
        (root / "config/source_controls.json").read_text(encoding="utf-8")
    )
    source = controls["sources"]["thesportsdb"]
    assert source["status"] == "DOWNSTREAM_USE_APPROVED"
    assert source["enabled"] is True
    assert source["rights_status"] == "PROJECT_OWNER_APPROVED_2026-12-19"
    assert source["activity_permissions"]["technical_evaluation"] is True
    assert source["activity_permissions"]["training"] is True
    assert source["activity_permissions"]["prediction"] is True
    from openfooty.source_control import operation_is_allowed
    assert operation_is_allowed("thesportsdb", "technical_evaluation")
    assert operation_is_allowed("thesportsdb", "canonical_ingestion")
    assert not operation_is_allowed("thesportsdb", "training")
    assert not operation_is_allowed("thesportsdb", "prediction")
    assert "allowed_operations" not in source
    assert "UPSTREAM_LINEAGE_UNRESOLVED" in source["notes"]
    assert "API_FOOTBALL_UPSTREAM_RIGHTS_UNRESOLVED" in source["notes"]

    matrix = json.loads(
        (root / "docs/source_capability_matrix.v2.json").read_text(encoding="utf-8")
    )
    evidence = next(
        item for item in matrix["sources"] if item["source_id"] == "thesportsdb"
    )["observed_evidence"]
    premier_league = evidence["premier_league_2026_27"]
    assert premier_league["events_returned"] == 1
    assert premier_league["event_id"] == "2494106"
    assert premier_league["timezone_offset_or_identifier"] is None
    assert evidence["provenance_warning"].find("upstream rights schedule") >= 0
    assert "https://api-sports.io/terms" in next(
        item for item in matrix["sources"] if item["source_id"] == "thesportsdb"
    )["evidence_refs"]



def test_openfootball_epl_official_schedule_reconciliation_is_aggregate_and_flags_conflicts():
    root = Path(__file__).resolve().parents[1]
    matrix = json.loads(
        (root / "docs/source_capability_matrix.v2.json").read_text(encoding="utf-8")
    )
    evidence = next(
        item for item in matrix["sources"] if item["source_id"] == "openfootball"
    )["observed_evidence"]["official_epl_schedule_reconciliation_2026_11_23"]
    assert evidence["openfootball_fixture_rows"] == 380
    assert evidence["ordered_pairings_matched"] == 380
    assert evidence["unambiguous_date_comparisons"] == 379
    assert evidence["date_differences"] == 46
    assert evidence["explicit_same_date_kickoff_matches"] == 67
    assert evidence["explicit_same_date_kickoff_differences"] == 0
    assert evidence["official_duplicate_ordered_pairing"]["count"] == 1
    assert evidence["canonical_ingestion_performed"] is False
    assert evidence["prediction_use_performed"] is False
    assert "No fixture-level official page payload" in evidence["limitations"][2]



def test_layer4_alternative_source_screen_does_not_activate_unqualified_providers():
    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "diagnostics/layer4_alternative_source_screen_2026-11-23.json").read_text(
            encoding="utf-8"
        )
    )
    assert report["no_api_requests_made"] is True
    assert report["no_account_or_token_created"] is True
    candidates = {item["source_id"]: item for item in report["candidates"]}
    assert candidates["api-ninjas"]["layer4_decision"] == "NOT_ELIGIBLE_FREE_TIER_NO_STORAGE"
    assert candidates["api-ninjas"]["data_caching_storing_allowed"] is False
    assert candidates["football-data.org"]["layer4_decision"] == "DISCOVERY_ONLY_RIGHTS_UNVERIFIED"
    assert candidates["sportmonks"]["layer4_decision"] == "DISCOVERY_ONLY_ENTITLEMENT_AND_UPSTREAM_RIGHTS_UNVERIFIED"
