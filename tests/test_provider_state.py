from datetime import datetime, timedelta, timezone
import json

from openfooty.provider_state import (
    ENTITLEMENT_BLOCKED,
    RATE_LIMITED,
    READY,
    TEMPORARILY_UNAVAILABLE,
    ProviderStateStore,
    classify_http_response,
)


def test_http_402_preserves_provider_error_code_and_blocks_permanently():
    result = classify_http_response(
        402,
        json.dumps({"error": {"code": "free_trial_ended", "message": "trial over"}}),
    )
    assert result["state"] == ENTITLEMENT_BLOCKED
    assert result["permanent"] is True
    assert result["error_code"] == "free_trial_ended"
    assert result["error_message"] == "trial over"


def test_http_429_honours_retry_after_and_expires():
    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    result = classify_http_response(429, b"", {"Retry-After": "30"}, now=now)
    assert result["state"] == RATE_LIMITED
    assert result["retry_after_seconds"] == 30
    assert result["cooldown_until_utc"] == "2026-12-16T10:00:30Z"


def test_http_503_is_temporary_and_http_200_is_ready():
    assert classify_http_response(503)["state"] == TEMPORARILY_UNAVAILABLE
    assert classify_http_response(200)["state"] == READY


def test_state_store_persists_permanent_block_and_allows_cooldown_to_expire(tmp_path):
    path = tmp_path / "provider_state.jsonl"
    store = ProviderStateStore(path)
    store.record_request(
        "datasportsapi", operation="collection", endpoint="/fixtures",
        http_status=402, body=b'{"error":{"code":"free_trial_ended"}}',
    )
    available, record = store.is_available("datasportsapi")
    assert available is False
    assert record["state"] == ENTITLEMENT_BLOCKED

    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    store.record_request(
        "other", operation="collection", endpoint="/x",
        http_status=429, headers={"Retry-After": "10"}, now=now,
    )
    assert store.is_available("other", now=now)[0] is False
    assert store.is_available("other", now=now + timedelta(seconds=11))[0] is True


def test_state_summary_uses_latest_record_per_provider(tmp_path):
    store = ProviderStateStore(tmp_path / "state.jsonl")
    store.record_request("p", operation="collection", endpoint="/a", http_status=503)
    store.record_request("p", operation="collection", endpoint="/a", http_status=200)
    summary = store.summary()
    assert summary["providers"]["p"]["state"] == READY
    assert summary["counts"][READY] == 1


def test_429_without_retry_after_still_sets_a_cooldown():
    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    result = classify_http_response(429, b"", now=now)
    assert result["state"] == "RATE_LIMITED"
    assert result["cooldown_until_utc"] == "2026-12-16T10:01:00Z"


def test_quota_error_body_is_distinguished_from_a_short_rate_limit():
    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    body = b'{"error":{"code":"quota_exceeded","message":"daily allowance exhausted"}}'
    result = classify_http_response(429, body, now=now)
    assert result["state"] == "QUOTA_EXHAUSTED"
    assert result["cooldown_until_utc"] == "2026-12-16T11:00:00Z"
