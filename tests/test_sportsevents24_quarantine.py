import json
from datetime import datetime, timezone

import pytest

from openfooty import source_control
from openfooty.sportsevents24_quarantine import (
    MIN_REQUEST_INTERVAL_SECONDS,
    collect_quarantine,
)


class FakeResponse:
    def __init__(self, body, *, status=200, headers=None):
        self.body = body
        self.status = status
        self.headers = headers or {"Content-Type": "application/json"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, *_args):
        return self.body


def controls_file(tmp_path, *, enabled=True, operations=None):
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    payload = json.loads((root / "config/source_controls.json").read_text())
    payload["global"]["enabled"] = True
    source = payload["sources"]["sportsevents24"]
    source["enabled"] = enabled
    source["status"] = "QUARANTINE_ONLY"
    source["activity_permissions"]["technical_evaluation"] = True
    source["activity_permissions"]["quarantine_retention"] = True
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def event(event_id=414765):
    return {
        "id": event_id,
        "tournamentId": 5473,
        "tournament": "Roshn Saudi League 2026/27",
        "sportId": 1,
        "country": "SA",
        "teamHome": "Al Fateh",
        "teamAway": "Al Riyadh",
        "startsAt": "2026-11-26T14:25:00.000000Z",
        "localStartsAt": "2026-11-26T17:25:00",
        "timeZone": "Asia/Riyadh",
        "timeZoneConfidence": "high",
        "location": "Prince Abdullah Bin Jalawi Sport City Stadium (Al-Ahsa)",
        "result": "",
        "category": "upcoming",
        "updatedAt": "2026-11-10T02:04:52.095627Z",
    }


def payload(events, cursor=None):
    return json.dumps({
        "data": events,
        "nextCursor": cursor,
        "usage": {"requests": 1, "rows": len(events), "requestsRemaining": 99, "rowsRemaining": 4991},
    }).encode()


def test_quarantine_collection_blocks_before_network_when_source_switch_off(tmp_path):
    control = controls_file(tmp_path, enabled=False)
    calls = []

    with pytest.raises(source_control.SourceControlError, match="source switch is OFF"):
        collect_quarantine(
            tmp_path / "out",
            control_path=control,
            opener=lambda *_args, **_kwargs: calls.append("unexpected"),
            retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
        )
    assert calls == []


def test_quarantine_collection_requires_explicit_permission(tmp_path):
    from openfooty.source_control import operation_is_allowed

    controls = controls_file(tmp_path, enabled=True)
    assert "allowed_operations" not in json.loads(controls.read_text(encoding="utf-8"))["sources"]["sportsevents24"]
    assert operation_is_allowed("sportsevents24", "quarantine_collection", path=controls)
    assert operation_is_allowed("sportsevents24", "collection", path=controls)
