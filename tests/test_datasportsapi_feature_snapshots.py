import json
from io import BytesIO
from pathlib import Path

import pytest
from urllib.error import HTTPError

from openfooty.datasportsapi_feature_snapshots import collect_feature_snapshots, load_team_targets
from openfooty.free_tier_provider_qualification import DATASPORTS_COMPETITION_IDS


@pytest.fixture(autouse=True)
def _enable_datasportsapi_for_collector_tests(monkeypatch, tmp_path):
    policy = tmp_path / "provider_policy.json"
    policy.write_text(json.dumps({
        "schema_version": "provider-policy-v1",
        "providers": {
            "datasportsapi": {"collection_enabled": True, "state": "READY"},
        },
    }), encoding="utf-8")
    monkeypatch.setattr("openfooty.provider_policy.DEFAULT_PATH", policy)
    controls = json.loads(Path("config/source_controls.json").read_text(encoding="utf-8"))
    state = controls["sources"]["datasportsapi"]
    state["enabled"] = True
    state["excluded_operations"] = []
    state["activity_permissions"]["quarantine_retention"] = True
    state["activity_permissions"]["collection_retention"] = True
    control_path = tmp_path / "source_controls.json"
    control_path.write_text(json.dumps(controls), encoding="utf-8")
    monkeypatch.setattr("openfooty.source_control.CONFIG_PATH", control_path)


class FakeResponse:
    def __init__(self, payload, *, status=200, headers=None):
        self.body = json.dumps(payload).encode("utf-8")
        self.status = status
        self.headers = headers or {"Content-Type": "application/json"}

    def read(self):
        return self.body

    def close(self):
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()


def _team(competition, team_id):
    return {
        "competition": competition, "provider_team_id": str(team_id),
        "provider_name": f"Provider {team_id}", "canonical_display_name": f"Team {team_id}",
        "event_id": "fixture-1", "kickoff_utc": "2026-11-29T12:00:00Z", "evidence_audit": "audit.json",
    }


def test_load_team_targets_selects_one_unique_team_per_competition(tmp_path):
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps({"aliases": [
        {"provider": "datasportsapi", "competition": "Premier League", "provider_team_id": "1",
         "provider_name": "One", "canonical_display_name": "One", "event_id": "a", "kickoff_utc": "2026-11-29T12:00:00Z"},
        {"provider": "datasportsapi", "competition": "Premier League", "provider_team_id": "1",
         "provider_name": "One FC", "canonical_display_name": "One", "event_id": "b", "kickoff_utc": "2026-11-30T12:00:00Z"},
        {"provider": "datasportsapi", "competition": "Premier League", "provider_team_id": "2",
         "provider_name": "Two", "canonical_display_name": "Two", "event_id": "c", "kickoff_utc": "2026-12-01T12:00:00Z"},
        {"provider": "datasportsapi", "competition": "La Liga", "provider_team_id": "3",
         "provider_name": "Three", "canonical_display_name": "Three", "event_id": "d", "kickoff_utc": "2026-11-29T12:00:00Z"},
        {"provider": "highlightly", "competition": "La Liga", "provider_team_id": "99"},
    ]}), encoding="utf-8")
    rows = load_team_targets(path)
    assert len(rows) == 2
    assert {row["competition"] for row in rows} == {"Premier League", "La Liga"}
    assert len({row["provider_team_id"] for row in rows}) == 2


