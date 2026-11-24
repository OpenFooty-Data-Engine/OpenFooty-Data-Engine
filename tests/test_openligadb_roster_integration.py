from openfooty.adapters.openligadb import OpenLigaDBAdapter
from openfooty.csv_store import CsvStore
from openfooty.roster_validation import LALIGA_2026_TEAMS


MISSING_OFFICIAL = {
    "Athletic Club",
    "Atlético de Madrid",
    "CA Osasuna",
    "FC Barcelona",
}
FOREIGN = ("AFC Ajax", "AZ Alkmaar", "Excelsior Rotterdam", "SC Cambuur")


def _provider_matches():
    present_official = sorted(set(LALIGA_2026_TEAMS) - MISSING_OFFICIAL)
    matches = []
    match_id = 1

    for index, home in enumerate(FOREIGN):
        for away in FOREIGN[index + 1:]:
            for _ in range(2):
                matches.append((match_id, home, away))
                match_id += 1

    for foreign in FOREIGN:
        for _ in range(32):
            matches.append((match_id, foreign, present_official[0]))
            match_id += 1

    for index in range(240):
        home = present_official[index % len(present_official)]
        away = present_official[(index + 1) % len(present_official)]
        matches.append((match_id, home, away))
        match_id += 1

    return [
        {
            "matchID": match_id,
            "matchDateTimeUTC": "2026-11-20T18:00:00Z",
            "matchIsFinished": False,
            "team1": {"teamId": match_id * 2, "teamName": home},
            "team2": {"teamId": match_id * 2 + 1, "teamName": away},
            "matchResults": [],
        }
        for match_id, home, away in matches
    ]


def test_adapter_preserves_all_observations_and_writes_roster_quarantine(tmp_path):
    matches = _provider_matches()

    def fake_fetch(path):
        if path == "/getavailableleagues/2026":
            return [{
                "leagueId": 87,
                "leagueName": "LALIGA EA SPORTS",
                "leagueShortcut": "la1",
                "leagueSeason": 2026,
            }]
        if path == "/getresulttypes":
            return []
        if path == "/getcurrentgroup/la1":
            return {"groupOrderID": 1, "groupName": "Matchday 1"}
        if path == "/getlastchangedate/la1/2026/1":
            return "2026-11-17T12:00:00Z"
        if path == "/getmatchdata/la1/2026":
            return matches
        raise AssertionError(path)

    store = CsvStore(tmp_path / "csv")
    report = OpenLigaDBAdapter(
        fetcher=fake_fetch,
        sleeper=lambda _: None,
    ).collect(store, state_path=tmp_path / "cache" / "state.json")

    observations = store.read("provider_match_observations")
    audits = store.read("provider_roster_audits")

    assert len(observations) == 380
    assert len(audits) == 380
    assert all(row["result_verification_status"] == "unverified" for row in observations)
    assert report["prediction_ready"] is False
    assert report["private_use_permission"] is True
    assert report["training_use_authorized"] is True
    assert report["prediction_use_authorized"] is True
    assert report["roster_audits"][0]["status"] == "ROSTER_MISMATCH"
    assert report["roster_audits"][0]["out_of_roster_fixture_count"] == 140
    assert report["roster_audits"][0]["held_fixture_count"] == 0
    assert report["roster_audits"][0]["identity_unverified_fixture_count"] == 140
    assert sum(row["roster_status"] == "IDENTITY_UNVERIFIED_OUT_OF_ROSTER_TEAM" for row in audits) == 140
    assert sum(row["roster_status"] == "ROSTER_PARTICIPANTS_MATCH" for row in audits) == 240
