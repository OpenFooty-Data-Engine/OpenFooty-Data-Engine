import json
from datetime import datetime
from pathlib import Path


PACKET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21_event_context_v5.json"
)


def test_fkf_sportpesa_sponsor_alias_case_is_exactly_joinable():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    matches = [
        case for case in packet["cases"]
        if case["fixture"]["home_team_name"] == "Mombasa United FC"
        and case["fixture"]["away_team_name"] == "Ulinzi Stars"
        and case["fixture"]["tournament_name"] == "Premier League"
        and case["fixture"]["date_utc"] == "2026-11-21"
    ]
    assert len(matches) == 1
    case = matches[0]

    expected_url = (
        "https://footballkenya.org/sportpesa-league/match/"
        "mombasa-united-vs-ulinzi-stars-21-nov-2026"
    )
    for field_result in case["field_results"].values():
        assert len(field_result["evidence"]) == 1
        evidence = field_result["evidence"][0]
        assert evidence["source_id"] == "sportpesa-league"
        assert evidence["source_family_id"] == "unresolved:sportpesa-league"
        assert evidence["url"] == expected_url
        assert evidence["independence_status"] == "unknown"
        datetime.fromisoformat(evidence["retrieved_at_utc"].replace("Z", "+00:00"))
        context = evidence["event_context"]
        assert context["kickoff_utc"] == "2026-11-21T12:00:00Z"
        assert context["home_team"] == "Mombasa United"
        assert context["away_team"] == "Ulinzi Stars"
        assert context["competition_alias_basis"]


def test_fkf_sponsor_alias_claim_covers_existing_competition_labels():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mombasa United FC"
        and item["fixture"]["away_team_name"] == "Ulinzi Stars"
    )
    competition_evidence = case["field_results"]["competition"]["evidence"][0]
    claim = competition_evidence["identity_resolution"]
    assert claim["relationship"] == "sponsor_alias"
    assert claim["canonical_name"] == "FKF Kenyan Premier League"
    assert set(claim["alias_names"]) == {
        "SportPesa League 2026/27",
        "SportPesa League 2026/27, Matchweek 8",
    }
    assert claim["basis_url"].startswith("https://")
    assert competition_evidence["observed_value"] == (
        "SportPesa League 2026/27, Matchweek 8"
    )


def test_fkf_home_team_short_name_is_explicitly_mapped():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mombasa United FC"
        and item["fixture"]["away_team_name"] == "Ulinzi Stars"
    )
    claim = case["field_results"]["home_team"]["evidence"][0]["identity_resolution"]
    assert claim["canonical_name"] == "Mombasa United FC"
    assert claim["alias_names"] == ["Mombasa United"]
    assert claim["basis_url"].startswith("https://")
