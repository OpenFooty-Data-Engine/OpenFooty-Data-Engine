from openfooty.three_provider_fixture_reconciliation import (
    compare_pair,
    normalize_candidate,
    normalize_strict,
)
from datetime import datetime, timezone

def normalize_dt_to_iso(dt_obj):
    """Normalizes datetime object to timezone-aware ISO-8601 string."""
    if dt_obj.tzinfo is None or dt_obj.tzinfo.utcoffset(dt_obj) is None:
        # Assume UTC if naive, as per strict contract requirement for comparison
        return dt_obj.replace(tzinfo=timezone.utc).isoformat().replace('+00:00', 'Z')
    return dt_obj.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')

def test_strict_normalization_only_folds_accents_and_punctuation():
    assert normalize_strict("Atlético de Madrid") == "atletico de madrid"
    assert normalize_strict("Brighton & Hove Albion") == "brighton hove albion"
    assert normalize_strict("Manchester Utd") != normalize_strict("Manchester United")


def test_candidate_normalization_is_explicitly_separate():
    assert normalize_candidate("Manchester United FC") == "manchester united"
    assert normalize_candidate("Real Betis") == "betis"


def test_naive_vs_utc_reconciliation_rejects_mismatch():
    # Test case: One provider uses a genuinely naive string, the other uses explicit UTC.
    # Reconciliation logic must reject this as incomparable, resulting in zero matches.
    naive_time_str = "2026-11-29 15:00:00"
    utc_time_str = "2026-11-29T15:00:00Z"

    # Left provider provides naive string (must be handled by comparison logic as incomparable)
    left = [{
        "league": "epl",
        "start_time": naive_time_str, # Naive string input
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    # Right provider provides explicit UTC string
    right = [{
        "target_competition": "Premier League",
        "kickoff_utc": utc_time_str,
        "home_team": "Everton",
        "away_team": "Liverpool",
    }]
    report = compare_pair("api_ninjas", left, "football_data", right)
    assert report["strict_normalized"]["candidate_pairs"] == 0
    assert report["strict_normalized"]["exact_time_matches"] == 0


def test_strict_pair_match_requires_ordered_teams_and_date():
    # Convert naive datetime to timezone-aware ISO string at test boundary
    start_time_naive = datetime(2026, 11, 29, 15, 0, 0)
    start_time_iso = normalize_dt_to_iso(start_time_naive)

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
    # Convert naive datetime to timezone-aware ISO string at test boundary
    start_time_naive = datetime(2026, 11, 29, 15, 0, 0)
    start_time_iso = normalize_dt_to_iso(start_time_naive)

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
