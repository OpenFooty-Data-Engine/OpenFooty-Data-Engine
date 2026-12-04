from openfooty.three_provider_fixture_reconciliation import (
    compare_pair,
    normalize_candidate,
    normalize_strict,
)

def test_strict_normalization_only_folds_accents_and_punctuation():
    assert normalize_strict("Atlético de Madrid") == "atletico de madrid"
    assert normalize_strict("Brighton & Hove Albion") == "brighton hove albion"
    assert normalize_strict("Manchester Utd") != normalize_strict("Manchester United")


def test_candidate_normalization_is_explicitly_separate():
    assert normalize_candidate("Manchester United FC") == "manchester united"
    assert normalize_candidate("Real Betis") == "betis"


def test_strict_pair_match_requires_ordered_teams_and_date():
    left = [{
        "league": "epl",
        "start_time": "2026-11-29T15:00:00Z",
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": "2026-11-29T15:00:00Z",
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 1
    assert report["strict_normalized"]["exact_time_matches"] == 1


def test_reversed_teams_do_not_match():
    left = [{
        "league": "epl",
        "start_time": "2026-11-29T15:00:00Z",
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": "2026-11-29T15:00:00Z",
        "home_team": "Liverpool",
        "away_team": "Everton",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 0
    assert report["heuristic_candidate_only"]["candidate_pairs"] == 0


def test_utc_timestamp_handling():
    # Test explicit UTC match
    left = [{
        "league": "epl",
        "start_time": "2027-01-15T10:00:00Z",
        "home_team": "A",
        "away_team": "B",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": "2027-01-15T10:00:00Z",
        "home_team": "A",
        "away_team": "B",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 1
    assert report["strict_normalized"]["exact_time_matches"] == 1


def test_naive_timestamp_rejection():
    # Test naive timestamp (no Z or offset) should fail strict comparison
    left = [{
        "league": "epl",
        "start_time": "2027-01-15 10:00:00", # Naive
        "home_team": "A",
        "away_team": "B",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": "2027-01-15T10:00:00Z", # Explicit UTC
        "home_team": "A",
        "away_team": "B",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 0
    assert report["strict_normalized"]["exact_time_matches"] == 0


def test_football_charts_vs_native_timezone():
    # Test distinction: Football Charts contract time (UTC) vs native evidence (e.g., local time without explicit TZ in source)
    # Assuming 'football_data' provides a naive/local time string, while 'api_ninjas' provides UTC.
    left = [{
        "league": "epl",
        "start_time": "2027-01-15 15:00:00", # Native/Naive evidence (e.g., local time without TZ info)
        "home_team": "C",
        "away_team": "D",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": "2027-01-15T15:00:00Z", # Contract derived UTC
        "home_team": "C",
        "away_team": "D",
    }]
    # Strict comparison should fail if the naive time cannot be unambiguously mapped to the UTC standard without external TZ context.
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 0
    assert report["strict_normalized"]["exact_time_matches"] == 0
