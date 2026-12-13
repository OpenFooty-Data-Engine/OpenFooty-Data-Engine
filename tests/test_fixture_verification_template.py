import pytest

from openfooty.fixture_verification_template import build_verification_template


def test_template_includes_all_six_provider_values_and_pending_outcomes():
    manifest = {
        "sample": [{
            "event_id": "private-1",
            "home_team_name": "Home FC",
            "away_team_name": "Away FC",
            "tournament_name": "League",
            "unique_tournament_name": "League",
            "country_name": "Kenya",
            "country_alpha2": "KE",
            "kickoff_utc": "2026-11-21T12:00:00Z",
            "status": "notstarted",
        }]
    }
    record = build_verification_template(manifest)[0]
    assert set(record["field_results"]) == {
        "home_team", "away_team", "competition", "country", "kickoff_utc", "status"
    }
    assert record["field_results"]["home_team"]["provider_value"] == {
        "home_team_name": "Home FC"
    }
    assert record["field_results"]["competition"]["provider_value"] == {
        "tournament_name": "League",
        "unique_tournament_name": "League",
    }
    assert all(
        field["outcome"] == "not_checked" and field["evidence"] == []
        for field in record["field_results"].values()
    )


def test_template_rejects_duplicate_or_missing_event_ids():
    with pytest.raises(ValueError, match="missing or duplicate event_id"):
        build_verification_template({"sample": [{"event_id": "1"}, {"event_id": "1"}]})
