import json
from datetime import datetime, timezone

import pytest

from openfooty.adapters import espn_summaries as adapter


def fixture(event_id="100", kickoff="2026-11-21T12:30:00Z"):
    return {
        "source_id": "espn",
        "source_event_id": event_id,
        "competition_slug": "eng.1",
        "season": 2026,
        "season_year": 2026,
        "season_label": "2026/27",
        "home_team_id": "1",
        "home_team": "Home Club",
        "away_team_id": "2",
        "away_team": "Away Club",
        "kickoff_utc": kickoff,
        "status": "completed",
        "status_completed": True,
        "status_type": "STATUS_FULL_TIME",
        "retrieved_at_utc": "2026-11-22T00:00:00Z",
        "source_url": "https://example.test/scoreboard",
    }


def fixture_report(fixtures):
    return {
        "source_id": "espn",
        "window": {"start_date": "2026-11-21", "days": 7},
        "fixtures": fixtures,
    }


def summary(home_shots=10):
    def row(team_id, name, side, shots):
        values = {
            "possessionPct": "55.0",
            "totalShots": str(shots),
            "shotsOnTarget": "4",
            "totalPasses": "400",
            "accuratePasses": "350",
            "effectiveTackles": "8",
            "totalTackles": "15",
            "interceptions": "9",
            "wonCorners": "0",
        }
        return {
            "homeAway": side,
            "team": {"id": team_id, "displayName": name},
            "statistics": [
                {"name": key, "displayValue": value}
                for key, value in values.items()
            ],
        }

    return {
        "boxscore": {
            "teams": [
                row("1", "Home Club", "home", home_shots),
                row("2", "Away Club", "away", 5),
            ]
        },
        "leaders": [{"athlete": {"fullName": "Must not be stored"}}],
        "odds": [{"provider": {"name": "Must not be stored"}}],
    }


def observation(event_id="100", home_shots=10, retrieved="2026-11-22T00:00:00Z"):
    f = fixture(event_id)
    return adapter.build_observation(
        f,
        summary(home_shots),
        b'{"raw":"provider response with player details"}',
        retrieved,
    )


def test_select_completed_fixtures_ignores_scheduled_and_other_seasons():
    completed = fixture("101", "2026-11-21T12:30:00Z")
    scheduled = {**fixture("102"), "status": "scheduled", "status_completed": False}
    old_season = {**fixture("103"), "season": 2025}
    selected = adapter.select_completed_fixtures(
        fixture_report([scheduled, old_season, completed])
    )
    assert [row["source_event_id"] for row in selected] == ["101"]
    assert selected[0]["season_label"] == "2026/27"


def test_select_completed_fixtures_rejects_duplicate_event_identity():
    f = fixture("101")
    with pytest.raises(ValueError, match="Duplicate completed ESPN fixture"):
        adapter.select_completed_fixtures(fixture_report([f, f]))


def test_build_observation_keeps_team_metrics_only_and_hashes_source():
    result = observation()
    assert result["source_event_id"] == "100"
    assert result["team_stats_sha256"]
    assert result["source_response_sha256"]
    assert result["teams"][0]["metrics"]["totalShots"] == 10.0
    assert result["teams"][1]["home_away"] == "away"
    rendered = json.dumps(result)
    assert "Must not be stored" not in rendered
    assert "provider response with player details" not in rendered
    assert "leaders" not in result
    assert "odds" not in result


def test_build_observation_rejects_summary_team_identity_mismatch():
    payload = summary()
    payload["boxscore"]["teams"][0]["team"]["id"] = "wrong"
    with pytest.raises(ValueError, match="identity"):
        adapter.build_observation(
            fixture(), payload, b"{}", "2026-11-22T00:00:00Z"
        )


def test_apply_observation_is_append_only_and_records_revisions(tmp_path):
    index = adapter.load_archive_index(tmp_path)
    first = observation()
    assert adapter.apply_observation(tmp_path, index, fixture(), first) == "new"
    original_path = tmp_path / index["observations"]["2026/27/eng.1/100"]["path"]
    original_bytes = original_path.read_bytes()

    unchanged = observation(retrieved="2026-11-23T00:00:00Z")
    assert adapter.apply_observation(tmp_path, index, fixture(), unchanged) == "unchanged"
    assert original_path.read_bytes() == original_bytes

    changed = observation(home_shots=11, retrieved="2026-11-24T00:00:00Z")
    assert adapter.apply_observation(tmp_path, index, fixture(), changed) == "revision"
    assert original_path.read_bytes() == original_bytes
    entry = index["observations"]["2026/27/eng.1/100"]
    assert entry["revision_count"] == 1
    assert len(index["revisions"]["2026/27/eng.1/100"]) == 1


