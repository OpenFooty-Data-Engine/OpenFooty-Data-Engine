import json
from io import BytesIO
from pathlib import Path

import pytest
from urllib.error import HTTPError

from openfooty.datasportsapi_fixture_statistics_snapshots import (
    collect_fixture_statistics,
    load_recent_target_fixtures,
)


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


def _record(comp, event_id, kickoff, lifecycle="finished", home_score=1, away_score=0):
    return {
        "target_competition": comp,
        "provider_event_id": str(event_id),
        "provider_competition_id": "195828",
        "provider_season_id": None,
        "home_team_id": "1",
        "home_team": "Home",
        "away_team_id": "2",
        "away_team": "Away",
        "kickoff_utc": kickoff,
        "lifecycle_raw": lifecycle,
        "home_score": home_score,
        "away_score": away_score,
    }


def _qualification(path, records):
    path.write_text(json.dumps({
        "generated_at_utc": "2026-11-27T04:00:00Z",
        "providers": {"datasportsapi": {"records": records}},
    }), encoding="utf-8")


def test_recent_fixture_selection_is_finished_scored_fresh_and_one_per_competition(tmp_path):
    path = tmp_path / "qualification_report.json"
    _qualification(path, [
        _record("Premier League", "old", "2026-11-20T03:59:00Z"),
        _record("Premier League", "latest", "2026-11-21T12:00:00Z"),
        _record("La Liga", "stale", "2026-11-19T12:00:00Z"),
        _record("Serie A", "postponed", "2026-11-26T12:00:00Z", lifecycle="postponed"),
        _record("Ligue 1", "no-score", "2026-11-25T12:00:00Z", home_score=None),
        _record(None, "not-target", "2026-11-26T12:00:00Z"),
        _record("Championship", "valid", "2026-11-20T04:00:00Z"),
    ])
    report, selected = load_recent_target_fixtures(path)
    assert report["generated_at_utc"] == "2026-11-27T04:00:00Z"
    assert {row["provider_event_id"] for row in selected} == {"latest", "valid"}
    assert {row["competition"] for row in selected} == {"Premier League", "Championship"}


def test_fixture_statistics_collection_preserves_fields_and_raw_hashes(tmp_path):
    qualification_path = tmp_path / "qualification_report.json"
    _qualification(qualification_path, [
        _record("Premier League", "101", "2026-11-26T12:00:00Z"),
        _record("La Liga", "202", "2026-11-25T12:00:00Z"),
    ])
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse({"data": [
            {"team": {"id": 1}, "type": {"name": "Shots"}, "value": 12},
            {"team": {"id": 2}, "type": {"name": "Shots"}, "value": 8},
            {"team": {"id": 1}, "type": {"name": "Possession"}, "value": 55},
        ], "meta": {"source": "upstream"}})

    result = collect_fixture_statistics(
        qualification_path, tmp_path / "out", "test-key", opener=opener, gap_seconds=0,
    )
    assert result["status"] == "COMPLETED"
    assert result["requests_attempted"] == 2
    assert len(calls) == 2
    assert result["summary"]["fixtures_with_statistic_entries"] == 2
    first = result["fixture_statistics"][0]
    assert first["statistic_entries"] == 3
    assert first["unique_statistic_fields"] == 2
    assert first["statistic_field_counts"] == {"Possession": 1, "Shots": 2}
    assert first["team_ids_in_statistics"] == ["1", "2"]
    assert len(result["raw_response_manifest"]) == 2
    assert all(len(row["sha256"]) == 64 for row in result["raw_response_manifest"])
    assert (tmp_path / "out" / "report.json").exists()
    assert (tmp_path / "out" / "snapshots.json").exists()


def test_missing_qualification_artifact_sends_no_provider_requests(tmp_path):
    called = []

    def opener(request, timeout):
        called.append(request.full_url)
        raise AssertionError("No request should be sent without a qualification artifact")

    result = collect_fixture_statistics(tmp_path / "missing.json", tmp_path / "out", "test-key", opener=opener)
    assert result["status"] == "SKIPPED_NO_QUALIFICATION_ARTIFACT"
    assert result["requests_attempted"] == 0
    assert called == []


