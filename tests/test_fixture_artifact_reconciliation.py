from openfooty.fixture_artifact_reconciliation import (
    normalize_team_name,
    reconcile_records,
)


def _football_data(**overrides):
    row = {
        "provider_event_id": "fd-1",
        "target_competition": "Premier League",
        "kickoff_utc": "2026-12-01T19:00:00Z",
        "home_team": "Arsenal FC",
        "away_team": "Chelsea FC",
        "lifecycle_raw": "TIMED",
    }
    return {**row, **overrides}


def _openfootball(**overrides):
    row = {
        "fixture_id": "of-1",
        "competition_id": "eng-pl",
        "date": "2026-12-01",
        "home_team": "Arsenal FC",
        "away_team": "Chelsea FC",
        "kickoff_time_local": "19:00",
        "kickoff_timezone": "",
        "lifecycle": "unknown",
    }
    return {**row, **overrides}


def test_name_normalization_handles_unicode_and_punctuation():
    assert normalize_team_name("Atlético de Madrid") == "atletico de madrid"
    assert normalize_team_name("Brighton & Hove Albion") == "brighton hove albion"


def test_match_remains_candidate_when_timezone_and_lifecycle_are_unknown():
    report = reconcile_records(
        [_football_data()],
        [_openfootball()],
        start_date="2026-12-01",
        end_date="2026-12-01",
    )
    assert report["matching"]["candidate_matches"] == 1
    pair = report["candidate_pairs"][0]
    assert pair["candidate_only"] is True
    assert pair["kickoff_equivalence"] == "not_comparable_missing_openfootball_timezone"
    assert pair["openfootball_lifecycle"] == "unknown"
    assert report["interpretation"]["timezone_inferred"] is False
    assert report["interpretation"]["lifecycle_inferred"] is False


def test_wrong_ordered_team_pair_does_not_match():
    report = reconcile_records(
        [_football_data()],
        [_openfootball(home_team="Chelsea FC", away_team="Arsenal FC")],
        start_date="2026-12-01",
        end_date="2026-12-01",
    )
    assert report["matching"]["candidate_matches"] == 0
    assert report["matching"]["unmatched_football_data_records"] == 1


def test_duplicate_candidate_keys_are_held_as_ambiguous():
    report = reconcile_records(
        [_football_data(), _football_data(provider_event_id="fd-2")],
        [_openfootball()],
        start_date="2026-12-01",
        end_date="2026-12-01",
    )
    assert report["matching"]["candidate_matches"] == 0
    assert report["matching"]["ambiguous_football_data_records"] == 2
