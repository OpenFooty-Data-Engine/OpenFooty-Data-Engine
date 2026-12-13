import json
from pathlib import Path


PACKET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21_event_context_v8.json"
)


def _case():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    return next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Oakleigh Cannons FC"
        and item["fixture"]["away_team_name"] == "Bayswater City SC"
    )


def test_oakleigh_bayswater_official_match_centre_has_exact_utc_context():
    case = _case()
    expected = "2026-11-21T04:00:00Z"
    for field in ("home_team", "away_team", "competition", "kickoff_utc"):
        evidence = case["field_results"][field]["evidence"][0]
        context = evidence["event_context"]
        assert context["competition"] == "Australian Championship"
        assert context["home_team"] == "Oakleigh Cannons"
        assert context["away_team"] == "Bayswater City"
        assert context["kickoff_utc"] == expected
        assert evidence["source_family_id"] == "unresolved:australian-championship"
        assert evidence["independence_status"] == "unknown"


def test_oakleigh_bayswater_team_name_variants_are_explicit_and_event_gated():
    case = _case()
    home = case["field_results"]["home_team"]["evidence"][0]["identity_resolution"]
    away = case["field_results"]["away_team"]["evidence"][0]["identity_resolution"]
    assert home["canonical_name"] == "Oakleigh Cannons FC"
    assert home["alias_names"] == ["Oakleigh Cannons"]
    assert away["canonical_name"] == "Bayswater City SC"
    assert away["alias_names"] == ["Bayswater City"]
    assert home["basis_url"].startswith("https://")
    assert away["basis_url"].startswith("https://")


def test_oakleigh_bayswater_country_and_snapshot_status_remain_uncertain():
    case = _case()
    assert case["field_results"]["country"]["outcome"] == "uncertain"
    assert case["field_results"]["status"]["outcome"] == "uncertain"
    assert "does not itself explicitly state the country" in (
        case["field_results"]["country"]["evidence"][0]["observation_note"]
    )
    assert "captured on 20 November" in (
        case["field_results"]["status"]["evidence"][0]["observation_note"]
    )
