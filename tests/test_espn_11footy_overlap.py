from scripts.compare_espn_11footy_team_stats import (
    METRIC_MAP,
    compare_metric_maps,
    find_archive_match,
    parse_decimal,
    parse_espn_team_stats,
)


def test_parse_decimal_preserves_zero_and_rejects_missing():
    assert parse_decimal("0") == 0
    assert parse_decimal("75.3") == parse_decimal("75.30")
    assert parse_decimal(None) is None
    assert parse_decimal("N/A") is None


def test_compare_metric_maps_reports_exact_matches():
    archive = {key: "1" for key in METRIC_MAP}
    espn = {value: parse_decimal("1") for value in METRIC_MAP.values()}
    result = compare_metric_maps(archive, espn)
    assert result["compared_metric_count"] == len(METRIC_MAP)
    assert result["exact_match_count"] == len(METRIC_MAP)
    assert result["mismatched_metrics"] == []
    assert result["missing_metrics"] == []


def test_compare_metric_maps_preserves_missing_and_detects_mismatch():
    archive = {
        "shots": "10",
        "shots_on_target": "4",
        "possession_percent": "55.0",
    }
    espn = {
        "totalShots": parse_decimal("10"),
        "shotsOnTarget": parse_decimal("3"),
        "possessionPct": parse_decimal("55.0"),
    }
    result = compare_metric_maps(archive, espn)
    assert result["compared_metric_count"] == 3
    assert result["mismatched_metrics"] == ["shots_on_target"]
    assert "shots_blocked" in result["missing_metrics"]


def test_find_archive_match_requires_exact_ordered_pair_and_kickoff():
    matches = [
        {
            "match_id": "m1",
            "season_id": "270",
            "kickoff_utc": "2026-11-08T14:00:00Z",
            "status": "played",
            "home_team_id": "10",
            "away_team_id": "20",
        }
    ]
    teams = {"10": "Brighton & Hove Albion", "20": "Brentford"}
    sample = {
        "kickoff_utc": "2026-11-08T14:00:00Z",
        "home": "Brighton & Hove Albion",
        "away": "Brentford",
    }
    assert find_archive_match(matches, teams, sample)["match_id"] == "m1"

    reversed_sample = {**sample, "home": "Brentford", "away": "Brighton & Hove Albion"}
    try:
        find_archive_match(matches, teams, reversed_sample)
    except ValueError as exc:
        assert "found 0" in str(exc)
    else:
        raise AssertionError("reversed home/away pair must not match")


def test_parse_espn_team_stats_uses_only_two_team_boxscore():
    summary = {
        "boxscore": {
            "teams": [
                {
                    "homeAway": "home",
                    "team": {"id": "1", "displayName": "Home"},
                    "statistics": [
                        {"name": "totalShots", "displayValue": "10"},
                        {"name": "possessionPct", "displayValue": "55.0"},
                    ],
                },
                {
                    "homeAway": "away",
                    "team": {"id": "2", "displayName": "Away"},
                    "statistics": [{"name": "totalShots", "displayValue": "5"}],
                },
            ]
        },
        "leaders": [{"athlete": {"fullName": "Must not be read"}}],
    }
    stats = parse_espn_team_stats(summary)
    assert stats["home"]["team_id"] == "1"
    assert stats["home"]["team_name"] == "Home"
    assert stats["home"]["metrics"]["totalShots"] == 10
    assert stats["home"]["metrics"]["possessionPct"] == parse_decimal("55.0")
    assert stats["away"]["metrics"]["totalShots"] == 5
    assert "leaders" not in str(stats)
    assert "Must not be read" not in str(stats)
