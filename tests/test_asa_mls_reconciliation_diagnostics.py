from datetime import date

from scripts.asa_mls_reconciliation_diagnostics import (
    aggregate_conflicts,
    classify_ambiguous,
    norm,
    parse_reference_text,
)


def test_normalization_is_stable_and_not_fuzzy():
    assert norm("St. Louis CITY SC") == "st louis city sc"
    assert norm("LA Galaxy") != norm("Los Angeles FC")


def test_reference_parser_extracts_date_and_score():
    rows, failures = parse_reference_text("Sat Mar 15 2025\nAustin FC v Portland Timbers 2-1\n", 2025)
    assert failures == 0
    assert len(rows) == 1
    assert rows[0]["day"] == date(2025, 3, 15)
    assert rows[0]["score"] == (2, 1)


def test_ambiguous_duplicate_source_rows_are_classified():
    candidate = {"day": date(2025, 3, 1), "score": (1, 0), "home": "a", "away": "b"}
    assert classify_ambiguous(date(2025, 3, 1), [candidate, candidate.copy()], set()) == "duplicate_source_rows"


def test_ambiguous_same_day_pairings_are_classified():
    one = {"day": date(2025, 3, 1), "score": (1, 0), "home": "a", "away": "b"}
    two = {"day": date(2025, 3, 1), "score": (2, 0), "home": "a", "away": "b"}
    assert classify_ambiguous(date(2025, 3, 1), [one, two], set()) == "repeated_same_day_pairings"


def test_conflict_aggregation_never_emits_raw_team_names_or_dates():
    rows = [
        {"season": "2025", "home": "private home", "away": "private away", "date_bucket": "2025-03", "asa_home": 1, "asa_away": 0},
        {"season": "2025", "home": "private home", "away": "private away", "date_bucket": "2025-03", "asa_home": 2, "asa_away": 0},
    ]
    result = aggregate_conflicts(rows)
    assert len(result) == 1
    assert result[0]["conflict_count"] == 2
    assert "private home" not in str(result)
    assert "2025-03-01" not in str(result)
