from __future__ import annotations

from datetime import date, datetime, timezone

from loader import football_data_org_loader as loader


def fixture_row(**overrides):
    row = {
        "fixture_key": "eng-premier-league:2026-27:arsenal-chelsea",
        "home_team_id": "home-id",
        "away_team_id": "away-id",
        "fixture_date": date(2026, 8, 15),
        "kickoff_utc": datetime(2026, 8, 15, 14, 0, tzinfo=timezone.utc),
        "timezone_name": "UTC",
        "accepted_result_count": 0,
        "accepted_home_score": None,
        "accepted_away_score": None,
    }
    row.update(overrides)
    return row


def source_match(**overrides):
    row = {
        "id": 12345,
        "utcDate": "2026-08-15T14:00:00Z",
        "status": "FINISHED",
        "homeTeam": {"name": "Arsenal FC"},
        "awayTeam": {"name": "Chelsea FC"},
        "score": {"fullTime": {"home": 2, "away": 1}},
    }
    row.update(overrides)
    return row


def test_choose_fixture_matches_team_pair_and_date_within_one_day():
    selected, reason = loader.choose_fixture(
        "2026-08-16T14:00:00Z", "home-id", "away-id", [fixture_row()]
    )
    assert reason == ""
    assert selected["fixture_key"] == "eng-premier-league:2026-27:arsenal-chelsea"


def test_choose_fixture_refuses_equal_distance_repeated_pairing():
    rows = [
        fixture_row(fixture_key="fixture-a", fixture_date=date(2026, 8, 14)),
        fixture_row(fixture_key="fixture-b", fixture_date=date(2026, 8, 16)),
    ]
    selected, reason = loader.choose_fixture(
        "2026-08-15T14:00:00Z", "home-id", "away-id", rows
    )
    assert selected is None
    assert reason == "ambiguous_repeated_pairing"


def test_choose_fixture_does_not_match_outside_one_day():
    selected, reason = loader.choose_fixture(
        "2026-08-18T14:00:00Z", "home-id", "away-id", [fixture_row()]
    )
    assert selected is None
    assert reason == "no_existing_fixture_within_one_day"


def test_missing_accepted_result_builds_evidence_bound_item(monkeypatch):
    detail = {
        "id": 12345,
        "utcDate": "2026-08-15T14:00:00Z",
        "status": "FINISHED",
        "homeTeam": {"name": "Arsenal FC"},
        "awayTeam": {"name": "Chelsea FC"},
        "score": {"fullTime": {"home": 2, "away": 1}},
    }
    raw = b'{"id":12345,"score":{"fullTime":{"home":2,"away":1}}}'
    monkeypatch.setattr(
        loader,
        "request_json",
        lambda url, token, last_request=None: (
            raw, detail, "2026-08-15T16:00:00Z", 10.0
        ),
    )
    items, unmatched, differences, skipped, evidence = loader.build_items(
        [source_match()],
        {
            "arsenal fc": {"team_id": "home-id", "team_key": "arsenal"},
            "chelsea fc": {"team_id": "away-id", "team_key": "chelsea"},
        },
        [fixture_row()],
        token="test-token",
        max_detail_requests=1,
    )
    assert len(items) == 1
    assert items[0]["perimeter"] == "result"
    assert items[0]["natural_key"]["result_basis"] == "regulation"
    assert items[0]["payload"] == {"home_score": 2, "away_score": 1}
    assert items[0]["evidence"]["source_key"] == "football-data-org"
    assert items[0]["evidence"]["content_sha256"] == loader.sha256_bytes(raw)
    assert unmatched == []
    assert differences == []
    assert skipped == []
    assert evidence[0]["match_id"] == "12345"


def test_existing_accepted_result_is_never_overwritten_or_reinserted(monkeypatch):
    def fail_request(*_args, **_kwargs):
        raise AssertionError("detail endpoint must not be called for an accepted result")

    monkeypatch.setattr(loader, "request_json", fail_request)
    items, unmatched, differences, skipped, _ = loader.build_items(
        [source_match()],
        {
            "arsenal fc": {"team_id": "home-id", "team_key": "arsenal"},
            "chelsea fc": {"team_id": "away-id", "team_key": "chelsea"},
        },
        [fixture_row(accepted_result_count=1, accepted_home_score=2, accepted_away_score=1)],
        token="test-token",
    )
    assert items == []
    assert unmatched == []
    assert differences == []
    assert skipped[0]["reason"] == "accepted_result_already_matches"


def test_conflicting_accepted_result_is_reported_not_overwritten(monkeypatch):
    monkeypatch.setattr(
        loader, "request_json",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not fetch detail")),
    )
    items, _, differences, _, _ = loader.build_items(
        [source_match()],
        {
            "arsenal fc": {"team_id": "home-id", "team_key": "arsenal"},
            "chelsea fc": {"team_id": "away-id", "team_key": "chelsea"},
        },
        [fixture_row(accepted_result_count=1, accepted_home_score=1, accepted_away_score=1)],
        token="test-token",
    )
    assert items == []
    assert differences[0]["reason"] == "accepted_result_conflict_no_overwrite"
    assert differences[0]["database_value"] == "1-1"
    assert differences[0]["source_value"] == "2-1"


def test_unmapped_team_is_reported_without_guessing():
    items, unmatched, _, _, _ = loader.build_items(
        [source_match()],
        {"arsenal fc": {"team_id": "home-id", "team_key": "arsenal"}},
        [fixture_row()],
        token="test-token",
    )
    assert items == []
    assert unmatched[0]["reason"] == "team_name_not_in_verified_map"
