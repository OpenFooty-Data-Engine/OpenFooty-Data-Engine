from openfooty.adapters.openligadb import OpenLigaDBAdapter
from openfooty.csv_store import CsvStore
from openfooty.roster_validation import (
    BUNDESLIGA_2026_TEAMS,
    PREMIER_LEAGUE_2026_TEAMS,
)


def _matches(teams, offset):
    return [
        {
            "matchID": offset + index + 1,
            "matchDateTimeUTC": "2026-11-20T18:00:00Z",
            "matchIsFinished": False,
            "team1": {"teamId": offset + index * 2 + 1, "teamName": teams[index]},
            "team2": {"teamId": offset + index * 2 + 2, "teamName": teams[(index + 1) % len(teams)]},
            "matchResults": [],
        }
        for index in range(0, len(teams), 2)
    ]


def test_adapter_audits_premier_league_and_bundesliga_each_run(tmp_path, openligadb_collection_enabled):
    payloads = {
        "pl": _matches(PREMIER_LEAGUE_2026_TEAMS, 1000),
        "bl1": _matches(BUNDESLIGA_2026_TEAMS, 2000),
    }

    def fake_fetch(path):
        if path == "/getavailableleagues/2026":
            return [
                {"leagueId": 1, "leagueName": "Premier League", "leagueShortcut": "pl", "leagueSeason": 2026},
                {"leagueId": 2, "leagueName": "Bundesliga", "leagueShortcut": "bl1", "leagueSeason": 2026},
            ]
        if path == "/getresulttypes":
            return []
        if path.startswith("/getcurrentgroup/"):
            return {"groupOrderID": 1}
        if path.startswith("/getlastchangedate/"):
            return "2026-11-17T12:00:00Z"
        if path.startswith("/getmatchdata/"):
            shortcut = path.split("/")[2]
            return payloads[shortcut]
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    report = OpenLigaDBAdapter(fetcher=fake_fetch, sleeper=lambda _: None).collect(
        store,
        state_path=tmp_path / "cache" / "state.json",
    )

    summaries = {item["league_shortcut"]: item for item in report["roster_audits"]}
    assert summaries["pl"]["status"] == "PASS"
    assert summaries["pl"]["expected_team_count"] == 20
    assert summaries["bl1"]["status"] == "PASS"
    assert summaries["bl1"]["expected_team_count"] == 18
    assert report["roster_audit_rows_written_or_updated"] == 19
    assert len(store.read("provider_match_observations")) == 19
    assert len(store.read("provider_roster_audits")) == 19
    assert all(row["roster_status"] == "ROSTER_MATCH" for row in store.read("provider_roster_audits"))
    assert report["prediction_ready"] is False
