import json

import pytest

from openfooty.openligadb import SOURCE_ENDPOINTS, collect_seasons, normalize_match
from openfooty.source_control import SourceControlError


def _match(shortcut="bl1", match_id=83156, *, finished=True):
    return {
        "matchID": match_id,
        "matchDateTime": "2026-11-21T15:00:00",
        "timeZoneID": "W. Europe Standard Time",
        "leagueId": 4937,
        "leagueName": f"League {shortcut}",
        "leagueSeason": 2026,
        "leagueShortcut": shortcut,
        "matchDateTimeUTC": "2026-11-21T14:00:00Z",
        "group": {"groupName": "12. Spieltag", "groupOrderID": 12, "groupID": 50633},
        "team1": {"teamId": 40, "teamName": "Home FC"},
        "team2": {"teamId": 16, "teamName": "Away FC"},
        "matchIsFinished": finished,
        "matchResults": [
            {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 1, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
        ] if finished else [],
        "goals": [{"goalID": 1, "matchMinute": 90, "goalGetterName": "Player"}] if finished else [],
        "lastUpdateDateTime": "2026-11-21T14:00:00",
    }


def _controls(path, *, enabled=True, global_enabled=True, operations=None):
    payload = {
        "schema_version": 1,
        "global": {"enabled": global_enabled},
        "sources": {
            "openligadb": {
                "enabled": enabled,
                "allowed_operations": operations or ["qualification", "quarantine_collection"],
                "rights_status": "TEST",
                "status": "QUARANTINE_ONLY",
                "approved_use_scope": "quarantine collection only",
            }
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class _FakeResponse:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None


def test_normalizes_fixture_and_selects_full_time_not_half_time_score():
    row = normalize_match(_match(), expected_shortcut="bl1")
    assert row["source_event_id"] == "83156"
    assert row["home_team"] == "Home FC"
    assert row["away_team"] == "Away FC"
    assert row["kickoff_utc"] == "2026-11-21T14:00:00Z"
    assert row["status"] == "completed"
    assert row["full_time_score"] == {
        "home": 2,
        "away": 1,
        "result_type": "After90Minutes",
        "result_order_id": 2,
    }
    assert len(row["goals"]) == 1


def test_preserves_scheduled_fixture_without_inventing_result():
    row = normalize_match(_match(finished=False), expected_shortcut="bl1")
    assert row["status"] == "scheduled"
    assert row["full_time_score"] is None
    assert row["match_results"] == []


def test_rejects_wrong_competition_shortcut():
    with pytest.raises(ValueError, match="shortcut"):
        normalize_match(_match(shortcut="pl"), expected_shortcut="bl1")


def test_rejects_incomplete_team_identity():
    match = _match()
    match["team2"]["teamName"] = ""
    with pytest.raises(ValueError, match="team2 identity"):
        normalize_match(match, expected_shortcut="bl1")


def test_collection_switch_off_blocks_before_any_network_request(tmp_path):
    controls = _controls(tmp_path / "controls.json", enabled=False)
    called = False

    def opener(*_args, **_kwargs):
        nonlocal called
        called = True
        raise AssertionError("network must not be called")

    with pytest.raises(SourceControlError, match="source switch is OFF"):
        collect_seasons(tmp_path / "out", control_path=controls, opener=opener)
    assert called is False


def test_quarantine_collection_requires_explicit_quarantine_permission(tmp_path):
    controls = _controls(tmp_path / "controls.json", operations=["qualification"])
    with pytest.raises(SourceControlError, match="not allowed"):
        collect_seasons(tmp_path / "out", control_path=controls, opener=lambda *_a, **_k: None)


def test_collection_writes_five_competitions_to_quarantine_only(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    calls = []

    def opener(request, timeout=25):
        calls.append(request.full_url)
        shortcut = request.full_url.split("/getmatchdata/", 1)[1].split("/", 1)[0]
        index = list(SOURCE_ENDPOINTS).index(next(
            name for name, (candidate, _url) in SOURCE_ENDPOINTS.items()
            if candidate == shortcut
        ))
        return _FakeResponse(json.dumps([_match(shortcut, match_id=83156 + index, finished=bool(index % 2))]).encode())

    result = collect_seasons(tmp_path / "out", control_path=controls, opener=opener)
    payload = json.loads((tmp_path / "out" / "fixtures.json").read_text(encoding="utf-8"))
    assert len(calls) == 5
    assert result["competition_count"] == 5
    assert result["fixture_count"] == 5
    assert payload["canonical_ingestion"] is False
    assert payload["prediction_use_authorized"] is False
    assert payload["training_use_authorized"] is False
    assert payload["storage_boundary"] == "quarantine_only"
    assert len(list((tmp_path / "out").glob("*.raw"))) == 5
