from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import date
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..source_control import require_source_operation

SOURCE_ID = "api-football"
BASE_URL = "https://v3.football.api-sports.io"
API_KEY_ENV = "APISPORTS_API_KEY"
USER_AGENT = "OpenFooty-Data-Engine/0.1 API-Football free-tier adapter"
FREE_DAILY_LIMIT = 100
FREE_PER_MINUTE_LIMIT = 10
DEFAULT_REQUEST_GAP_SECONDS = 6.2
DEFAULT_MAX_REQUESTS_PER_RUN = 7


class APIFootballError(RuntimeError):
    """Safe provider error; API keys and request headers are never included."""


class APIFootballRateLimitError(APIFootballError):
    """Provider rate limit reached; the adapter never retries automatically."""


class APIFootballQuotaError(APIFootballError):
    """Free-tier or per-run request budget would be exceeded."""


def _integer(value: object) -> int | None:
    try:
        return int(value) if value is not None and str(value).strip() else None
    except (TypeError, ValueError):
        return None


def _safe_errors(errors: object, api_key: str) -> object:
    sensitive = {"key", "api_key", "apikey", "authorization", "token", "secret"}
    if isinstance(errors, dict):
        return {
            str(key): str(value).replace(api_key, "[redacted]")[:240]
            for key, value in errors.items()
            if str(key).casefold() not in sensitive
        }
    if isinstance(errors, list):
        return [str(value).replace(api_key, "[redacted]")[:240] for value in errors[:8]]
    return str(errors).replace(api_key, "[redacted]")[:500]


