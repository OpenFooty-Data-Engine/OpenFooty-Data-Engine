import json
from datetime import datetime, timezone

import pytest

from openfooty.openligadb import SOURCE_ENDPOINTS, collect_seasons, normalize_match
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
        "schema_version": 2,
        "global": {"enabled": global_enabled},
        "sources": {
            "openligadb": {
                "enabled": enabled,
                "rights_status": "TEST",
                "status": "QUARANTINE_ONLY",
                "approved_use_scope": "quarantine collection only",
                "activity_permissions": {
                    "discovery": True,
                    "technical_evaluation": True,
                    "quarantine_retention": True,
                    "collection_retention": False,
                    "canonical_ingestion": False,
                    "analytics": False,
                    "training": False,
                    "evaluation": False,
                    "prediction": False,
                    "redistribution": False,
                    "commercial_use": False,
                },
                "model_readiness": {"training": False, "prediction": False},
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


def test_quarantine_collection_requires_explicit_permission(tmp_path):
    from openfooty.source_control import operation_is_allowed

    controls = _controls(tmp_path / "controls.json")
    assert "allowed_operations" not in json.loads(controls.read_text(encoding="utf-8"))["sources"]["openligadb"]
    assert operation_is_allowed("openligadb", "quarantine_collection", path=controls)
    assert not operation_is_allowed("openligadb", "collection", path=controls)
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
    assert payload["source_permissions"]["status"] == "QUARANTINE_ONLY"
    assert payload["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert payload["source_permissions"]["activity_permissions"]["canonical_ingestion"] is False
    assert payload["source_permissions"]["activity_permissions"]["training"] is False
    assert payload["source_permissions"]["activity_permissions"]["prediction"] is False
    assert payload["canonical_ingestion_executed"] is False
    assert payload["prediction_use_executed"] is False
    assert payload["training_use_executed"] is False
    assert payload["record_level_quality_gate_required"] is True
    assert payload["redistribution_authorized"] is False
    assert payload["storage_boundary"] == "quarantine_only"
    assert len(list((tmp_path / "out").glob("*.raw"))) == 6



def test_correction_overlay_adds_private_model_score_without_rewriting_raw_fields(tmp_path):
    from openfooty.openligadb import apply_correction_overlay

    overlay = {
        "schema_version": 1,
        "source_id": "openligadb",
        "generated_at_utc": "2026-11-24T00:00:00Z",
        "corrections": [{
            "correction_id": "openligadb-86558-official-result",
            "source_event_id": "86558",
            "league_shortcut": "pl",
            "home_team": "AFC Bournemouth",
            "away_team": "Brentford",
            "home_score": 2,
            "away_score": 2,
            "result_type": "After90Minutes",
            "model_feature_status": "completed",
            "basis": "Official Premier League match centre confirms 2-2; raw provider observation remains 2-1.",
            "source_urls": ["https://www.premierleague.com/en/match/2645225/bournemouth-vs-brentford/highlights"],
        }],
    }
    path = tmp_path / "overlay.json"
    path.write_text(json.dumps(overlay), encoding="utf-8")
    row = {
        "source_event_id": "86558", "league_shortcut": "pl",
        "home_team": "AFC Bournemouth", "away_team": "Brentford",
        "status": "completed",
        "full_time_score": {"home": 2, "away": 1, "result_type": "After90Minutes", "result_order_id": 2},
    }
    result = apply_correction_overlay([row], overlay_path=path)[0]
    assert result["full_time_score"]["away"] == 1
    assert result["model_feature_score"]["home"] == 2
    assert result["model_feature_score"]["away"] == 2
    assert result["model_feature_status"] == "completed"
    assert result["model_feature_correction"]["correction_id"] == "openligadb-86558-official-result"


def test_correction_overlay_rejects_fixture_identity_mismatch(tmp_path):
    from openfooty.openligadb import apply_correction_overlay

    overlay = {
        "schema_version": 1, "source_id": "openligadb",
        "generated_at_utc": "2026-11-24T00:00:00Z",
        "corrections": [{
            "correction_id": "wrong", "source_event_id": "86558", "league_shortcut": "pl",
            "home_team": "Wrong FC", "away_team": "Brentford", "home_score": 2, "away_score": 2,
            "result_type": "After90Minutes", "model_feature_status": "completed",
            "basis": "test", "source_urls": ["https://example.com"],
        }],
    }
    path = tmp_path / "overlay.json"
    path.write_text(json.dumps(overlay), encoding="utf-8")
    row = {
        "source_event_id": "86558", "league_shortcut": "pl",
        "home_team": "AFC Bournemouth", "away_team": "Brentford",
        "status": "completed", "full_time_score": None,
    }
    with pytest.raises(ValueError, match="fixture identity mismatch"):
        apply_correction_overlay([row], overlay_path=path)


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
        "ucl",
        "https://api.openligadb.de/getmatchdata/ucl/2026",
    )
    assert SOURCE_ENDPOINTS["europa_league"] == (
        "uel2026",
        "https://api.openligadb.de/getmatchdata/uel2026/2026",
    )
    assert SOURCE_ENDPOINTS["conference_league"] == (
        "uecl2026",
        "https://api.openligadb.de/getmatchdata/uecl2026/2026",
    )



def test_final_score_rejects_conflicting_after_90_duplicates_and_keeps_quality_flags():
    match = _match()
    match["matchResults"] = [
        {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 1, "pointsTeam2": 0},
        {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
        {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 0, "pointsTeam2": 0},
        {"resultTypeKind": "AfterExtraTime", "resultOrderID": 3, "pointsTeam1": 3, "pointsTeam2": 1},
    ]
    row = normalize_match(match, expected_shortcut="bl1")
    assert row["full_time_score"] is None
    assert "duplicate_result_kind:After90Minutes" in row["result_quality_flags"]
    assert "conflicting_duplicate_result_kind:After90Minutes" in row["result_quality_flags"]


def test_final_score_does_not_substitute_extra_time_or_penalties():
    match = _match()
    match["matchResults"] = [
        {"resultTypeKind": "AfterExtraTime", "resultOrderID": 3, "pointsTeam1": 3, "pointsTeam2": 1},
        {"resultTypeKind": "AfterPenalties", "resultOrderID": 4, "pointsTeam1": 5, "pointsTeam2": 4},
    ]
    row = normalize_match(match, expected_shortcut="bl1")
    assert row["full_time_score"] is None



def test_half_time_score_requires_consistent_duplicate_values():
    match = _match()
    match["matchResults"] = [
        {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 2, "pointsTeam2": 0},
        {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
        {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 3, "pointsTeam2": 3},
    ]
    row = normalize_match(match, expected_shortcut="bl1")
    assert row["half_time_score"] is None
    assert row["full_time_score"]["home"] == 3
    assert "conflicting_duplicate_result_kind:HalfTime" in row["result_quality_flags"]


def test_half_time_score_accepts_identical_duplicate_values():
    match = _match()
    match["matchResults"] = [
        {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
        {"resultTypeKind": "HalfTime", "resultOrderID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
        {"resultTypeKind": "After90Minutes", "resultOrderID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
    ]
    row = normalize_match(match, expected_shortcut="bl1")
    assert row["half_time_score"]["home"] == 0
    assert row["half_time_score"]["away"] == 0
    assert "duplicate_result_kind:HalfTime" in row["result_quality_flags"]



def test_correction_overlay_can_adjudicate_halftime_without_rewriting_full_time(tmp_path):
    from openfooty.openligadb import apply_correction_overlay

    overlay = {
        "schema_version": 1,
        "source_id": "openligadb",
        "generated_at_utc": "2026-11-24T00:00:00Z",
        "corrections": [{
            "correction_id": "openligadb-87412-halftime",
            "source_event_id": "87412",
            "league_shortcut": "ucl",
            "home_team": "Viking",
            "away_team": "FC Bayern München",
            "home_half_time_score": 2,
            "away_half_time_score": 0,
            "resolved_quality_flags": [
                "duplicate_result_kind:HalfTime",
                "conflicting_duplicate_result_kind:HalfTime",
            ],
            "basis": "Independent DFB match centre confirms halftime 2-0.",
            "source_urls": ["https://datencenter.dfb.de/en/data-center/champions-league/2026-2027/2/2429676"],
        }],
    }
    path = tmp_path / "overlay.json"
    path.write_text(json.dumps(overlay), encoding="utf-8")
    row = {
        "source_event_id": "87412",
        "league_shortcut": "ucl",
        "home_team": "Viking",
        "away_team": "FC Bayern München",
        "status": "completed",
        "full_time_score": {"home": 3, "away": 3, "result_type": "After90Minutes"},
        "half_time_score": None,
        "result_quality_flags": [
            "duplicate_result_kind:HalfTime",
            "conflicting_duplicate_result_kind:HalfTime",
        ],
    }
    result = apply_correction_overlay([row], overlay_path=path)[0]
    assert result["model_feature_score"]["home"] == 3
    assert result["model_feature_score"]["away"] == 3
    assert result["model_feature_half_time_score"]["home"] == 2
    assert result["model_feature_half_time_score"]["away"] == 0
    assert result["model_feature_quality_flags"] == []
    assert result["half_time_score"] is None
    assert result["result_quality_flags"] == [
        "duplicate_result_kind:HalfTime",
        "conflicting_duplicate_result_kind:HalfTime",
    ]


def test_laliga_official_kickoff_overlay_corrects_only_model_feature_timestamp():
    from openfooty.openligadb import CORRECTION_OVERLAY_PATH, apply_correction_overlay

    overlay = json.loads(CORRECTION_OVERLAY_PATH.read_text(encoding="utf-8"))
    target_ids = {"85470", "85465", "85472", "85466", "85473", "85469", "85475", "85481", "85482", "85484"}
    corrections = [item for item in overlay["corrections"] if item["source_event_id"] in target_ids]
    assert len(corrections) == 10
    rows = [
        {
            "source_event_id": item["source_event_id"],
            "league_shortcut": "la1",
            "home_team": item["home_team"],
            "away_team": item["away_team"],
            "kickoff_utc": "2026-11-29T14:30:00Z" if item["source_event_id"] in {"85470", "85465", "85472", "85466", "85473", "85469"} else "2026-12-06T14:30:00Z",
            "status": "unknown",
            "full_time_score": None,
            "half_time_score": None,
            "result_quality_flags": [],
        }
        for item in corrections
    ]
    corrected = apply_correction_overlay(rows)
    by_id = {row["source_event_id"]: row for row in corrected}
    for item in corrections:
        row = by_id[item["source_event_id"]]
        assert row["kickoff_utc"] in {"2026-11-29T14:30:00Z", "2026-12-06T14:30:00Z"}
        assert row["model_feature_kickoff_utc"] == item["kickoff_utc"]
        assert row["kickoff_utc"] != row["model_feature_kickoff_utc"]



def test_laliga_matchday_16_official_kickoff_overlay_corrects_only_model_feature_timestamp():
    from openfooty.openligadb import CORRECTION_OVERLAY_PATH, apply_correction_overlay

    overlay = json.loads(CORRECTION_OVERLAY_PATH.read_text(encoding="utf-8"))
    target_ids = {"85486", "85488", "85489", "85490", "85493", "85494"}
    corrections = [item for item in overlay["corrections"] if item["source_event_id"] in target_ids]
    assert len(corrections) == 6
    rows = [
        {
            "source_event_id": item["source_event_id"],
            "league_shortcut": "la1",
            "home_team": item["home_team"],
            "away_team": item["away_team"],
            "kickoff_utc": "2026-12-13T14:30:00Z",
            "status": "unknown",
            "full_time_score": None,
            "half_time_score": None,
            "result_quality_flags": [],
        }
        for item in corrections
    ]
    corrected = apply_correction_overlay(rows)
    by_id = {row["source_event_id"]: row for row in corrected}
    for item in corrections:
        row = by_id[item["source_event_id"]]
        assert row["kickoff_utc"] == "2026-12-13T14:30:00Z"
        assert row["model_feature_kickoff_utc"] == item["kickoff_utc"]
        assert row["kickoff_utc"] != row["model_feature_kickoff_utc"]

def test_laliga_matchday_23_advanced_real_sociedad_real_madrid_uses_calibrated_cet_kickoff():
    from openfooty.openligadb import CORRECTION_OVERLAY_PATH, apply_correction_overlay

    overlay = json.loads(CORRECTION_OVERLAY_PATH.read_text(encoding="utf-8"))
    correction = next(
        item for item in overlay["corrections"] if item["source_event_id"] == "85563"
    )
    row = {
        "source_event_id": "85563",
        "league_shortcut": "la1",
        "home_team": "Real Sociedad",
        "away_team": "Real Madrid",
        "kickoff_utc": "2027-02-07T14:30:00Z",
        "status": "unknown",
        "full_time_score": None,
        "half_time_score": None,
        "result_quality_flags": [],
    }

    corrected = apply_correction_overlay([row])[0]

    assert corrected["kickoff_utc"] == "2027-02-07T14:30:00Z"
    assert corrected["model_feature_kickoff_utc"] == "2026-12-02T18:00:00Z"
    assert corrected["model_feature_correction"]["correction_id"] == correction["correction_id"]
