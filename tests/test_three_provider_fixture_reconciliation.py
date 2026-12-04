from openfooty.three_provider_fixture_reconciliation import (
    compare_pair,
    normalize_candidate,
    normalize_strict,
)
from datetime import datetime, timezone

def normalize_datetime_to_iso(dt):
    """Normalizes a datetime object to a timezone-aware ISO-8601 string (UTC)."""
    if dt.tzinfo is None or dt.tzinfo.utcoffset(dt) is None:
        # Assume naive timestamps in tests should be treated as UTC for strict comparison if no TZ is present
        return dt.replace(tzinfo=timezone.utc).isoformat().replace('+00:00', 'Z')
    return dt.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')

def test_strict_normalization_only_folds_accents_and_punctuation():
    assert normalize_strict("Atlético de Madrid") == "atletico de madrid"
    assert normalize_strict("Brighton & Hove Albion") == "brighton hove albion"
    assert normalize_strict("Manchester Utd") != normalize_strict("Manchester United")


def test_candidate_normalization_is_explicitly_separate():
    assert normalize_candidate("Manchester United FC") == "manchester united"
    assert normalize_candidate("Real Betis") == "betis"


def test_strict_pair_match_requires_ordered_teams_and_date():
    # Convert naive datetime objects to timezone-aware ISO strings at the test boundary
    start_time_dt = datetime(2026, 11, 29, 15, 0, 0)
    start_time_iso = normalize_datetime_to_iso(start_time_dt)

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
    # Convert naive datetime objects to timezone-aware ISO strings at the test boundary
    start_time_dt = datetime(2026, 11, 29, 15, 0, 0)
    start_time_iso = normalize_datetime_to_iso(start_time_dt)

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
