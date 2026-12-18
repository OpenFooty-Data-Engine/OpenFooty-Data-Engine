from __future__ import annotations

import json

from openfooty.csv_store import CsvStore
from openfooty.football_data_co_uk_crosscheck import crosscheck


class _Response:
    def __init__(self, body: bytes):
        self.status = 200
        self.headers = {}
        self._body = body

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_crosscheck_compares_scores_without_writing_canonical_data(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("teams", [
        {"team_id": "t-arsenal", "name": "Arsenal FC"},
        {"team_id": "t-chelsea", "name": "Chelsea FC"},
        {"team_id": "t-liverpool", "name": "Liverpool FC"},
        {"team_id": "t-everton", "name": "Everton FC"},
    ])
    store.write("fixtures", [
        {
            "fixture_id": "f1", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
            "home_team_id": "t-arsenal", "away_team_id": "t-chelsea",
            "kickoff_date": "2026-12-17", "kickoff_time_local": "20:00",
            "kickoff_timezone": "Europe/London", "status": "completed", "venue": "", "round": "1",
        },
        {
            "fixture_id": "f2", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
            "home_team_id": "t-liverpool", "away_team_id": "t-everton",
            "kickoff_date": "2026-12-18", "kickoff_time_local": "20:00",
            "kickoff_timezone": "Europe/London", "status": "completed", "venue": "", "round": "1",
        },
    ])
    store.write("results", [
        {"fixture_id": "f1", "home_score": "2", "away_score": "1", "result_status": "completed"},
        {"fixture_id": "f2", "home_score": "1", "away_score": "1", "result_status": "completed"},
    ])
    csv_body = (
        "Date,HomeTeam,AwayTeam,FTHG,FTAG,HTHG,HTAG,HS,AS,HST,AST\n"
        "17/12/2026,Arsenal,Chelsea,2,1,1,0,14,9,6,3\n"
        "18/12/2026,Liverpool,Everton,2,0,1,0,11,7,5,2\n"
        "19/12/2026,Unknown,United,1,0,0,0,8,4,3,1\n"
    ).encode("utf-8")

    def opener(request, timeout=30):
        return _Response(csv_body)

    report = crosscheck(
        tmp_path / "data",
        tmp_path / "crosscheck",
        max_leagues=1,
        opener=opener,
        sleeper=lambda _seconds: None,
    )

    assert report["status"] == "COMPLETED"
    assert report["summary"]["rows"] == 3
    assert report["summary"]["matched_canonical_fixtures"] == 2
    assert report["summary"]["score_agreement"] == 1
    assert report["summary"]["score_mismatches"] == 1
    assert report["summary"]["unmatched_rows"] == 1
    assert report["canonical_writes"] is False
    assert report["summary"]["result_observations"] == 3
    observations = json.loads(
        (tmp_path / "crosscheck" / "observations" / "football_data_co_uk_observations.json")
        .read_text(encoding="utf-8")
    )
    assert {(row["home_team"], row["away_team"]) for row in observations} == {
        ("Arsenal", "Chelsea"),
        ("Liverpool", "Everton"),
        ("Unknown", "United"),
    }
    liverpool = next(row for row in observations if row["home_team"] == "Liverpool")
    assert liverpool["home_score"] == "2"
    assert liverpool["away_score"] == "0"
    assert liverpool["source_id"] == "football-data-co-uk"
    assert liverpool["kickoff_date"] == "2026-12-18"
    assert (tmp_path / "crosscheck" / "raw").is_dir()