def test_collects_season_standings_and_squad_with_raw_hashes(tmp_path):
    calls = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        if url.endswith("/seasons"):
            return FakeResponse({"data": [{"id": 200386, "name": "Premier League 26/27",
                                           "startYear": 2026, "endYear": 2027}]})
        if "/standings?" in url:
            return FakeResponse({
                "data": [{
                    "name": "Premier League 26/27",
                    "primary": True,
                    "overall": True,
                    "tieBreakRule": "Points; goal difference\nGoals scored",
                    "scoreUnit": "goals",
                    "notes": [],
                    "rows": [{"position": 1, "team": {"id": 1}, "points": 10}],
                }],
                "meta": {"season": 200386, "type": "overall", "source": "upstream", "count": 1},
            })
        return FakeResponse({"data": [
            {"id": 10, "name": "Player One", "injury": {"status": "out", "updatedAt": "2026-11-27T04:00:00Z"},
             "suspensions": []},
            {"id": 11, "name": "Player Two", "injury": None, "suspensions": []},
        ], "meta": {"count": 2}})

    result = collect_feature_snapshots(
        tmp_path, "test-key", league_ids={"Premier League": "195828"},
        team_targets=[_team("Premier League", 1), _team("Premier League", 2)],
        opener=opener, gap_seconds=0,
        now_fn=lambda: __import__("datetime").datetime(2026, 11, 27, 4, 0,
                                                        tzinfo=__import__("datetime").timezone.utc),
    )
    assert result["status"] == "COMPLETED"
    assert result["requests_attempted"] == 4
    assert result["requests_by_endpoint"] == {"seasons": 1, "standings": 1, "squad": 2}
    assert len(calls) == 4
    standings = result["standings_snapshots"][0]
    assert standings["standing_rows"] == 1
    assert standings["table_name"] == "Premier League 26/27"
    assert standings["overall"] is True
    assert standings["primary"] is True
    assert standings["provider_table_type"] == "overall"
    assert standings["tie_break_rule"] == "Points; goal difference" + chr(10) + "Goals scored"
    assert standings["score_unit"] == "goals"
    assert standings["table_metadata"][0]["standing_rows"] == 1
    assert result["squad_snapshots"][0]["players_with_listed_injury"] == 1
    assert result["squad_snapshots"][0]["players_without_listed_injury"] == 1
    assert len(result["raw_response_manifest"]) == 4
    assert all(len(row["sha256"]) == 64 for row in result["raw_response_manifest"])
    assert (tmp_path / "report.json").exists()
    assert (tmp_path / "snapshots.json").exists()


def test_multiple_standings_tables_keep_table_level_metadata_separate(tmp_path):
    def opener(request, timeout):
        if request.full_url.endswith("/seasons"):
            return FakeResponse({"data": [{"id": 200386, "name": "Premier League 26/27",
                                           "startYear": 2026, "endYear": 2027}]})
        if "/standings?" in request.full_url:
            return FakeResponse({
                "data": [
                    {"name": "Group A", "primary": True, "overall": False,
                     "tieBreakRule": "Rule A", "scoreUnit": "goals",
                     "rows": [{"position": 1, "team": {"id": 1}}]},
                    {"name": "Group B", "primary": False, "overall": True,
                     "tieBreakRule": "Rule B", "scoreUnit": "goals",
                     "rows": [{"position": 1, "team": {"id": 2}}]},
                ],
                "meta": {"source": "upstream", "type": "group", "count": 2, "groupCount": 2},
            })
        return FakeResponse({"data": []})

    result = collect_feature_snapshots(
        tmp_path, "test-key", league_ids={"Premier League": "195828"},
        team_targets=[], opener=opener, gap_seconds=0,
    )
    standings = result["standings_snapshots"][0]
    assert standings["standing_rows"] == 2
    assert standings["group_count"] == 2
    assert standings["tie_break_rule"] is None
    assert standings["overall"] is None
    assert standings["primary"] is None
    assert standings["score_unit"] == "goals"
    assert [row["tie_break_rule"] for row in standings["table_metadata"]] == ["Rule A", "Rule B"]


def test_rate_limit_stops_without_retry(tmp_path):
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        raise HTTPError(request.full_url, 429, "Too Many Requests", {}, BytesIO(b'{"error":"quota"}'))

    result = collect_feature_snapshots(
        tmp_path, "test-key", league_ids={"Premier League": "195828"},
        team_targets=[_team("Premier League", 1)], opener=opener, gap_seconds=0,
    )
    assert result["requests_attempted"] == 1
    assert result["stop_reason"] == "STOPPED_HTTP_429_NO_RETRY"
    assert len(calls) == 1
    assert result["status"] == "PARTIAL_STOPPED"


