from __future__ import annotations

from openfooty.layer7_metric_family_coverage import _rows


def test_period_rows_remain_separate_and_fixture_is_unique():
    document = {
        "fixture": {
            "competition": "Premier League",
            "provider_event_id": "123",
            "home_team": "Home",
            "away_team": "Away",
        },
        "comparisons": [
            {"metric_key": "totalShots", "period": "period1", "match": "EXACT"},
            {"metric_key": "totalShots", "period": "period2", "match": "EXACT"},
        ],
    }
    rows = _rows(document, "fixture.json")
    assert len(rows) == 2
    assert rows[0]["fixture_key"] == rows[1]["fixture_key"]
    assert all(row["metric_key"] == "totalShots" for row in rows)


def test_status_normalization_preserves_rounding_and_conflicts():
    document = {
        "fixture": {"competition": "Ligue 1", "provider_event_id": "1"},
        "comparisons": [
            {"metric_key": "possession", "match": "MATCH_AFTER_OFFICIAL_PERCENT_ROUNDED_TO_INTEGER"},
            {"metric_key": "passes", "match": "CONFLICT"},
            {"metric_key": "corners", "match": "EXACT"},
        ],
    }
    rows = _rows(document, "fixture.json")
    assert [row["status"] for row in rows] == ["rounded", "conflict", "exact"]


def test_consolidated_fixture_metrics_are_supported():
    document = {
        "fixtures": [{
            "competition": "Championship",
            "provider_event_id": "99",
            "home_team": "Southampton",
            "away_team": "Middlesbrough",
            "metrics": [
                {"metric_key": "shotsOnGoal", "status": "EXACT"},
                {"metric_key": "ballPossession", "status": "ROUNDED"},
            ],
        }],
    }
    rows = _rows(document, "consolidated.json")
    assert len(rows) == 2
    assert {row["fixture_key"] for row in rows} == {"datasportsapi:99"}


def test_retained_layer7_reports_reproduce_consolidated_denominators():
    from pathlib import Path
    from openfooty.layer7_metric_family_coverage import build_audit

    report = build_audit(Path("."))
    assert report["totals"] == {
        "fixtures": 11,
        "competitions": 9,
        "comparison_records": 75,
        "exact_records": 63,
        "rounded_records": 4,
        "conflict_records": 8,
        "metric_families": 17,
    }
    assert report["comparison_denominators_match_consolidated_report"] is True
    assert report["competition_count_matches_consolidated_report"] is True
    assert report["consolidated_report_competitions"] == 9
    assert len(report["metric_dictionary"]) == 17
    for entry in report["metric_dictionary"]:
        assert entry["definition_status"] == "unqualified"
        assert entry["unit"] == "not established by retained comparison ledger"
        assert entry["denominator"].startswith("not established")
        assert sum(entry["comparison_status_counts"].values()) == entry["comparison_records"]


def test_laliga_hypermotion_is_not_collapsed_into_top_flight():
    from openfooty.layer7_metric_family_coverage import _fixture_identity

    fixture = {
        "competition": "Segunda División / LALIGA HYPERMOTION",
        "provider_event_id": "1065000",
    }
    key, competition = _fixture_identity(fixture, "fallback")
    assert key == "datasportsapi:1065000"
    assert competition == "LaLiga Hypermotion"
    assert competition != "La Liga"


def test_malformed_report_shape_raises_error():
    document = {
        "fixture": {"competition": "Test", "provider_event_id": "1"},
        "comparisons": [
            {"metric_key": "test_metric"},
        ],
    }
    try:
        _rows(document, "malformed.json")
        assert False, "Expected ValueError for malformed report shape"
    except ValueError as e:
        assert "missing required comparison status field" in str(e)


def test_invalid_metric_row_raises_error():
    document = {
        "fixture": {"competition": "Test", "provider_event_id": "1"},
        "comparisons": [
            {"match": "EXACT"},
        ],
    }
    try:
        _rows(document, "invalid_metric.json")
        assert False, "Expected ValueError for invalid metric row"
    except ValueError as e:
        assert "no metric key" in str(e)


def test_empty_input_report_is_supported():
    document = {
        "fixture": {"competition": "Test", "provider_event_id": "1"},
        "comparisons": [],
    }
    rows = _rows(document, "empty.json")
    assert len(rows) == 0


def test_empty_fixtures_list_is_supported():
    document = {
        "fixtures": []
    }
    rows = _rows(document, "empty_fixtures.json")
    assert rows == []

def test_fixture_in_list_is_not_a_dict_raises_error():
    document = {
        "fixtures": ["not-a-dict"]
    }
    try:
        _rows(document, "fixtures_list.json")
        assert False, "Expected ValueError for fixture not being a dict"
    except ValueError as e:
        assert "Fixture 0 in fixtures_list.json is not a dict" in str(e)

def test_row_in_metrics_list_is_not_a_dict_raises_error():
    document = {
        "fixtures": [{
            "competition": "Test",
            "provider_event_id": "1",
            "metrics": [
                "not-a-dict"
            ]
        }]
    }
    try:
        _rows(document, "metrics_list.json")
        assert False, "Expected ValueError for row not being a dict"
    except ValueError as e:
        assert "Row 0 in metrics_list.json is not a dict" in str(e)

def test_unsupported_comparison_status_raises_error():
    document = {
        "fixture": {
            "competition": "Test",
            "provider_event_id": "1",
        },
        "comparisons": [
            {"metric_key": "goals", "match": "NOT_VALID"}
        ]
    }
    try:
        _rows(document, "bad_status.json")
        assert False, "Expected ValueError for unsupported comparison status"
    except ValueError as e:
        assert "Unsupported comparison status" in str(e)
