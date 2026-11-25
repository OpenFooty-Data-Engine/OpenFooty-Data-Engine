from __future__ import annotations

import csv
import io
import zipfile

from scripts.build_11footy_tactical_audit import _resolve_targets


def _archive(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "teams.csv",
            "team_id,name\n1,Arsenal\n2,Manchester City\n3,Chelsea\n4,Nottingham Forest\n",
        )
        archive.writestr(
            "competitions.csv",
            "competition_id,code,name\n1,PL,Premier League\n",
        )
        archive.writestr(
            "matches.csv",
            "match_id,season_id,competition_code,kickoff_utc,home_team_id,away_team_id,status\n"
            "m1,270,PL,2026-11-29T16:30:00Z,1,2,scheduled\n"
            "m2,270,PL,2026-11-30T15:00:00Z,3,4,scheduled\n",
        )


def test_target_resolution_requires_exact_ordered_pairing_and_utc_kickoff(tmp_path):
    archive_path = tmp_path / "inner.zip"
    _archive(archive_path)
    report = {
        "source_id": "espn",
        "generated_at_utc": "2026-11-24T23:27:13Z",
        "fixtures": [
            {
                "source_event_id": "event-1",
                "competition_slug": "eng.1",
                "status": "scheduled",
                "home_team": "Arsenal",
                "away_team": "Manchester City",
                "kickoff_utc": "2026-11-29T16:30:00Z",
                "retrieved_at_utc": "2026-11-24T23:27:13Z",
                "source_url": "https://example.test/espn/event-1",
            },
            {
                "source_event_id": "event-2",
                "competition_slug": "eng.1",
                "status": "scheduled",
                "home_team": "Chelsea",
                "away_team": "Nottingham Forest",
                "kickoff_utc": "2026-11-30T15:00:00Z",
                "retrieved_at_utc": "2026-11-24T23:27:13Z",
                "source_url": "https://example.test/espn/event-2",
            },
        ],
    }
    targets, audit = _resolve_targets(archive_path, report, "270")
    assert len(targets) == 2
    assert audit["candidate_future_fixture_count"] == 2
    assert audit["exact_pairing_and_kickoff_match_count"] == 2
    assert audit["unmatched_count"] == 0
    assert targets[0]["home_team_id"] == "1"
    assert targets[0]["away_team_id"] == "2"
    assert targets[0]["source_id"] == "espn"


def test_target_resolution_rejects_kickoff_mismatch_and_reversed_pairing(tmp_path):
    archive_path = tmp_path / "inner.zip"
    _archive(archive_path)
    report = {
        "source_id": "espn",
        "fixtures": [
            {
                "source_event_id": "wrong-time",
                "competition_slug": "eng.1",
                "status": "scheduled",
                "home_team": "Arsenal",
                "away_team": "Manchester City",
                "kickoff_utc": "2026-11-29T17:00:00Z",
                "retrieved_at_utc": "2026-11-24T23:27:13Z",
            },
            {
                "source_event_id": "wrong-order",
                "competition_slug": "eng.1",
                "status": "scheduled",
                "home_team": "Manchester City",
                "away_team": "Arsenal",
                "kickoff_utc": "2026-11-29T16:30:00Z",
                "retrieved_at_utc": "2026-11-24T23:27:13Z",
            },
        ],
    }
    targets, audit = _resolve_targets(archive_path, report, "270")
    assert targets == []
    assert audit["unmatched_count"] == 2
    assert {row["reason"] for row in audit["unmatched_fixtures"]} == {
        "PAIRING_FOUND_KICKOFF_MISMATCH",
        "NO_EXACT_PAIRING",
    }
