from __future__ import annotations

from openfooty.tactical_coverage_report import build_tactical_coverage_report, metric_family


def _package(*, team_id: str, stats: list[dict[str, float]]) -> dict:
    matches = []
    for index, values in enumerate(stats):
        matches.append({
            "kickoff_at_utc": f"2026-12-{index + 1:02d}T12:00:00Z",
            "statistics": values,
            "source_provenance": [{
                "retrieved_at_utc": f"2026-12-{index + 1:02d}T15:00:00Z",
            }],
        })
    return {
        "response_v2": {
            "team_profiles": {
                "home": {
                    "canonical_team_id": team_id,
                    "team_name": "Home FC",
                    "recent_matches": matches,
                },
                "away": {
                    "canonical_team_id": "away-id",
                    "team_name": "Away FC",
                    "recent_matches": [],
                },
            }
        }
    }


def _forward(records: list[dict]) -> dict:
    return {
        "generated_at_utc": "2026-12-10T00:00:00Z",
        "run_date_utc": "2026-12-10",
        "records": records,
    }


def test_provisional_eligibility_and_metric_completeness_are_separate():
    records = [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "kickoff_utc": "2026-12-11T12:00:00Z",
        "readiness_status": "LIMITED",
        "block_reasons": [],
        "package_path": "p1",
    }]
    packages = {
        "p1": _package(team_id="home-id", stats=[
            {"shots": 10, "passes": 400, "possession_percent": 55},
            {"shots": 8},
            {"shots": 12},
        ])
    }
    report = build_tactical_coverage_report(
        _forward(records), package_loader=lambda path: packages.get(str(path))
    )
    home = next(team for team in report["team_details"] if team["canonical_team_id"] == "home-id")
    assert home["statistics_matches"] == 3
    assert home["provisional_eligible"] is True
    assert home["metric_complete_matches"]["attacking_approach"] == 0
    assert home["metric_complete_matches"]["playing_style"] == 1
    assert report["by_competition"][0]["teams_with_provisional_eligibility"] == 1
    assert report["by_competition"][0]["teams_with_playing_style"] == 1


def test_two_statistics_matches_do_not_reach_provisional_eligibility():
    records = [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "kickoff_utc": "2026-12-11T12:00:00Z",
        "readiness_status": "BLOCKED",
        "block_reasons": ["PACKAGE_READINESS_BLOCKED:home:tactics"],
        "package_path": "p1",
    }]
    packages = {"p1": _package(team_id="home-id", stats=[
        {"shots": 10},
        {"corners": 3},
    ])}
    report = build_tactical_coverage_report(
        _forward(records), package_loader=lambda path: packages.get(str(path))
    )
    home = next(team for team in report["team_details"] if team["canonical_team_id"] == "home-id")
    assert home["statistics_matches"] == 2
    assert home["provisional_eligible"] is False
    assert report["teams_with_provisional_eligibility"] == 0


def test_a_defensive_match_requires_tackles_interceptions_and_clearances():
    records = [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "kickoff_utc": "2026-12-11T12:00:00Z",
        "readiness_status": "LIMITED",
        "block_reasons": [],
        "package_path": "p1",
    }]
    packages = {"p1": _package(team_id="home-id", stats=[
        {"tackles": 10, "interceptions": 4},
        {"tackles": 9, "interceptions": 3, "clearances": 12},
        {"clearances": 8},
    ])}
    report = build_tactical_coverage_report(
        _forward(records), package_loader=lambda path: packages.get(str(path))
    )
    home = next(team for team in report["team_details"] if team["canonical_team_id"] == "home-id")
    assert home["metric_complete_matches"]["defensive_structure"] == 1


def test_metric_aliases_are_normalised():
    assert metric_family("shotsOnGoal") == "shots_on_target"
    assert metric_family("BallPossesion") == "possession"
    assert metric_family("matchstats.headers.tackles") == "tackles"
    assert metric_family("unknown_metric") is None
