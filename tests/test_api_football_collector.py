from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "collect_api_football_future_fixtures.py"
SPEC = importlib.util.spec_from_file_location("collect_api_football_future_fixtures", SCRIPT_PATH)
COLLECTOR = importlib.util.module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(COLLECTOR)


def fixture_row(fixture_id: int = 123, kickoff: str = "2026-11-30T12:00:00+00:00", status: str = "NS"):
    return {
        "fixture": {
            "id": fixture_id,
            "date": kickoff,
            "status": {"short": status, "long": "Not Started", "elapsed": None},
            "venue": {"name": "Emirates Stadium", "city": "London"},
        },
        "league": {"id": 39, "name": "Premier League", "country": "England", "season": 2026, "round": "Regular Season - 13"},
        "teams": {
            "home": {"id": 42, "name": "Arsenal"},
            "away": {"id": 33, "name": "Manchester United"},
        },
        "goals": {"home": None, "away": None},
    }


def test_normalize_fixture_preserves_utc_identity_and_lifecycle():
    row = COLLECTOR.normalize_fixture(fixture_row(), "2026-11-29T12:00:00Z")
    assert row["provider_fixture_id"] == "123"
    assert row["provider_competition_id"] == "39"
    assert row["kickoff_utc"] == "2026-11-30T12:00:00Z"
    assert row["time_valid"] is True
    assert row["identity_valid"] is True
    assert row["status_normalized"] == "scheduled"
    assert row["home_score"] is None
    assert row["away_score"] is None


def test_normalize_fixture_fails_closed_for_naive_kickoff_and_unknown_status():
    row = COLLECTOR.normalize_fixture(
        fixture_row(kickoff="2026-11-30T12:00:00", status="XYZ"),
        "2026-11-29T12:00:00Z",
    )
    assert row["kickoff_utc"] is None
    assert row["time_valid"] is False
    assert row["status_normalized"] == "unknown"


def test_collect_window_is_quarantine_only_and_records_duplicates(tmp_path):
    class FakeClient:
        request_gap_seconds = 6.2
        max_requests_per_run = 7
        request_count = 0
        data_request_count = 0
        last_raw_sha256 = None
        last_quota = {"plan": "Free", "daily_remaining": 90}

        def status(self):
            self.request_count += 1
            return {"plan": "Free", "daily_remaining": 90}

        def ensure_free_tier_budget(self, requests_needed):
            self.planned = requests_needed

        def fixtures_by_date(self, fixture_date, timezone="UTC"):
            self.request_count += 1
            self.data_request_count += 1
            self.last_raw_sha256 = f"hash-{fixture_date}"
            return [fixture_row()]

    client = FakeClient()
    targets = [{"name": "Premier League", "region": "England"}]
    report = COLLECTOR.collect_window(
        start_date=date(2026, 11, 30),
        days=2,
        client=client,
        targets=targets,
        output_dir=tmp_path,
    )
    assert client.planned == 2
    assert client.data_request_count == 2
    assert report["summary"]["all_competition_fixture_count"] == 2
    assert report["summary"]["target_competition_fixture_count"] == 2
    assert report["summary"]["duplicate_fixture_ids"] == ["123"]
    assert report["summary"]["missing_target_competitions"] == []
    assert report["coverage_counted"] is False
    assert report["canonical_ingestion"] is False
    assert report["training_use"] is False
    assert report["prediction_use"] is False
    assert report["raw_response_sha256_by_date"] == {
        "2026-11-30": "hash-2026-11-30",
        "2026-12-01": "hash-2026-12-01",
    }
    assert (tmp_path / "api_football_future_fixtures.json").is_file()
