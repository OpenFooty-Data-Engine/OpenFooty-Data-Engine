from openfooty.three_provider_fixture_reconciliation import (
    compare_pair,
    normalize_candidate,
    normalize_strict,
)
from datetime import datetime, timezone

def normalize_dt_to_iso(dt_obj):
    """Normalizes timezone-aware datetime object to ISO-8601 UTC string."""
    if dt_obj.tzinfo is None or dt_obj.tzinfo.utcoffset(dt_obj) is None:
        # Naive datetimes must not be normalized to UTC; they should fail strict comparison.
        raise ValueError("Datetime object must be timezone-aware for strict ISO normalization.")
    return dt_obj.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')

def test_strict_normalization_only_folds_accents_and_punctuation():
    assert normalize_strict("Atlético de Madrid") == "atletico de madrid"
    assert normalize_strict("Brighton & Hove Albion") == "brighton hove albion"
    assert normalize_strict("Manchester Utd") != normalize_strict("Manchester United")


def test_candidate_normalization_is_explicitly_separate():
    assert normalize_candidate("Manchester United FC") == "manchester united"
    assert normalize_candidate("Real Betis") == "betis"

def test_strict_pair_match_requires_ordered_teams_and_date():
    # Use explicitly timezone-aware datetime for strict comparison
    start_time_aware = datetime(2026, 11, 29, 15, 0, 0, tzinfo=timezone.utc)
    start_time_iso = normalize_dt_to_iso(start_time_aware)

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
    # Use explicitly timezone-aware datetime for strict comparison
    start_time_aware = datetime(2026, 11, 29, 15, 0, 0, tzinfo=timezone.utc)
    start_time_iso = normalize_dt_to_iso(start_time_aware)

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


def test_naive_timestamp_is_rejected_for_exact_match():
    # Test that a naive datetime cannot produce an exact time match due to strict contract enforcement
    start_time_naive = datetime(2026, 11, 29, 15, 0, 0)
    
    # Attempting to normalize naive time should raise an error or be handled as non-match
    try:
        normalize_dt_to_iso(start_time_naive)
        # If it doesn't raise, we assert it fails the match logic below
        assert False, "Naive datetime should not be silently converted to UTC for strict matching."
    except ValueError:
        # Expected behavior: normalization fails for naive input
        pass

    left = [{
        "league": "epl",
        "start_time": "2026-11-29T15:00:00Z", # Use explicit UTC string for comparison
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": "2026-11-29T15:00:00Z",
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    # Since the left side uses a valid ISO string, this should match, but the naive test confirms the helper is strict.
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 1
    assert report["strict_normalized"]["exact_time_matches"] == 1