def test_missing_api_key_sends_no_requests(tmp_path):
    called = []

    def opener(request, timeout):
        called.append(request.full_url)
        raise AssertionError("No request should be sent without a key")

    result = collect_feature_snapshots(tmp_path, "", opener=opener)
    assert result["status"] == "SKIPPED_SECRET_MISSING"
    assert result["requests_attempted"] == 0
    assert called == []



def test_default_competition_mapping_uses_numeric_provider_league_ids(tmp_path):
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse({"data": []})

    result = collect_feature_snapshots(
        tmp_path, "test-key", team_targets=[], opener=opener, max_requests=13, gap_seconds=0,
    )
    assert result["requests_attempted"] == 13
    requested_ids = {url.split("/leagues/")[1].split("/")[0] for url in calls}
    assert requested_ids == set(DATASPORTS_COMPETITION_IDS)
    assert all(league_id.isdigit() for league_id in requested_ids)

def test_load_team_targets_selects_two_unique_teams_per_competition_when_requested(tmp_path):
    path = tmp_path / "aliases.json"
    aliases = []
    for competition, ids in (("Premier League", ("1", "2", "3")),
                             ("La Liga", ("4", "5"))):
        for index, team_id in enumerate(ids):
            aliases.append({
                "provider": "datasportsapi", "competition": competition,
                "provider_team_id": team_id, "provider_name": f"Provider {team_id}",
                "canonical_display_name": f"Team {team_id}", "event_id": f"fixture-{index}",
                "kickoff_utc": f"2026-11-{29 + index:02d}T12:00:00Z",
            })
    path.write_text(json.dumps({"aliases": aliases}), encoding="utf-8")
    rows = load_team_targets(path, teams_per_competition=2)
    counts = {}
    for row in rows:
        counts[row["competition"]] = counts.get(row["competition"], 0) + 1
    assert counts == {"La Liga": 2, "Premier League": 2}
    assert len({(row["competition"], row["provider_team_id"]) for row in rows}) == 4


def test_load_team_targets_rejects_non_positive_sample_size(tmp_path):
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps({"aliases": []}), encoding="utf-8")
    import pytest
    with pytest.raises(ValueError, match="teams_per_competition"):
        load_team_targets(path, teams_per_competition=0)



def test_http_402_is_reported_as_provider_access_blocked(tmp_path):
    def opener(request, timeout):
        raise HTTPError(request.full_url, 402, "Payment Required", {}, BytesIO(b"{}"))

    result = collect_feature_snapshots(
        tmp_path,
        "test-key",
        league_ids={"Premier League": "195828"},
        team_targets=[_team("Premier League", 1)],
        opener=opener,
        gap_seconds=0,
        state_path=tmp_path / "state.jsonl",
    )

    assert result["status"] == "PROVIDER_ACCESS_BLOCKED"
    assert result["requests_attempted"] == 1
    assert "402" in str(result["stop_reason"])
    assert '"state":"ENTITLEMENT_BLOCKED"' in (tmp_path / "state.jsonl").read_text()


def test_committed_provider_policy_blocks_datasportsapi(tmp_path, monkeypatch):
    from pathlib import Path

    monkeypatch.setattr(
        "openfooty.provider_policy.DEFAULT_PATH",
        Path(__file__).resolve().parents[1] / "config" / "provider_policy.json",
    )
    result = collect_feature_snapshots(
        tmp_path, "test-key", league_ids={"Premier League": "195828"},
        team_targets=[_team("Premier League", 1)],
        opener=lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("network used")),
    )
    assert result["status"] == "SKIPPED_PROVIDER_POLICY_BLOCKED"
    assert result["requests_attempted"] == 0
    assert result["provider_policy"]["state"] == "ENTITLEMENT_BLOCKED"
