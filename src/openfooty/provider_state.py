"""Durable provider operational state and request ledger.

A provider failure is not an empty result. This module records the actual HTTP
status, provider error code, retry decision and cooldown so a collector can stop
retrying a permanent refusal while other providers continue.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Mapping

SCHEMA_VERSION = "provider-state-v1"
DEFAULT_STATE_PATH = Path("data") / "provider_state" / "provider_state.jsonl"

READY = "READY"
MISSING_CREDENTIAL = "MISSING_CREDENTIAL"
ENTITLEMENT_BLOCKED = "ENTITLEMENT_BLOCKED"
QUOTA_EXHAUSTED = "QUOTA_EXHAUSTED"
RATE_LIMITED = "RATE_LIMITED"
TEMPORARILY_UNAVAILABLE = "TEMPORARILY_UNAVAILABLE"
DISABLED_BY_POLICY = "DISABLED_BY_POLICY"
QUALITY_QUARANTINED = "QUALITY_QUARANTINED"
FAILED = "FAILED"

PROVIDER_STATES = frozenset({
    READY, MISSING_CREDENTIAL, ENTITLEMENT_BLOCKED, QUOTA_EXHAUSTED,
    RATE_LIMITED, TEMPORARILY_UNAVAILABLE, DISABLED_BY_POLICY,
    QUALITY_QUARANTINED, FAILED,
})
PERMANENT_STATES = frozenset({
    MISSING_CREDENTIAL, ENTITLEMENT_BLOCKED, DISABLED_BY_POLICY,
})
COOLDOWN_STATES = frozenset({RATE_LIMITED, QUOTA_EXHAUSTED, TEMPORARILY_UNAVAILABLE})
DEFAULT_COOLDOWN_SECONDS = {
    RATE_LIMITED: 60,
    QUOTA_EXHAUSTED: 3600,
    TEMPORARILY_UNAVAILABLE: 300,
}


class ProviderStateError(ValueError):
    """The provider state record or input is not valid."""


def _utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None or value.utcoffset() is None:
        raise ProviderStateError("provider state timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return _utc(value).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_retry_after(value: object, *, now: datetime) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return max(0.0, float(value))
    text = str(value).strip()
    if not text:
        return None
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        parsed = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return max(0.0, (parsed - now).total_seconds())


def _error_fields(body: bytes | str | None) -> tuple[str, str]:
    if not body:
        return "", ""
    text = body.decode("utf-8", errors="replace") if isinstance(body, bytes) else str(body)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return "", text.strip()[:500]
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        code = error.get("code") or error.get("type") or ""
        message = error.get("message") or error.get("detail") or ""
        return str(code)[:200], str(message)[:500]
    if isinstance(error, str):
        return "", error[:500]
    if isinstance(payload, dict):
        return str(payload.get("code") or "")[:200], str(payload.get("message") or "")[:500]
    return "", text.strip()[:500]


def classify_http_response(
    status: int | None,
    body: bytes | str | None = None,
    headers: Mapping[str, Any] | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return the operational state for one provider response."""
    current = _utc(now)
    error_code, error_message = _error_fields(body)
    retry_after = _parse_retry_after((headers or {}).get("Retry-After"), now=current)
    if status == 200:
        state, reason, permanent = READY, "", False
    elif status in (401, 403):
        state = MISSING_CREDENTIAL if status == 401 else ENTITLEMENT_BLOCKED
        reason = "credential_rejected" if status == 401 else "access_forbidden"
        permanent = True
    elif status == 402:
        state, reason, permanent = ENTITLEMENT_BLOCKED, "payment_required", True
    elif status == 429:
        lowered = f"{error_code} {error_message}".lower()
        if "quota" in lowered or "allowance" in lowered or "exceeded" in lowered:
            state, reason, permanent = QUOTA_EXHAUSTED, "quota_exhausted", False
        else:
            state, reason, permanent = RATE_LIMITED, "rate_limited", False
    elif status is not None and 500 <= status <= 599:
        state, reason, permanent = TEMPORARILY_UNAVAILABLE, "provider_unavailable", False
    elif status is None:
        state, reason, permanent = TEMPORARILY_UNAVAILABLE, "transport_failure", False
    else:
        state, reason, permanent = FAILED, "unexpected_http_status", False
    cooldown_until = None
    if state in COOLDOWN_STATES:
        if retry_after is None:
            retry_after = float(DEFAULT_COOLDOWN_SECONDS[state])
        cooldown_until = _iso(current + timedelta(seconds=retry_after))
    return {
        "state": state,
        "reason": reason,
        "permanent": permanent,
        "http_status": status,
        "error_code": error_code,
        "error_message": error_message,
        "retry_after_seconds": retry_after,
        "cooldown_until_utc": cooldown_until,
        "classified_at_utc": _iso(current),
    }


