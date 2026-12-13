import json
from datetime import date

import pytest

from openfooty.goal_api_ligue2_trial import parse_fixture, resolve_ligue2_league, run_trial


class FakeResponse:
    status = 200
    headers = {"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "999"}

    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def read(self):
        return self.body


def test_resolves_exact_ligue2_by_country():
    payload = {"data": [
        {"id": "x", "name": "Ligue 2", "countryName": "Other"},
        {"id": "fr-l2", "name": "Ligue 2", "countryName": "France"},
    ]}
    assert resolve_ligue2_league(payload) == ("fr-l2", "EXACT_NAME_AND_COUNTRY")


def test_ambiguous_exact_league_is_not_guessed():
    payload = {"data": [{"id": "1", "name": "Ligue 2"}, {"id": "2", "name": "Ligue 2"}]}
    assert resolve_ligue2_league(payload) == (None, "AMBIGUOUS_EXACT_LEAGUE_MATCH")


def test_fixture_requires_timezone_aware_utc_and_preserves_status():
    row = {"id": "fx1", "homeTeam": {"id": "h", "name": "Rodez"},
           "awayTeam": {"id": "a", "name": "Stade de Reims"},
           "kickoffUtc": "2026-12-07T19:45:00.000Z", "matchStatus": "SCHEDULED"}
    result = parse_fixture(row, "2026-12-07")
    assert result["kickoff_utc_valid"] is True
    assert result["query_date_matches_kickoff_utc"] is True
    assert result["active_scheduled_candidate"] is True
    assert result["rodez_reims_pair_candidate"] is True
    assert result["missing_required_fields"] == []


def test_fixture_rejects_naive_or_non_utc_time():
    row = {"id": "fx1", "homeTeam": {"id": "h", "name": "A"},
           "awayTeam": {"id": "a", "name": "B"},
           "kickoffUtc": "2026-12-07T19:45:00", "matchStatus": "SCHEDULED"}
    assert parse_fixture(row, "2026-12-07")["kickoff_utc_valid"] is False
    row["kickoffUtc"] = "2026-12-07T20:45:00+01:00"
    assert parse_fixture(row, "2026-12-07")["kickoff_utc_valid"] is False


def test_missing_api_key_skips_without_requests(tmp_path):
    report = run_trial(None, tmp_path, start_date=date(2026, 11, 28), days=10)
    assert report["status"] == "SKIPPED_MISSING_API_KEY"
    assert report["requests_attempted"] == 0


def test_trial_uses_exact_league_and_date_filtered_fixture_calls(tmp_path):
    calls = []

    def opener(request, timeout=20):
        calls.append(request.full_url)
        if "/leagues?" in request.full_url:
            return FakeResponse({"data": [{"id": "fr-l2", "name": "Ligue 2", "countryName": "France"}]})
        return FakeResponse({"data": [{"id": "fx1", "homeTeam": {"id": "h", "name": "Rodez"},
                                       "awayTeam": {"id": "a", "name": "Stade de Reims"},
                                       "kickoffUtc": "2026-12-07T19:45:00Z", "matchStatus": "SCHEDULED"}],
                             "pagination": {"hasMore": False, "limit": 100, "offset": 0}})

    report = run_trial("test-key", tmp_path, start_date=date(2026, 12, 7), days=1,
                       opener=opener, sleep=lambda _: None)
    assert report["status"] == "COMPLETED"
    assert report["requests_attempted"] == 2
    assert report["summary"]["rodez_reims_pair_candidate_observed"] is True
    assert "leagueId=fr-l2" in calls[1]


def test_http_429_stops_without_retry(tmp_path):
    calls = []

    def opener(request, timeout=20):
        calls.append(request.full_url)
        return FakeResponse({"error": "rate limited"})

    # Simulate a rate-limit response using a response with HTTP status 429.
    class RateLimitedResponse(FakeResponse):
        status = 429

    def rate_limited_opener(request, timeout=20):
        calls.append(request.full_url)
        return RateLimitedResponse({"error": "rate limited"})

    report = run_trial("test-key", tmp_path, start_date=date(2026, 12, 7), days=1,
                       opener=rate_limited_opener, sleep=lambda _: None)
    assert report["status"] == "STOPPED"
    assert report["stop_reason"] == "HTTP_429"
    assert report["requests_attempted"] == 1
    assert len(calls) == 1


def test_rejects_more_than_maximum_trial_days(tmp_path):
    with pytest.raises(ValueError, match="days must be between"):
        run_trial(None, tmp_path, days=15)
