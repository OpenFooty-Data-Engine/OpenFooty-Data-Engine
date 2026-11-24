import json
from datetime import datetime, timezone

import pytest

from openfooty.openligadb import SOURCE_ENDPOINTS, apply_correction_overlay, collect_seasons, load_correction_overlay, normalize_match
from openfooty.source_control import SourceControlError


def _match(
    shortcut="bl1",
    match_id=83156,
    *,
    finished=True,
    kickoff_utc="2026-11-21T14:00:00Z",
):
    return {
        "matchID": match_id,
        "matchDateTime": "2026-11-21T15:00:00",
        "timeZoneID": "W. Europe Standard Time",
        "leagueId": 4937,
        "leagueName": f"League {shortcut}",
        "leagueSeason": 2026,
        "leagueShortcut": shortcut,
        "matchDateTimeUTC": kickoff_utc,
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


def test_unfinished_fixture_has_unknown_status_not_inferred_scheduled():
    row = normalize_match(_match(finished=False), expected_shortcut="bl1")
    assert row["status"] == "unknown"
    assert row["status_basis"] == "match_is_finished_false_status_unclassified"
    assert row["match_is_finished"] is False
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


def test_quarantine_collection_does_not_require_operation_allowlist(tmp_path):
    from openfooty.source_control import operation_is_allowed

    controls = _controls(tmp_path / "controls.json", operations=["qualification"])
    assert "allowed_operations" not in json.loads(controls.read_text(encoding="utf-8"))["sources"]["openligadb"]
    assert operation_is_allowed("openligadb", "quarantine_collection", path=controls)
    assert operation_is_allowed("openligadb", "collection", path=controls)
def test_collection_writes_six_competitions_to_quarantine_only(tmp_path):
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
    assert len(calls) == 6
    assert result["competition_count"] == 6
    assert result["fixture_count"] == 6
    assert payload["canonical_ingestion"] is False
    assert payload["prediction_use_authorized"] is True
    assert payload["training_use_authorized"] is True
    assert payload["private_model_use_policy"] == "public_accessibility_blanket_permission"
    assert payload["storage_boundary"] == "quarantine_only"
    assert len(list((tmp_path / "out").glob("*.raw"))) == 6


def test_future_kickoff_candidate_is_not_a_scheduled_status(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    retrieved_at = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)

    def opener(request, timeout=25):
        shortcut = request.full_url.split("/getmatchdata/", 1)[1].split("/", 1)[0]
        index = list(SOURCE_ENDPOINTS).index(next(
            name for name, (candidate, _url) in SOURCE_ENDPOINTS.items()
            if candidate == shortcut
        ))
        return _FakeResponse(json.dumps([
            _match(
                shortcut,
                match_id=90000 + index,
                finished=False,
                kickoff_utc="2027-01-01T14:00:00Z",
            )
        ]).encode())

    collect_seasons(
        tmp_path / "out",
        control_path=controls,
        opener=opener,
        retrieved_at=retrieved_at,
    )
    payload = json.loads((tmp_path / "out" / "fixtures.json").read_text(encoding="utf-8"))
    assert payload["fixture_status_semantics"]["unknown"].startswith("matchIsFinished=false")
    assert all(row["status"] == "unknown" for row in payload["fixtures"])
    assert all(row["future_kickoff_candidate"] is True for row in payload["fixtures"])
    assert all(
        row["future_kickoff_candidate_basis"]
        == "kickoff_utc_after_retrieval_and_match_is_finished_false"
        for row in payload["fixtures"]
    )
    for summary in payload["competitions"]:
        assert summary["not_finished_count"] == 1
        assert summary["unknown_status_count"] == 1
        assert summary["future_kickoff_candidate_count"] == 1
        assert "scheduled_count" not in summary


def test_naive_retrieval_time_is_rejected(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="retrieved_at must be timezone-aware"):
        collect_seasons(
            tmp_path / "out",
            control_path=controls,
            opener=lambda *_args, **_kwargs: None,
            retrieved_at=datetime(2026, 11, 23, 12, 0),
        )


def test_source_endpoints_use_live_2026_catalogue_shortcuts():
    assert SOURCE_ENDPOINTS["bundesliga_2"] == (
        "bl2",
        "https://api.openligadb.de/getmatchdata/bl2/2026",
    )
    assert SOURCE_ENDPOINTS["champions_league"] == (
        "ucl2026",
        "https://api.openligadb.de/getmatchdata/ucl2026/2026",
    )
    assert SOURCE_ENDPOINTS["europa_league"] == (
        "uel2026",
        "https://api.openligadb.de/getmatchdata/uel2026/2026",
    )
    assert SOURCE_ENDPOINTS["conference_league"] == (
        "uecl2026",
        "https://api.openligadb.de/getmatchdata/uecl2026/2026",
    )

def test_private_correction_overlay_applies_verified_result_without_mutating_provider_row():
    raw = _match(shortcut="pl", match_id=86635, finished=False)
    row = normalize_match(raw, expected_shortcut="pl")
    overlay = {
        "corrections": [{
            "correction_id": "openligadb-epl-86635-result-2026-11-24",
            "source_id": "openligadb",
            "source_event_id": "86635",
            "observed": {
                "status": "unknown",
                "match_is_finished": False,
                "full_time_score": None,
            },
            "corrected": {
                "status": "completed",
                "match_is_finished": True,
                "full_time_score": {"home": 1, "away": 1, "result_type": "After90Minutes"},
            },
            "evidence": {"primary_url": "https://example.org/official-result"},
            "correction_method": "private_source_linked_overlay",
            "confidence": "high",
        }]
    }
    corrected, summary = apply_correction_overlay([row], overlay)
    assert row["status"] == "unknown"
    assert row["match_is_finished"] is False
    assert row["full_time_score"] is None
    assert corrected[0]["provider_observed"] == {
        "status": "unknown",
        "match_is_finished": False,
        "full_time_score": None,
    }
    assert corrected[0]["status"] == "completed"
    assert corrected[0]["match_is_finished"] is True
    assert corrected[0]["full_time_score"]["home"] == 1
    assert corrected[0]["full_time_score"]["away"] == 1
    assert corrected[0]["result_verification_status"] == "officially_verified_external"
    assert corrected[0]["correction_applied"] is True
    assert summary["applied_count"] == 1


def test_private_correction_overlay_is_not_applied_after_provider_record_changes():
    row = normalize_match(_match(shortcut="pl", match_id=86635, finished=True), expected_shortcut="pl")
    overlay = {
        "corrections": [{
            "correction_id": "openligadb-epl-86635-result-2026-11-24",
            "source_id": "openligadb",
            "source_event_id": "86635",
            "observed": {"status": "unknown", "match_is_finished": False, "full_time_score": None},
            "corrected": {
                "status": "completed",
                "match_is_finished": True,
                "full_time_score": {"home": 1, "away": 1, "result_type": "After90Minutes"},
            },
            "evidence": {"primary_url": "https://example.org/official-result"},
            "correction_method": "private_source_linked_overlay",
            "confidence": "high",
        }]
    }
    corrected, summary = apply_correction_overlay([row], overlay)
    assert corrected[0]["correction_applied"] is False
    assert corrected[0]["correction_not_applied_reason"] == "provider_observation_changed_since_correction_was_authored"
    assert corrected[0]["full_time_score"]["home"] == 2
    assert corrected[0]["full_time_score"]["away"] == 1
    assert summary["applied_count"] == 0
    assert summary["not_applied"][0]["source_event_id"] == "86635"


def test_repository_openligadb_correction_overlay_has_unique_source_events():
    overlay = load_correction_overlay()
    corrections = overlay["corrections"]
    assert len(corrections) == 11
    assert len({item["correction_id"] for item in corrections}) == 11
    assert len({item["source_event_id"] for item in corrections}) == 11