class APIFootballClient:
    """API-Football v3 client with source gating and conservative free-tier limits."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        timeout: int = 20,
        request_gap_seconds: float = DEFAULT_REQUEST_GAP_SECONDS,
        max_requests_per_run: int = DEFAULT_MAX_REQUESTS_PER_RUN,
        opener: Callable[..., Any] = urlopen,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
        source_controls_path=None,
    ):
        self.api_key = (api_key or os.getenv(API_KEY_ENV) or "").strip()
        if not self.api_key:
            raise APIFootballError(f"API-Football key missing; configure {API_KEY_ENV}.")
        if request_gap_seconds < DEFAULT_REQUEST_GAP_SECONDS:
            raise ValueError(
                f"request_gap_seconds must be at least {DEFAULT_REQUEST_GAP_SECONDS} to respect the Free-plan minute limit"
            )
        if max_requests_per_run < 1 or max_requests_per_run > DEFAULT_MAX_REQUESTS_PER_RUN:
            raise ValueError(
                f"max_requests_per_run must be between 1 and {DEFAULT_MAX_REQUESTS_PER_RUN}"
            )
        self.timeout = timeout
        self.request_gap_seconds = float(request_gap_seconds)
        self.max_requests_per_run = int(max_requests_per_run)
        self.opener = opener
        self.sleep_fn = sleep_fn
        self.monotonic_fn = monotonic_fn
        self.source_controls_path = source_controls_path
        self.request_count = 0
        self.data_request_count = 0
        self.last_paging: dict[str, Any] = {}
        self.last_quota: dict[str, Any] = {}
        self.last_raw_sha256: str | None = None
        self._last_request_at: float | None = None
        self._reserved_data_requests = 0

    def _require(self, operation: str) -> None:
        if self.source_controls_path is None:
            require_source_operation(SOURCE_ID, operation)
        else:
            require_source_operation(SOURCE_ID, operation, path=self.source_controls_path)

    def _wait_for_slot(self) -> None:
        now = self.monotonic_fn()
        if self._last_request_at is not None:
            elapsed = max(0.0, now - self._last_request_at)
            delay = max(0.0, self.request_gap_seconds - elapsed)
            if delay:
                self.sleep_fn(delay)
        self._last_request_at = self.monotonic_fn()

    def _capture_quota(self, headers: Any) -> None:
        def get_header(*names: str) -> int | None:
            for name in names:
                value = headers.get(name) if headers is not None else None
                parsed = _integer(value)
                if parsed is not None:
                    return parsed
            return None

        values = {
            "daily_limit": get_header("x-ratelimit-requests-limit"),
            "daily_remaining": get_header("x-ratelimit-requests-remaining"),
            "minute_limit": get_header("X-RateLimit-Limit"),
            "minute_remaining": get_header("X-RateLimit-Remaining"),
        }
        self.last_quota.update({key: value for key, value in values.items() if value is not None})

    def _request_payload(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        *,
        operation: str,
        count_as_data: bool,
    ) -> dict[str, Any]:
        self._require(operation)
        if count_as_data:
            if self._reserved_data_requests < 1:
                raise APIFootballQuotaError("Call status() and ensure_free_tier_budget() before data requests.")
            if self.data_request_count >= self.max_requests_per_run:
                raise APIFootballQuotaError(
                    f"Per-run API-Football cap reached ({self.max_requests_per_run} data requests)."
                )
            if self.data_request_count >= self._reserved_data_requests:
                raise APIFootballQuotaError("Reserved API-Football data request budget is exhausted.")
            remaining = self.last_quota.get("daily_remaining")
            if remaining is not None and remaining <= 0:
                raise APIFootballQuotaError("API-Football daily quota is exhausted; no request sent.")

        query = urlencode(params or {}, doseq=True)
        url = f"{BASE_URL}/{endpoint.lstrip('/')}"
        if query:
            url = f"{url}?{query}"
        request = Request(
            url,
            headers={
                "x-apisports-key": self.api_key,
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
        )
        self._wait_for_slot()
        try:
            with self.opener(request, timeout=self.timeout) as response:
                status_code = getattr(response, "status", None) or response.getcode()
                body = response.read()
                headers = response.headers
        except HTTPError as exc:
            self._capture_quota(exc.headers)
            self.request_count += 1
            if count_as_data:
                self.data_request_count += 1
            if exc.code == 429:
                raise APIFootballRateLimitError(
                    "API-Football HTTP 429; stop this run and do not retry automatically."
                ) from exc
            if exc.code in (401, 403):
                raise APIFootballError(
                    f"API-Football authentication/authorization failed (HTTP {exc.code}); verify APISPORTS_API_KEY and Free-plan access."
                ) from exc
            raise APIFootballError(f"API-Football HTTP request failed (HTTP {exc.code}).") from exc
        except (URLError, TimeoutError, OSError) as exc:
            self.request_count += 1
            if count_as_data:
                self.data_request_count += 1
            raise APIFootballError("API-Football network request failed or timed out.") from exc

        self.request_count += 1
        if count_as_data:
            self.data_request_count += 1
        self._capture_quota(headers)
        self.last_raw_sha256 = hashlib.sha256(body).hexdigest()
        if status_code == 429:
            raise APIFootballRateLimitError(
                "API-Football HTTP 429; stop this run and do not retry automatically."
            )
        if status_code in (401, 403):
            raise APIFootballError(
                f"API-Football authentication/authorization failed (HTTP {status_code}); verify APISPORTS_API_KEY and Free-plan access."
            )
        if status_code != 200:
            raise APIFootballError(f"API-Football HTTP request failed (HTTP {status_code}).")
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise APIFootballError("API-Football returned invalid JSON.") from exc
        if not isinstance(payload, dict):
            raise APIFootballError("API-Football returned an unexpected response.")
        errors = payload.get("errors")
        if errors:
            raise APIFootballError(
                f"API-Football rejected endpoint '{endpoint}': {_safe_errors(errors, self.api_key)}"
            )
        return payload

    def status(self) -> dict[str, Any]:
        """Read the account plan and quota without retaining account identity fields."""
        payload = self._request_payload(
            "status", operation="live_probe", count_as_data=False
        )
        data = payload.get("response")
        if isinstance(data, list):
            data = data[0] if data and isinstance(data[0], dict) else {}
        if not isinstance(data, dict):
            raise APIFootballError("API-Football status endpoint returned an unexpected schema.")
        subscription = data.get("subscription") or {}
        requests = data.get("requests") or {}
        daily_limit = _integer(requests.get("limit_day")) or self.last_quota.get("daily_limit")
        daily_used = _integer(requests.get("current"))
        daily_remaining = self.last_quota.get("daily_remaining")
        if daily_remaining is None and daily_limit is not None and daily_used is not None:
            daily_remaining = max(0, daily_limit - daily_used)
        self.last_quota.update({
            "plan": str(subscription.get("plan") or "UNKNOWN"),
            "subscription_active": subscription.get("active"),
            "daily_limit": daily_limit,
            "daily_used": daily_used,
            "daily_remaining": daily_remaining,
            "minute_limit": self.last_quota.get("minute_limit"),
            "minute_remaining": self.last_quota.get("minute_remaining"),
        })
        return dict(self.last_quota)

    def ensure_free_tier_budget(self, requests_needed: int) -> dict[str, Any]:
        if requests_needed < 1:
            raise ValueError("requests_needed must be positive")
        if not self.last_quota.get("plan"):
            raise APIFootballQuotaError("Call status() and verify the account plan before data collection.")
        if str(self.last_quota["plan"]).casefold() != "free":
            raise APIFootballQuotaError("The account is not on the Free plan; this project does not use paid tiers.")
        if self.last_quota.get("subscription_active") is False:
            raise APIFootballQuotaError("API-Football subscription is inactive.")
        if requests_needed > self.max_requests_per_run:
            raise APIFootballQuotaError(
                f"Requested {requests_needed} calls exceeds the per-run cap of {self.max_requests_per_run}."
            )
        daily_remaining = self.last_quota.get("daily_remaining")
        if daily_remaining is None:
            raise APIFootballQuotaError("Daily remaining quota is unknown; fail closed before collection.")
        # Reserve one additional request for the status/quota probe itself.
        required_daily = requests_needed + 1
        if daily_remaining < required_daily:
            raise APIFootballQuotaError(
                f"Only {daily_remaining} API-Football requests remain; {required_daily} are reserved for status plus data."
            )
        self._reserved_data_requests = requests_needed
        return dict(self.last_quota)

    def _request(self, endpoint: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        payload = self._request_payload(
            endpoint, params, operation="collection", count_as_data=True
        )
        self.last_paging = payload.get("paging") or {}
        rows = payload.get("response", [])
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise APIFootballError("API-Football response had an unexpected schema.")
        return rows

    def leagues(self, season: int | None = None) -> list[dict[str, Any]]:
        return self._request("leagues", {"season": season} if season is not None else {})

    def fixtures_by_date(self, fixture_date: str, timezone: str = "UTC") -> list[dict[str, Any]]:
        try:
            normalized = date.fromisoformat(str(fixture_date)).isoformat()
        except ValueError as exc:
            raise ValueError("fixture_date must be YYYY-MM-DD.") from exc
        return self._request("fixtures", {"date": normalized, "timezone": timezone})

    def teams(self, league_id: int, season: int) -> list[dict[str, Any]]:
        return self._request("teams", {"league": league_id, "season": season})

    def standings(self, league_id: int, season: int) -> list[dict[str, Any]]:
        return self._request("standings", {"league": league_id, "season": season})

    def last_fixtures(self, team_id: int, season: int, last: int = 10, league_id: int | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"team": team_id, "season": season, "last": min(max(int(last), 1), 20)}
        if league_id is not None:
            params["league"] = league_id
        return self._request("fixtures", params)

    def next_fixture(self, team_id: int, season: int, league_id: int | None = None) -> dict[str, Any] | None:
        params: dict[str, Any] = {"team": team_id, "season": season, "next": 1}
        if league_id is not None:
            params["league"] = league_id
        rows = self._request("fixtures", params)
        return rows[0] if rows else None

    def fixture_statistics(self, fixture_id: int) -> list[dict[str, Any]]:
        return self._request("fixtures/statistics", {"fixture": fixture_id})

    def injuries(self, team_id: int, season: int) -> list[dict[str, Any]]:
        return self._request("injuries", {"team": team_id, "season": season})

    def fixtures_for_league(
        self, league_id: int, season: int, from_date: str, to_date: str
    ) -> list[dict[str, Any]]:
        try:
            start = date.fromisoformat(str(from_date)).isoformat()
            end = date.fromisoformat(str(to_date)).isoformat()
        except ValueError as exc:
            raise ValueError("from_date and to_date must be YYYY-MM-DD.") from exc
        return self._request(
            "fixtures",
            {"league": league_id, "season": season, "from": start, "to": end},
        )

    def injuries_for_league(self, league_id: int, season: int) -> list[dict[str, Any]]:
        return self._request("injuries", {"league": league_id, "season": season})

    def fixture_lineups(self, fixture_id: int) -> list[dict[str, Any]]:
        return self._request("fixtures/lineups", {"fixture": fixture_id})

    def __enter__(self) -> "APIFootballClient":
        return self

    def __exit__(self, *_: Any) -> None:
        return None
