from __future__ import annotations

from pathlib import Path

from openfooty.worldcup_2026_audit import audit_worldcup, parse_matches, render_markdown, _penalties_agree


def test_parse_full_month_date_and_group_match() -> None:
    text = """= World Cup 2026
▪ Group A
Thu June 11
  13:00 UTC-6     Mexico  2-0 (1-0)  South Africa        @ Mexico City
"""
    rows = parse_matches(text, stage="group_stage", source_url="https://example.test/cup.txt")
    assert len(rows) == 1
    row = rows[0]
    assert row["date"] == "2026-06-11"
    assert row["kickoff_time_local"] == "13:00"
    assert row["kickoff_timezone"] == "UTC-6"
    assert (row["home_team"], row["away_team"]) == ("Mexico", "South Africa")
    assert (row["home_score"], row["away_score"]) == (2, 0)
    assert (row["half_time_home_score"], row["half_time_away_score"]) == (1, 0)


def test_parse_knockout_extra_time_and_penalties() -> None:
    text = """= World Cup 2026
▪ Round of 32
Mon Jun 29
  (74) 16:30 UTC-4  Germany 1-1 a.e.t. (1-1, 0-1), 3-4 pen. Paraguay   @ Boston
"""
    rows = parse_matches(text, stage="knockout", source_url="https://example.test/cup_finals.txt")
    assert len(rows) == 1
    row = rows[0]
    assert row["source_match_number"] == 74
    assert row["date"] == "2026-06-29"
    assert row["extra_time"] is True
    assert (row["home_score"], row["away_score"]) == (1, 1)
    assert (row["penalties_home"], row["penalties_away"]) == (3, 4)
    assert row["away_team"] == "Paraguay"


def test_parse_zero_offset_and_no_penalty() -> None:
    text = """= World Cup 2026
▪ Group A
Sun June 14
  18:00 UTC±0  England 2-1 (1-0) France @ London
"""
    rows = parse_matches(text, stage="group_stage", source_url="https://example.test/cup.txt")
    assert len(rows) == 1
    assert rows[0]["kickoff_timezone"] == "UTC±0"
    assert rows[0]["penalties_home"] is None


def test_audit_flags_missing_match_number_and_duplicate_key(tmp_path: Path) -> None:
    group = tmp_path / "cup.txt"
    knockout = tmp_path / "cup_finals.txt"
    license_file = tmp_path / "LICENSE.md"
    group.write_text(
        """= World Cup 2026
▪ Group A
Thu June 11
  13:00 UTC-6 Mexico 2-0 (1-0) South Africa @ Mexico City
  13:00 UTC-6 Mexico 2-0 (1-0) South Africa @ Mexico City
""",
        encoding="utf-8",
    )
    knockout.write_text(
        """= World Cup 2026
▪ Round of 32
Sun Jun 28
  (73) 12:00 UTC-7 South Africa 0-1 (0-0) Canada @ Los Angeles
""",
        encoding="utf-8",
    )
    license_file.write_text("CC0 1.0 Universal", encoding="utf-8")
    report = audit_worldcup(group, knockout, license_file)
    assert report["summary"]["matches_parsed"] == 3
    assert report["summary"]["duplicate_match_key_groups"] == 1
    assert report["integrity"]["pass"] is False
    assert "CANDIDATE_ONLY" in render_markdown(report)


def test_official_validation_accepts_no_penalty_when_both_sides_have_none() -> None:
    assert _penalties_agree(None, None, None) is True
    assert _penalties_agree(3, 4, None) is False
    assert _penalties_agree(3, 4, [3, 4]) is True
    assert _penalties_agree(3, 4, [4, 3]) is False
