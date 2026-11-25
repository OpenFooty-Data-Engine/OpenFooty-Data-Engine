from scripts.audit_openplay_release import (
    parse_sha256sums,
    summarize_coverage,
    summarize_data_issues,
    summarize_known_gaps,
    truthy,
)


def test_parse_sha256sums_accepts_standard_and_binary_filename_lines():
    digest_a = "a" * 64
    digest_b = "b" * 64
    parsed = parse_sha256sums(
        f"{digest_a}  matches.parquet\n{digest_b} *coverage.csv\n"
    )
    assert parsed == {"matches.parquet": digest_a, "coverage.csv": digest_b}


def test_truthy_is_explicit_and_case_insensitive():
    assert truthy("TRUE")
    assert truthy("1")
    assert not truthy("false")
    assert not truthy("")


def test_summarize_coverage_uses_only_v1_scope_rows():
    rows = [
        {
            "in_v1_scope": "true",
            "matches_played": "100",
            "matches_with_events": "99",
            "gaps": "1",
        },
        {
            "in_v1_scope": "false",
            "matches_played": "50",
            "matches_with_events": "45",
            "gaps": "5",
        },
    ]
    result = summarize_coverage(rows)
    assert result == {
        "rows": 2,
        "in_scope_rows": 1,
        "matches_played": 100,
        "matches_with_events": 99,
        "gaps": 1,
        "weighted_event_coverage_pct": 99.0,
    }


def test_summarize_known_gaps_preserves_scope():
    rows = [
        {"in_v1_scope": "True"},
        {"in_v1_scope": "False"},
        {"in_v1_scope": "true"},
    ]
    assert summarize_known_gaps(rows) == {"rows": 3, "in_scope_rows": 2}


def test_summarize_data_issues_counts_rows_and_unique_matches():
    rows = [
        {"match_id": "1", "issue": "few_events"},
        {"match_id": "1", "issue": "lineup_incomplete"},
        {"match_id": "2", "issue": "few_events"},
    ]
    assert summarize_data_issues(rows) == {
        "rows": 3,
        "unique_matches": 2,
        "issue_counts": {"few_events": 2, "lineup_incomplete": 1},
    }
