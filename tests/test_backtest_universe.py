from __future__ import annotations

from openfooty.backtest_universe import build_backtest_universe
from openfooty.csv_store import CsvStore

REGISTRY = "data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json"


def _prov():
    return {
        "source_id": "openfootball",
        "source_url": "https://example.invalid/data",
        "retrieved_at_utc": "2026-12-19T00:00:00Z",
        "parser_version": "1",
    }


def _write_bundesliga(store: CsvStore) -> None:
    teams = [{"team_id": f"t{i}", "name": f"Team {i}"} for i in range(1, 13)]
    store.write("teams", teams)
    fixtures = []
    results = []
    fixture_number = 0
    for matchday in range(1, 11):
        for offset in range(6):
            home = (offset * 2 + matchday) % 12 + 1
            away = (offset * 2 + matchday + 1) % 12 + 1
            if home == away:
                away = away % 12 + 1
            fixture_number += 1
            fixture_id = f"f{fixture_number}"
            date = f"2026-{8 + (matchday - 1) // 4:02d}-{(matchday - 1) % 4 * 7 + 1:02d}"
            fixtures.append({
                **_prov(), "fixture_id": fixture_id, "competition_id": "de-bundesliga",
                "season_id": "de-bundesliga:2026-27", "home_team_id": f"t{home}",
                "away_team_id": f"t{away}", "kickoff_date": date,
                "kickoff_time_local": "15:30", "kickoff_timezone": "Europe/Berlin",
                "status": "completed", "venue": "Stadium", "round": str(matchday),
            })
            results.append({
                **_prov(), "fixture_id": fixture_id, "home_score": "1", "away_score": "0",
                "half_time_home_score": "0", "half_time_away_score": "0",
                "result_status": "completed",
            })
    # Target after ten matchdays: both teams have at least ten prior results.
    fixtures.append({
        **_prov(), "fixture_id": "target", "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2026-27", "home_team_id": "t1",
        "away_team_id": "t2", "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:30", "kickoff_timezone": "Europe/Berlin",
        "status": "completed", "venue": "Stadium", "round": "11",
    })
    results.append({
        **_prov(), "fixture_id": "target", "home_score": "2", "away_score": "1",
        "half_time_home_score": "1", "half_time_away_score": "0",
        "result_status": "completed",
    })
    # A 2025/26 fixture has no approved exact-scope identity links.
    fixtures.append({
        **_prov(), "fixture_id": "old", "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2025-26", "home_team_id": "t1",
        "away_team_id": "t2", "kickoff_date": "2026-05-20",
        "kickoff_time_local": "15:30", "kickoff_timezone": "Europe/Berlin",
        "status": "completed", "venue": "Stadium", "round": "34",
    })
    results.append({
        **_prov(), "fixture_id": "old", "home_score": "1", "away_score": "1",
        "half_time_home_score": "0", "half_time_away_score": "0",
        "result_status": "completed",
    })
    store.write("fixtures", fixtures)
    store.write("results", results)
    store.write("seasons", [
        {**_prov(), "season_id": "de-bundesliga:2026-27", "competition_id": "de-bundesliga",
         "season_name": "2026-27", "is_current": "true"},
        {**_prov(), "season_id": "de-bundesliga:2025-26", "competition_id": "de-bundesliga",
         "season_name": "2025-26", "is_current": "false"},
    ])


def test_pilot_is_evaluable_and_previous_season_is_identity_blocked(tmp_path):
    store = CsvStore(tmp_path)
    _write_bundesliga(store)
    report = build_backtest_universe(store, identity_registry_path=REGISTRY)
    assert report["status"] == "PILOT_EVALUABLE"
    pilot = report["pilot"]
    assert pilot["implied_evaluable_fixtures"] >= 1
    assert pilot["approved_exact_scope_team_links"] > 0
    assert pilot["in_scope_reconciles"] is True
    old = next(group for group in report["groups"] if group["season_id"].endswith("2025-26"))
    assert old["verdict"] == "blocked_identity"
    assert old["previous_season_out_of_scope"] == 1