def test_rate_limit_stops_without_retry(tmp_path):
    qualification_path = tmp_path / "qualification_report.json"
    _qualification(qualification_path, [_record("Premier League", "101", "2026-11-26T12:00:00Z")])
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        raise HTTPError(request.full_url, 429, "Too Many Requests", {}, BytesIO(b'{"error":"quota"}'))

    result = collect_fixture_statistics(
        qualification_path, tmp_path / "out", "test-key", opener=opener, gap_seconds=0,
    )
    assert result["requests_attempted"] == 1
    assert result["stop_reason"] == "STOPPED_HTTP_429_NO_RETRY"
    assert len(calls) == 1
    assert result["status"] == "PARTIAL_STOPPED"



def test_reads_api_key_from_existing_environment_secret(tmp_path, monkeypatch):
    qualification_path = tmp_path / "qualification_report.json"
    _qualification(qualification_path, [_record("Premier League", "101", "2026-11-26T12:00:00Z")])
    monkeypatch.setenv("DATASPORTSAPI_API_KEY", "test-key-from-environment")
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        assert request.headers.get("Authorization") == "Bearer test-key-from-environment"
        return FakeResponse({"data": [{"type": "Shots", "value": 10}]})

    result = collect_fixture_statistics(
        qualification_path, tmp_path / "out", opener=opener, gap_seconds=0,
    )
    assert result["status"] == "COMPLETED"
    assert result["requests_attempted"] == 1
    assert len(calls) == 1


def test_nested_period_group_statistics_preserve_metric_semantics_and_home_away_values(tmp_path):
    qualification_path = tmp_path / "qualification_report.json"
    _qualification(qualification_path, [
        _record("Premier League", "101", "2026-11-26T12:00:00Z"),
    ])
    calls = []

    payload = {
        "data": {
            "periods": [
                {
                    "period": "all",
                    "groups": [
                        {
                            "key": "shots",
                            "name": "Shots",
                            "items": [
                                {
                                    "key": "totalShots",
                                    "name": "Total shots",
                                    "kind": "value",
                                    "higherIs": "better",
                                    "home": {"display": "12", "value": 12, "total": None},
                                    "away": {"display": "8", "value": 8, "total": None},
                                },
                                {
                                    "key": "accurateLongBalls",
                                    "name": "Long balls",
                                    "kind": "ratio",
                                    "higherIs": "better",
                                    "home": {"display": "7/28 (25%)", "value": 7, "total": 28},
                                    "away": {"display": "25/38 (66%)", "value": 25, "total": 38},
                                },
                            ],
                        }
                    ],
                },
                {"period": "period1", "groups": [{"key": "shots", "name": "Shots", "items": []}]},
            ]
        },
        "meta": {"source": "upstream"},
    }

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(payload)

    result = collect_fixture_statistics(
        qualification_path, tmp_path / "out", "test-key", opener=opener, gap_seconds=0,
    )
    assert result["status"] == "COMPLETED"
    assert len(calls) == 1
    row = result["fixture_statistics"][0]
    assert row["statistic_entries"] == 2
    assert row["unique_statistic_fields"] == 2
    assert row["statistic_field_counts"] == {"accurateLongBalls": 1, "totalShots": 1}
    assert row["periods_observed"] == 2
    assert row["statistic_groups_observed"] == 2
    assert row["team_ids_in_statistics"] == []
    assert row["statistic_observations"][0] == {
        "period": "all",
        "group_key": "shots",
        "group_name": "Shots",
        "metric_key": "totalShots",
        "metric_name": "Total shots",
        "kind": "value",
        "higher_is": "better",
        "home": {"display": "12", "value": 12, "total": None},
        "away": {"display": "8", "value": 8, "total": None},
    }
    ratio = row["statistic_observations"][1]
    assert ratio["kind"] == "ratio"
    assert ratio["home"] == {"display": "7/28 (25%)", "value": 7, "total": 28}
    assert ratio["away"] == {"display": "25/38 (66%)", "value": 25, "total": 38}
    assert result["summary"]["unique_statistic_fields"] == ["accurateLongBalls", "totalShots"]


def test_lifecycle_synonyms_and_string_scores_are_eligible(tmp_path):
    path = tmp_path / "qualification_report.json"
    _qualification(path, [
        _record("Premier League", "ft", "2026-11-26T12:00:00Z", lifecycle="FT", home_score="2", away_score="1"),
        _record("La Liga", "full", "2026-11-25T12:00:00Z", lifecycle="Full Time"),
        _record("Serie A", "match-finished", "2026-11-24T12:00:00Z", lifecycle="Match Finished"),
    ])
    _, selected = load_recent_target_fixtures(path)
    assert {row["provider_event_id"] for row in selected} == {"ft", "full", "match-finished"}
