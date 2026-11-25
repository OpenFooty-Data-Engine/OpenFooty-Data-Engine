import json
from pathlib import Path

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
    overlay_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "corrections"
        / "openligadb_laliga_fixture_identity_overlay_2026-11-24.json"
    )
    out_of_roster_ids = [
        int(value)
        for value in json.loads(overlay_path.read_text(encoding="utf-8"))[
            "out_of_roster_provider_event_ids"
        ]
    ]
    matches = [(85382, "Real Sociedad", "AZ Alkmaar")]
    out_of_roster_ids = [value for value in out_of_roster_ids if value != 85382]
    out_index = 0

    for index, home in enumerate(FOREIGN):
        for away in FOREIGN[index + 1:]:
            for _ in range(2):
                matches.append((out_of_roster_ids[out_index], home, away))
                out_index += 1

    for foreign_index, foreign in enumerate(FOREIGN):
        for _ in range(32 if foreign_index < 3 else 31):
            matches.append((out_of_roster_ids[out_index], foreign, present_official[0]))
            out_index += 1

    for index in range(240):
        home = present_official[index % len(present_official)]
        away = present_official[(index + 1) % len(present_official)]
        matches.append((100000 + index, home, away))
    assert out_index == 139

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


def test_adapter_preserves_all_observations_and_writes_roster_quality_flags(tmp_path, openligadb_collection_enabled):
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
    raw_85382 = next(row for row in observations if row["match_id"] == "85382")
    assert raw_85382["team1_name"] == "Real Sociedad"
    assert raw_85382["team2_name"] == "AZ Alkmaar"
    assert all(row["result_verification_status"] == "unverified" for row in observations)
    assert report["prediction_ready"] is False
    assert report["roster_audits"][0]["status"] == "ROSTER_MISMATCH"
    assert report["roster_audits"][0]["out_of_roster_fixture_count"] == 140
    assert report["roster_audits"][0]["roster_match_fixture_count"] == 240
    assert sum(row["roster_status"] == "OUT_OF_ROSTER_TEAM" for row in audits) == 140
    assert sum(row["roster_status"] == "ROSTER_MATCH" for row in audits) == 240

    identity_audits = store.read("provider_fixture_identity_audits")
    reference_additions = store.read("model_feature_fixture_additions")
    identity_counts = report["fixture_identity_overlay"]["fixture_identity_status_counts"]
    assert len(identity_audits) == 380
    assert identity_counts == {
        "PROVISIONAL_EREDIVISIE_CANDIDATE": 1,
        "SCHEDULE_PAIRING_MISMATCH": 11,
        "UNRESOLVED_OTHER_COMPETITION": 127,
        "VERIFIED_LALIGA_PAIRING": 240,
        "WRONG_LALIGA_FIXTURE_IDENTITY": 1,
    }
    assert len(reference_additions) == 140
    assert report["model_feature_fixture_additions_seen"] == 140
    assert sum(row["kickoff_precision"] == "explicit_local_time_timezone_unverified" for row in reference_additions) == 32
    assert sum(row["kickoff_precision"] == "date_only" for row in reference_additions) == 108
    assert all(not row["kickoff_utc"] and not row["kickoff_timezone"] for row in reference_additions)
    event_85382 = next(row for row in identity_audits if row["match_id"] == "85382")
    assert event_85382["fixture_identity_status"] == "WRONG_LALIGA_FIXTURE_IDENTITY"
    event_85670 = next(row for row in identity_audits if row["match_id"] == "85670")
    assert event_85670["fixture_identity_status"] == "PROVISIONAL_EREDIVISIE_CANDIDATE"
    assert len(store.read("provider_match_observations")) == 380
    model_features = store.read("model_feature_match_observations")
    assert len(model_features) == 380
    model_85382 = next(row for row in model_features if row["match_id"] == "85382")
    assert model_85382["fixture_identity_status"] == "WRONG_LALIGA_FIXTURE_IDENTITY"
    assert model_85382["raw_full_time_score_json"] == model_85382["model_feature_score_json"]
    assert report["model_feature_match_observations_written_or_updated"] == 380