def test_collect_summaries_caps_requests_and_prioritizes_oldest_pending(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(adapter, "require_source_operation", lambda *a, **k: None)
    monkeypatch.setattr(adapter, "source_permission_snapshot", lambda *a, **k: {"source_id": "espn"})
    fixtures = [
        fixture(str(i), f"2026-11-{20+i:02d}T12:00:00Z")
        for i in range(1, 5)
    ]
    called = []

    def fake_fetch(item):
        called.append(item["source_event_id"])
        return (
            summary(),
            b'{"sample":"summary"}',
            "2026-11-25T12:00:00Z",
        )

    report = adapter.collect_summaries(
        fixture_report(fixtures),
        tmp_path / "archive",
        output_dir=tmp_path / "diagnostics",
        max_requests=2,
        recheck_days=0,
        now=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        fetcher=fake_fetch,
    )
    assert called == ["1", "2"]
    assert report["requests_attempted"] == 2
    assert report["new_observation_count"] == 2
    assert report["deferred_candidate_count"] == 2
    assert report["overall_pass"] is True


def test_fetch_summary_does_not_bypass_forbidden_access(monkeypatch):
    import urllib.error

    calls = []

    def forbidden(*args, **kwargs):
        calls.append(1)
        raise urllib.error.HTTPError(
            "https://example.test", 403, "Forbidden", {}, None
        )

    with pytest.raises(urllib.error.HTTPError):
        adapter.fetch_summary(
            fixture(),
            opener=forbidden,
            sleeper=lambda _seconds: None,
        )
    assert len(calls) == 1


def test_rebuild_metric_coverage_reports_per_competition(tmp_path):
    index = adapter.load_archive_index(tmp_path)
    f = fixture()
    obs = observation()
    adapter.apply_observation(tmp_path, index, f, obs)
    coverage = adapter.rebuild_metric_coverage(tmp_path, index)
    assert coverage["eng.1"]["team_rows"] == 2
    assert coverage["eng.1"]["missing_core_metric_team_rows"] == 0
    assert coverage["eng.1"]["metrics"]["possessionPct"] == 2
    assert coverage["eng.1"]["metrics"]["totalShots"] == 2


def test_select_completed_fixtures_accepts_both_in_scope_seasons():
    current = fixture("201", "2026-11-21T12:30:00Z")
    previous = {**fixture("202", "2025-11-21T12:30:00Z"), "season": 2025}
    selected = adapter.select_completed_fixtures(
        fixture_report([current, previous]), season_years={2025, 2026}
    )
    assert [row["source_event_id"] for row in selected] == ["202", "201"]
    assert {row["season_label"] for row in selected} == {"2025/26", "2026/27"}


def test_zero_candidate_collection_is_not_a_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(adapter, "require_source_operation", lambda *a, **k: None)
    monkeypatch.setattr(adapter, "source_permission_snapshot", lambda *a, **k: {"source_id": "espn"})
    scheduled = {**fixture("301"), "status": "scheduled", "status_completed": False}
    report = adapter.collect_summaries(
        fixture_report([scheduled]),
        tmp_path / "archive",
        output_dir=tmp_path / "diagnostics",
        now=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        fetcher=lambda _fixture: (_ for _ in ()).throw(AssertionError("must not fetch")),
    )
    assert report["status"] == "NO_CANDIDATES"
    assert report["requests_attempted"] == 0
    assert report["overall_pass"] is False


def test_disabled_source_reports_blocked_by_policy_without_requests(tmp_path, monkeypatch):
    from openfooty.source_control import SourceControlError

    def blocked(*args, **kwargs):
        raise SourceControlError("SKIPPED_SOURCE_SWITCH_OFF: disabled")

    monkeypatch.setattr(adapter, "require_source_operation", blocked)
    monkeypatch.setattr(adapter, "source_permission_snapshot", lambda *a, **k: {"source_id": "espn"})
    report = adapter.collect_summaries(
        fixture_report([fixture("401")]),
        tmp_path / "archive",
        output_dir=tmp_path / "diagnostics",
        now=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        fetcher=lambda _fixture: (_ for _ in ()).throw(AssertionError("must not fetch")),
    )
    assert report["status"] == "BLOCKED_BY_POLICY"
    assert report["requests_attempted"] == 0
    assert report["overall_pass"] is False


def test_rate_limit_stops_without_retry(tmp_path, monkeypatch):
    import urllib.error

    monkeypatch.setattr(adapter, "require_source_operation", lambda *a, **k: None)
    monkeypatch.setattr(adapter, "source_permission_snapshot", lambda *a, **k: {"source_id": "espn"})
    calls = []

    def limited(item):
        calls.append(item["source_event_id"])
        raise urllib.error.HTTPError("https://example.test", 429, "Too Many Requests", {}, None)

    report = adapter.collect_summaries(
        fixture_report([fixture("501"), fixture("502")]),
        tmp_path / "archive",
        output_dir=tmp_path / "diagnostics",
        now=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        fetcher=limited,
    )
    assert calls == ["501"]
    assert report["status"] == "RATE_LIMITED"
    assert report["overall_pass"] is False