def test_no_approved_links_is_blocked_identity_not_empty_success(tmp_path):
    store = CsvStore(tmp_path)
    store.write("teams", [{"team_id": "a", "name": "A"}, {"team_id": "b", "name": "B"}])
    store.write("fixtures", [{
        **_prov(), "fixture_id": "f1", "competition_id": "sco-premiership",
        "season_id": "sco-premiership:2026-27", "home_team_id": "a",
        "away_team_id": "b", "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00", "kickoff_timezone": "Europe/London",
        "status": "completed", "venue": "Stadium", "round": "1",
    }])
    store.write("results", [{
        **_prov(), "fixture_id": "f1", "home_score": "1", "away_score": "0",
        "half_time_home_score": "0", "half_time_away_score": "0",
        "result_status": "completed",
    }])
    report = build_backtest_universe(store, identity_registry_path=REGISTRY)
    assert report["status"].startswith("BLOCKED_")
    group = next(
        item for item in report["groups"]
        if item["season_id"] == "sco-premiership:2026-27"
    )
    assert group["verdict"] == "blocked_identity"
    assert group["implied_evaluable_fixtures"] == 0


APPROVED_REGISTRY = (
    "data/identity/openfootball_2025_26_owner_approved_2026-12-19/"
    "identity_registry.v1.snapshot.json"
)


def test_owner_approved_snapshot_validates_and_scopes_2025_26_links():
    import json

    from openfooty.identity_registry import validate_identity_registry_snapshot

    payload = json.loads(open(APPROVED_REGISTRY, encoding="utf-8").read())
    result = validate_identity_registry_snapshot(payload)
    assert result["valid"] is True
    assert result["canonical_team_count"] == 159
    assert result["source_link_count"] == 312
    assert result["identity_event_count"] == 478
    approved = [
        link for link in payload["source_links"]
        if link["link_status"] == "approved"
        and link["source_competition_id"] == "de-bundesliga"
        and link["source_season_id"] == "de-bundesliga:2025-26"
    ]
    assert len(approved) == 18
    assert len({link["canonical_team_id"] for link in approved}) == 18


def test_2026_27_target_can_use_prior_season_history(tmp_path):
    store = CsvStore(tmp_path)
    store.write("teams", [{"team_id": "t1", "name": "Team 1"}, {"team_id": "t2", "name": "Team 2"}])
    fixtures = []
    results = []
    for index in range(10):
        fixture_id = f"old{index}"
        fixtures.append({
            **_prov(), "fixture_id": fixture_id, "competition_id": "de-bundesliga",
            "season_id": "de-bundesliga:2025-26", "home_team_id": "t1",
            "away_team_id": "t2", "kickoff_date": f"2026-0{1 + index // 4}-{1 + index % 4:02d}",
            "kickoff_time_local": "15:30", "kickoff_timezone": "Europe/Berlin",
            "status": "completed", "venue": "Stadium", "round": str(index + 1),
        })
        results.append({
            **_prov(), "fixture_id": fixture_id, "home_score": "1", "away_score": "0",
            "half_time_home_score": "0", "half_time_away_score": "0",
            "result_status": "completed",
        })
    fixtures.append({
        **_prov(), "fixture_id": "target", "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2026-27", "home_team_id": "t1",
        "away_team_id": "t2", "kickoff_date": "2026-08-15",
        "kickoff_time_local": "15:30", "kickoff_timezone": "Europe/Berlin",
        "status": "completed", "venue": "Stadium", "round": "1",
    })
    results.append({
        **_prov(), "fixture_id": "target", "home_score": "2", "away_score": "1",
        "half_time_home_score": "1", "half_time_away_score": "0",
        "result_status": "completed",
    })
    store.write("fixtures", fixtures)
    store.write("results", results)
    store.write("seasons", [
        {**_prov(), "season_id": "de-bundesliga:2025-26", "competition_id": "de-bundesliga",
         "season_name": "2025-26", "is_current": "false"},
        {**_prov(), "season_id": "de-bundesliga:2026-27", "competition_id": "de-bundesliga",
         "season_name": "2026-27", "is_current": "true"},
    ])
    report = build_backtest_universe(store, identity_registry_path=APPROVED_REGISTRY)
    pilot = report["pilot"]
    assert pilot["season_id"] == "de-bundesliga:2026-27"
    assert pilot["implied_evaluable_fixtures"] == 1
    assert pilot["verdict"] == "evaluable"
    old = next(group for group in report["groups"] if group["season_id"].endswith("2025-26"))
    assert old["previous_season_out_of_scope"] == 10
