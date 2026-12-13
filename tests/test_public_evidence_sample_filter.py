from openfooty.public_evidence_sample_filter import filter_evidence_packet


def sample_row(event_id="1"):
    return {
        "event_id": event_id,
        "home_team_name": "Home FC",
        "away_team_name": "Away FC",
        "tournament_name": "Premier Division",
        "kickoff_utc": "2026-11-21T14:00:00Z",
    }


def case(home="Home FC"):
    return {
        "fixture": {
            "home_team_name": home,
            "away_team_name": "Away FC",
            "tournament_name": "Premier Division",
            "date_utc": "2026-11-21",
        },
        "field_results": {"home_team": {"outcome": "match", "evidence": []}},
    }


def test_filter_preserves_matched_cases_and_reports_unmatched_without_joining():
    packet = {"schema_version": 1, "cases": [case(), case("Other FC")]}
    filtered, report = filter_evidence_packet({"sample": [sample_row()]}, packet)
    assert filtered["cases"] == [case()]
    assert report["input_case_count"] == 2
    assert report["matched_case_count"] == 1
    assert report["unmatched_case_count"] == 1
    assert report["unmatched_cases"][0]["reason"] == "NOT_IN_REPLICATED_SAMPLE"


def test_filter_rejects_ambiguous_sample_identity():
    import pytest
    with pytest.raises(ValueError, match="ambiguously"):
        filter_evidence_packet({"sample": [sample_row("1"), sample_row("2")]}, {"cases": [case()]})
