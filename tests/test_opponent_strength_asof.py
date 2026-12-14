from __future__ import annotations

from datetime import date, timedelta

from openfooty.opponent_strength_asof import build_opponent_strength_asof

SOURCE = "openfootball_football_json"
HASH = "a" * 64


def _fixture(fixture_id, day, home, away, *, record_hash=HASH, source_url="https://example.test/matches.json"):
    return {
        "source_id": SOURCE,
        "fixture_id": fixture_id,
        "record_hash": record_hash,
        "source_record_id": f"src-{fixture_id}",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_date": day.isoformat(),
        "kickoff_time_local": "12:00",
        "kickoff_timezone": "UTC",
        "status": "finished",
        "source_url": source_url,
        "retrieved_at_utc": "2026-09-01T00:00:00Z",
        "parser_version": "1.0",
    }


def _result(fixture_id, home_goals, away_goals):
    return {
        "source_id": SOURCE,
        "fixture_id": fixture_id,
        "home_score": str(home_goals),
        "away_score": str(away_goals),
        "result_status": "final",
        "source_url": "https://example.test/results.json",
        "retrieved_at_utc": "2026-09-01T00:00:00Z",
        "parser_version": "1.0",
        "source_record_id": f"res-{fixture_id}",
        "record_hash": "b" * 64,
    }


def _target():
    return {
        "fixture_id": "target",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "A",
        "away_team_id": "B",
        "kickoff_utc": "2026-11-25T18:00:00Z",
        "source_id": SOURCE,
        "source_record_id": "src-target",
        "record_hash": HASH,
        "source_url": "https://example.test/target.json",
        "retrieved_at_utc": "2026-11-20T00:00:00Z",
    }


def _history(opponent_prior: int = 10):
    fixtures = []
    results = []
    for index in range(6):
        day = date(2026, 11, 1) + timedelta(days=index)
        opponent = f"O{index}"
        fixtures.append(_fixture(f"a-{index}", day, "A", opponent))
        results.append(_result(f"a-{index}", 1, 0))
        for prior in range(opponent_prior):
            prior_day = date(2026, 10, 1) + timedelta(days=prior)
            fixtures.append(_fixture(f"{opponent}-prior-{prior}", prior_day, opponent, "X"))
            results.append(_result(f"{opponent}-prior-{prior}", 1 if prior >= 5 else 0, 0))
    return fixtures, results


def test_rated_opponents_are_converted_to_points_rate_x100():
    fixtures, results = _history()
    output = build_opponent_strength_asof(
        fixtures=fixtures,
        results=results,
        target=_target(),
        current_season_id="eng-pl:2026-27",
        previous_season_id="eng-pl:2025-26",
        minimum_matches=6,
    )
    assert output["status"] == "available"
    assert output["scale"] == "points_rate_x100"
    home_matches = output["home"]["matches"]
    assert len(home_matches) == 6
    for entry in home_matches:
        assert entry["opponent_strength_status"] == "rated"
        assert entry["opponent_strength_basis"] == "points_rate_x100"
        assert 0 <= entry["opponent_strength"] <= 100
        assert entry["opponent_strength_unavailable_reason"] is None


def test_unrated_opponent_carries_an_explicit_reason():
    fixtures, results = _history(opponent_prior=2)
    output = build_opponent_strength_asof(
        fixtures=fixtures,
        results=results,
        target=_target(),
        current_season_id="eng-pl:2026-27",
        previous_season_id="eng-pl:2025-26",
        minimum_matches=6,
    )
    assert output["status"] == "unavailable"
    assert output["reason"] == "no_rated_opponents"
    for entry in output["home"]["matches"]:
        assert entry["opponent_strength"] is None
        assert entry["opponent_strength_status"] == "unrated"
        assert entry["opponent_strength_unavailable_reason"]


def test_malformed_rows_are_dropped_without_failing_the_response():
    fixtures, results = _history()
    fixtures.append(_fixture("bad", date(2026, 10, 20), "A", "Y", record_hash="not-a-hash"))
    results.append(_result("bad", 1, 0))
    output = build_opponent_strength_asof(
        fixtures=fixtures,
        results=results,
        target=_target(),
        current_season_id="eng-pl:2026-27",
        previous_season_id="eng-pl:2025-26",
        minimum_matches=6,
    )
    assert output["status"] == "available"
    assert output["dropped_rows"] >= 1


def test_offset_bearing_and_nonexistent_local_times_are_dropped():
    fixtures, results = _history()
    offset = _fixture("offset", date(2026, 10, 20), "A", "Y")
    offset["kickoff_time_local"] = "12:00:00+01:00"
    fixtures.append(offset)
    results.append(_result("offset", 1, 0))
    nonexistent = _fixture("dst", date(2026, 3, 29), "A", "Z")
    nonexistent["kickoff_time_local"] = "01:30"
    nonexistent["kickoff_timezone"] = "Europe/London"
    nonexistent["retrieved_at_utc"] = "2026-03-01T00:00:00Z"
    fixtures.append(nonexistent)
    results.append(_result("dst", 1, 0))
    output = build_opponent_strength_asof(
        fixtures=fixtures,
        results=results,
        target=_target(),
        current_season_id="eng-pl:2026-27",
        previous_season_id="eng-pl:2025-26",
        minimum_matches=6,
    )
    assert output["status"] == "available"
    assert output["dropped_rows"] >= 2


def test_missing_previous_season_is_unavailable_with_reason():
    fixtures, results = _history()
    output = build_opponent_strength_asof(
        fixtures=fixtures,
        results=results,
        target=_target(),
        current_season_id="eng-pl:2026-27",
        previous_season_id=None,
    )
    assert output["status"] == "unavailable"
    assert output["reason"] == "previous_season_unavailable"
    assert output["home"]["matches"] == []
    assert output["away"]["matches"] == []
