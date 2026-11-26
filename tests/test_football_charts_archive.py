from __future__ import annotations

import csv
from pathlib import Path

from openfooty.football_charts_archive import audit_archive, render_markdown

FIELDS = [
    "league", "league_name", "country", "season", "match_date", "time", "kickoff_utc",
    "home_team", "away_team", "ht_result", "ft_result", "home_goals", "away_goals",
    "total_goals", "result", "first_goal_time", "all_goal_times",
]


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def _row(**overrides: str) -> dict[str, str]:
    row = {
        "league": "premier",
        "league_name": "Premier League",
        "country": "England",
        "season": "2025-2026",
        "match_date": "2025-08-15",
        "time": "19:00",
        "kickoff_utc": "2025-08-15T19:00:00Z",
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "ht_result": "1:0",
        "ft_result": "2:1",
        "home_goals": "2",
        "away_goals": "1",
        "total_goals": "3",
        "result": "H",
        "first_goal_time": "12",
        "all_goal_times": "12,54,88",
    }
    row.update(overrides)
    return row


def test_audit_reports_score_integrity_and_exact_target_coverage(tmp_path: Path) -> None:
    path = tmp_path / "matches.csv"
    _write_csv(
        path,
        [
            _row(),
            _row(
                league="saudi1",
                league_name="Saudi Professional League",
                country="Saudi Arabia",
                season="2025-2026",
                match_date="2025-08-16",
                kickoff_utc="2025-08-16T18:00:00Z",
                home_team="Al Hilal",
                away_team="Al Nassr",
                ht_result="0:0",
                ft_result="1:0",
                home_goals="1",
                away_goals="0",
                total_goals="1",
                result="H",
                first_goal_time="75",
                all_goal_times="75",
            ),
        ],
    )
    source_readme = tmp_path / "SOURCE_README.md"
    source_readme.write_text("# pinned source card\\n", encoding="utf-8")
    report = audit_archive(
        path,
        retrieved_at_utc="2026-11-26T00:00:00Z",
        source_readme_path=source_readme,
    )
    assert report["source"]["source_card_file"]["sha256"]
    assert report["summary"]["rows"] == 2
    assert report["integrity"]["score_integrity_pass"] is True
    assert report["target_competition_coverage"]["Premier League"]["rows"] == 1
    assert report["target_competition_coverage"]["Saudi Pro League"]["rows"] == 1
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
    assert "Quarantined" not in render_markdown(report)
    assert "QUARANTINE_ONLY" in render_markdown(report)


def test_audit_keeps_missing_and_conflicting_goal_times_separate(tmp_path: Path) -> None:
    path = tmp_path / "matches.csv"
    _write_csv(
        path,
        [
            _row(all_goal_times=""),
            _row(
                match_date="2025-08-16",
                kickoff_utc="2025-08-16T19:00:00Z",
                home_team="Liverpool",
                away_team="Everton",
                all_goal_times="12,54",
                first_goal_time="12",
            ),
        ],
    )
    report = audit_archive(path)
    assert report["goal_time_quality"]["blank_goal_time_rows"] == 1
    assert report["goal_time_quality"]["blank_goal_time_rows_with_goals"] == 1
    assert report["goal_time_quality"]["goal_time_count_mismatch_rows"] == 1
    assert report["goal_time_quality"]["eligible_for_model_features"] is False
    assert report["integrity"]["score_integrity_pass"] is True


def test_audit_detects_duplicate_keys_and_score_conflicts(tmp_path: Path) -> None:
    path = tmp_path / "matches.csv"
    _write_csv(
        path,
        [
            _row(),
            _row(),
            _row(
                match_date="2025-08-17",
                kickoff_utc="2025-08-17T19:00:00Z",
                home_team="Liverpool",
                away_team="Everton",
                ft_result="0:0",
            ),
        ],
    )
    report = audit_archive(path)
    assert report["integrity"]["duplicate_match_keys"] == 1
    assert report["integrity"]["score_conflict_count"] == 1
    assert report["integrity"]["score_integrity_pass"] is False


def test_audit_rejects_missing_required_columns(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("league,season\npremier,2025-2026\n", encoding="utf-8")
    try:
        audit_archive(path)
    except ValueError as error:
        assert "missing required columns" in str(error)
    else:
        raise AssertionError("Expected missing-column validation to fail")