def test_collects_and_normalizes_saudi_fixtures_to_quarantine(tmp_path):
    control = controls_file(tmp_path)
    calls = []

    def opener(request, timeout):
        calls.append((request.full_url, timeout, request.get_header("User-agent")))
        return FakeResponse(payload([event()]))

    result = collect_quarantine(
        tmp_path / "out",
        control_path=control,
        opener=opener,
        retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
        sleep=lambda _: pytest.fail("single page should not sleep"),
    )
    report = json.loads((tmp_path / "out" / "fixtures.json").read_text())
    fixture = report["fixtures"][0]

    assert result["decision"] == "QUARANTINE_COLLECTION_CAPTURED"
    assert result["requests_attempted"] == 1
    assert result["fixture_count"] == 1
    assert len(calls) == 1
    assert "tournament_id=5473" in calls[0][0]
    assert "from=2026-11-23" in calls[0][0]
    assert "to=2026-11-30" in calls[0][0]
    assert calls[0][1] == 25
    assert "OpenFooty-Data-Engine" in calls[0][2]
    assert fixture["provider_event_id"] == "414765"
    assert fixture["home_team"] == "Al Fateh"
    assert fixture["away_team"] == "Al Riyadh"
    assert fixture["kickoff_utc"] == "2026-11-26T14:25:00.000000Z"
    assert fixture["timezone"] == "Asia/Riyadh"
    assert fixture["timezone_confidence"] == "high"
    assert fixture["lifecycle_status"] == "unknown"
    assert fixture["provider_category"] == "upcoming"
    assert report["source_permissions"]["status"] == "QUARANTINE_ONLY"
    assert report["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert report["source_permissions"]["activity_permissions"]["canonical_ingestion"] is True
    assert report["source_permissions"]["activity_permissions"]["training"] is True
    assert report["source_permissions"]["activity_permissions"]["prediction"] is True
    assert report["canonical_ingestion_executed"] is False
    assert report["prediction_use_executed"] is False
    assert report["training_use_executed"] is False
    assert report["record_level_quality_gate_required"] is True
    assert report["redistribution_authorized"] is True
    assert report["storage_boundary"] == "quarantine_only"
    assert len(list((tmp_path / "out" / "raw").glob("*.json"))) == 1


def test_paginates_with_same_filters_and_respects_request_interval(tmp_path):
    control = controls_file(tmp_path)
    calls = []
    sleeps = []
    responses = [
        FakeResponse(payload([event(1)], cursor="opaque-next")),
        FakeResponse(payload([event(2)])),
    ]

    def opener(request, timeout):
        calls.append(request.full_url)
        return responses.pop(0)

    result = collect_quarantine(
        tmp_path / "out",
        control_path=control,
        opener=opener,
        retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
        sleep=sleeps.append,
    )
    report = json.loads((tmp_path / "out" / "fixtures.json").read_text())
    assert result["requests_attempted"] == 2
    assert result["fixture_count"] == 2
    assert "tournament_id=5473" in calls[0]
    assert "tournament_id=5473" in calls[1]
    assert "cursor=opaque-next" in calls[1]
    assert sleeps == [MIN_REQUEST_INTERVAL_SECONDS]
    assert report["collection_status"] == "complete"


def test_rate_limit_is_recorded_without_retry_or_bypass(tmp_path):
    control = controls_file(tmp_path)
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(
            b'{"error":{"code":"rate_limit"}}',
            status=429,
            headers={"Retry-After": "60"},
        )

    result = collect_quarantine(
        tmp_path / "out",
        control_path=control,
        opener=opener,
        retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
    )
    report = json.loads((tmp_path / "out" / "fixtures.json").read_text())
    assert len(calls) == 1
    assert result["decision"] == "QUARANTINE_COLLECTION_PARTIAL"
    assert report["failures"][0]["failure_type"] == "rate_limit"
    assert report["failures"][0]["retry_after"] == "60"


def test_retries_transient_server_errors_with_bounded_backoff(tmp_path):
    control = controls_file(tmp_path)
    calls = []
    sleeps = []
    responses = [
        FakeResponse(b"temporary unavailable", status=503, headers={"Retry-After": "2"}),
        FakeResponse(b"temporary unavailable", status=503),
        FakeResponse(payload([event()])),
    ]

    def opener(request, timeout):
        calls.append(request.full_url)
        return responses.pop(0)

    result = collect_quarantine(
        tmp_path / "out",
        control_path=control,
        opener=opener,
        retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
        sleep=sleeps.append,
    )
    report = json.loads((tmp_path / "out" / "fixtures.json").read_text())
    assert result["decision"] == "QUARANTINE_COLLECTION_CAPTURED"
    assert result["requests_attempted"] == 3
    assert result["fixture_count"] == 1
    assert len(calls) == 3
    assert sleeps[0] >= MIN_REQUEST_INTERVAL_SECONDS
    assert sleeps[1] >= MIN_REQUEST_INTERVAL_SECONDS * 2
    assert report["pages"][0]["attempt_count"] == 3
    assert [attempt["http_status"] for attempt in report["pages"][0]["attempts"]] == [503, 503, 200]
    assert len(list((tmp_path / "out" / "raw").glob("*.json"))) == 3


def test_transient_server_error_stops_after_retry_budget(tmp_path):
    control = controls_file(tmp_path)
    calls = []
    sleeps = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(b"temporary unavailable", status=503)

    result = collect_quarantine(
        tmp_path / "out",
        control_path=control,
        opener=opener,
        retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
        sleep=sleeps.append,
    )
    report = json.loads((tmp_path / "out" / "fixtures.json").read_text())
    assert result["decision"] == "QUARANTINE_COLLECTION_PARTIAL"
    assert result["requests_attempted"] == 3
    assert len(calls) == 3
    assert len(sleeps) == 2
    assert report["failures"][0]["http_status"] == 503
    assert report["failures"][0]["retry_exhausted"] is True
    assert report["failures"][0]["attempts"] == 3


def test_future_window_cannot_exceed_api_limit(tmp_path):
    control = controls_file(tmp_path)
    calls = []

    with pytest.raises(ValueError, match="30 days"):
        collect_quarantine(
            tmp_path / "out",
            control_path=control,
            opener=lambda *_args, **_kwargs: calls.append("unexpected"),
            retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
            to_date="2027-01-01",
        )
    assert calls == []
