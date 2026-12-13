from openfooty.three_provider_fixture_reconciliation import (
    compare_pair,
    normalize_candidate,
    normalize_strict,
)
from datetime import datetime, timezone

def normalize_dt_to_iso(dt_obj):
    """Normalizes datetime object to timezone-aware ISO-8601 string. Raises ValueError if naive."""
    if dt_obj.tzinfo is None or dt_obj.tzinfo.utcoffset(dt_obj) is None:
        raise ValueError("Datetime object must be timezone-aware.")
    return dt_obj.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')

def test_strict_normalization_only_folds_accents_and_punctuation():
    assert normalize_strict("Atlético de Madrid") == "atletico de madrid"
    assert normalize_strict("Brighton & Hove Albion") == "brighton hove albion"
    assert normalize_strict("Manchester Utd") != normalize_strict("Manchester United")


def test_candidate_normalization_is_explicitly_separate():
    assert normalize_candidate("Manchester United FC") == "manchester united"
    assert normalize_candidate("Real Betis") == "betis"


def test_candidate_pair_rejection_for_naive_vs_utc_time():
    # Test case: One provider uses a genuinely naive string, the other uses explicit UTC.
    # They should not match under strict comparison because the time representations are incomparable without explicit timezone context.
    naive_time_str = "2026-11-29 15:00:00"
    utc_time_str = "2026-11-29T15:00:00Z"

    left = [{
        "league": "epl",
        "start_time": naive_time_str, # Naive string input
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": utc_time_str, # Explicit UTC string input
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    # Assert strict rejection due to incomparable time formats
    assert report["strict_normalized"]["candidate_pairs"] == 0
    assert report["strict_normalized"]["exact_time_matches"] == 0


def test_strict_pair_match_requires_ordered_teams_and_date():
    # Use explicit UTC timestamp string for both inputs to satisfy requirement (2)
    start_time_aware = datetime(2026, 11, 29, 15, 0, 0, tzinfo=timezone.utc)
    start_time_iso = start_time_aware.isoformat().replace('+00:00', 'Z')

    left = [{
        "league": "epl",
        "start_time": start_time_iso,
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": start_time_iso,
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 1
    assert report["strict_normalized"]["exact_time_matches"] == 1


def test_reversed_teams_do_not_match():
    # Use explicit UTC timestamp string for both inputs to satisfy requirement (2)
    start_time_aware = datetime(2026, 11, 29, 15, 0, 0, tzinfo=timezone.utc)
    start_time_iso = start_time_aware.isoformat().replace('+00:00', 'Z')

    left = [{
        "league": "epl",
        "start_time": start_time_iso,
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": start_time_iso,
        "home_team": "Liverpool",
        "away_team": "Everton",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 0
    assert report["heuristic_candidate_only"]["candidate_pairs"] == 0