class ProviderStateStore:
    """Append-only JSONL ledger of provider requests and resulting states."""

    def __init__(self, path: str | Path = DEFAULT_STATE_PATH):
        self.path = Path(path)

    def _read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                records.append(row)
        return records

    def _append(self, record: Mapping[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(dict(record), sort_keys=True, separators=(",", ":")) + "\n"
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())

    def record_request(
        self,
        provider: str,
        *,
        operation: str,
        endpoint: str,
        http_status: int | None,
        body: bytes | str | None = None,
        headers: Mapping[str, Any] | None = None,
        request_number: int | None = None,
        budget_before: int | None = None,
        budget_after: int | None = None,
        result_count: int | None = None,
        evidence_path: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        if not provider or not provider.strip():
            raise ProviderStateError("provider is required")
        classification = classify_http_response(http_status, body, headers, now=now)
        record = {
            "schema_version": SCHEMA_VERSION,
            "provider": provider.strip(),
            "operation": operation,
            "endpoint": endpoint,
            "request_number": request_number,
            "budget_before": budget_before,
            "budget_after": budget_after,
            "result_count": result_count,
            "evidence_path": evidence_path,
            **classification,
            "updated_at_utc": _iso(now or datetime.now(timezone.utc)),
        }
        self._append(record)
        return record

    def set_state(
        self,
        provider: str,
        state: str,
        *,
        reason: str,
        cooldown_until_utc: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        if state not in PROVIDER_STATES:
            raise ProviderStateError(f"Unknown provider state: {state}")
        record = {
            "schema_version": SCHEMA_VERSION,
            "provider": provider,
            "operation": "state_change",
            "state": state,
            "reason": reason,
            "permanent": state in PERMANENT_STATES,
            "cooldown_until_utc": cooldown_until_utc,
            "updated_at_utc": _iso(now or datetime.now(timezone.utc)),
        }
        self._append(record)
        return record

    def current(self, provider: str) -> dict[str, Any] | None:
        current = None
        for row in self._read_all():
            if row.get("provider") == provider:
                current = row
        return current

    def is_available(self, provider: str, *, now: datetime | None = None) -> tuple[bool, dict[str, Any] | None]:
        record = self.current(provider)
        if record is None:
            return True, None
        state = record.get("state")
        if state in PERMANENT_STATES or state == DISABLED_BY_POLICY:
            return False, record
        if state in COOLDOWN_STATES:
            until = record.get("cooldown_until_utc")
            if until:
                try:
                    deadline = datetime.fromisoformat(str(until).replace("Z", "+00:00"))
                except ValueError:
                    return False, record
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                if deadline > _utc(now):
                    return False, record
        return True, record

    def summary(self) -> dict[str, Any]:
        latest: dict[str, dict[str, Any]] = {}
        for row in self._read_all():
            provider = str(row.get("provider") or "")
            if provider:
                latest[provider] = row
        return {
            "schema_version": SCHEMA_VERSION,
            "providers": latest,
            "counts": {
                state: sum(1 for row in latest.values() if row.get("state") == state)
                for state in sorted(PROVIDER_STATES)
            },
        }
