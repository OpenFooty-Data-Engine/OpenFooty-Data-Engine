"""Bounded technical clients for API Ninjas and API-Football.

These clients do not persist data or promote observations. Callers must pass an
explicit request budget and keep qualification output separate from canonical
datasets. Network access occurs only when a client method is called.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .provider_policy import require_provider_operation


class ProviderAPIError(RuntimeError):
    """Provider request or response failure."""

    def __init__(self, provider: str, message: str, *, status_code: int | None = None):
        super().__init__(f"{provider}: {message}")
        self.provider = provider
        self.status_code = status_code


@dataclass(frozen=True)
class RequestEvidence:
    provider: str
    url: str
    retrieved_at_utc: str
    http_status: int
    response_sha256: str
    response_bytes: int
    response_body_base64: str
    request_number: int
    remaining_budget: int


class RequestBudget:
    """Thread-safe in-process request cap; not a cross-run quota ledger."""

    def __init__(self, maximum: int):
        if maximum < 1:
            raise ValueError("maximum must be at least one")
        self.maximum = maximum
        self.used = 0
        self._lock = threading.Lock()

    def reserve(self) -> tuple[int, int]:
        with self._lock:
            if self.used >= self.maximum:
                raise ProviderAPIError("request-budget", "request budget exhausted")
            self.used += 1
            return self.used, self.maximum - self.used


class _JSONClient:
    provider = "provider"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        budget: RequestBudget,
        timeout: float = 20.0,
        minimum_interval: float = 0.0,
        opener: Any = urlopen,
        clock: Any = time.monotonic,
        sleeper: Any = time.sleep,
    ):
        if not api_key or not api_key.strip():
            raise ProviderAPIError(self.provider, "API key is missing")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if minimum_interval < 0:
            raise ValueError("minimum_interval cannot be negative")
        self.api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")
        self.budget = budget
        self.timeout = timeout
        self.minimum_interval = minimum_interval
        self._opener = opener
        self._clock = clock
        self._sleeper = sleeper
        self._last_request_at: float | None = None
        self.evidence: list[RequestEvidence] = []
        self.requests_attempted = 0

    def _headers(self) -> dict[str, str]:
        raise NotImplementedError

    def _request(self, endpoint: str, params: Mapping[str, Any] | None = None) -> Any:
        clean_params = {
            key: value for key, value in (params or {}).items()
            if value is not None and value != ""
        }
        query = urlencode(clean_params)
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        if query:
            url = f"{url}?{query}"

        request_number, remaining = self.budget.reserve()
        self.requests_attempted += 1
        if self._last_request_at is not None and self.minimum_interval:
            elapsed = self._clock() - self._last_request_at
            wait = self.minimum_interval - elapsed
            if wait > 0:
                self._sleeper(wait)
        self._last_request_at = self._clock()

        request = Request(url, headers=self._headers(), method="GET")
        try:
            with self._opener(request, timeout=self.timeout) as response:
                body = response.read()
                status = getattr(response, "status", 200)
        except HTTPError as exc:
            error_body = exc.read()
            self.evidence.append(RequestEvidence(
                provider=self.provider,
                url=url,
                retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
                http_status=int(exc.code),
                response_sha256=hashlib.sha256(error_body).hexdigest(),
                response_bytes=len(error_body),
                response_body_base64=base64.b64encode(error_body).decode("ascii"),
                request_number=request_number,
                remaining_budget=remaining,
            ))
            detail = error_body.decode("utf-8", errors="replace")[:500]
            raise ProviderAPIError(
                self.provider,
                f"HTTP {exc.code}; request stopped without retry. {detail}",
                status_code=exc.code,
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ProviderAPIError(self.provider, f"transport failure: {exc}") from exc

        digest = hashlib.sha256(body).hexdigest()
        self.evidence.append(RequestEvidence(
            provider=self.provider,
            url=url,
            retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
            http_status=int(status),
            response_sha256=digest,
            response_bytes=len(body),
            response_body_base64=base64.b64encode(body).decode("ascii"),
            request_number=request_number,
            remaining_budget=remaining,
        ))
        try:
            return json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderAPIError(self.provider, "response was not valid UTF-8 JSON") from exc


class APINinjasClient(_JSONClient):
    """API Ninjas football API client; provider IDs remain provider-scoped."""

    provider = "api_ninjas"
    DEFAULT_BASE_URL = "https://api.api-ninjas.com/v1"
    DOCUMENTED_FREE_COMPETITIONS = (
        "epl", "laliga", "bundesliga", "seriea",
        "ligue1", "ucl", "uel", "mls",
    )
    TARGET_COMPETITIONS = (
        "epl", "championship", "laliga", "laliga2", "bundesliga",
        "bundesliga2", "seriea", "serieb", "ligue1", "ligue2",
        "ucl", "uel", "uecl", "eredivisie", "primeiraliga", "mls",
        "scottishpremiership", "superlig", "saudiproleague",
        "worldcup", "afcon",
    )
    # Explicit provider-code mapping for every competition in
    # config/target_competitions.toml. Keep this mapping in sync with that
    # canonical project inventory; tests compare the key set to the registry.
    PROJECT_COMPETITION_CODES = {
        "eng-premier-league": "epl",
        "eng-championship": "championship",
        "esp-la-liga": "laliga",
        "esp-segunda-division": "laliga2",
        "de-bundesliga": "bundesliga",
        "de-2-bundesliga": "bundesliga2",
        "it-serie-a": "seriea",
        "it-serie-b": "serieb",
        "fr-ligue-1": "ligue1",
        "fr-ligue-2": "ligue2",
        "uefa-champions-league": "ucl",
        "uefa-europa-league": "uel",
        "uefa-conference-league": "uecl",
        "nl-eredivisie": "eredivisie",
        "pt-primeira-liga": "primeiraliga",
        "sco-premiership": "scottishpremiership",
        "tr-super-lig": "superlig",
        "saudi-pro-league": "saudiproleague",
        "fifa-world-cup": "worldcup",
        "afcon": "afcon",
    }
    PROJECT_TARGET_COMPETITIONS = tuple(PROJECT_COMPETITION_CODES.values())

    def __init__(self, *, api_key: str | None = None, budget: RequestBudget, **kwargs: Any):
        require_provider_operation(self.provider, "quarantine_collection")
        key = api_key or os.getenv("API_NINJAS_API_KEY")
        super().__init__(
            api_key=key or "",
            base_url=self.DEFAULT_BASE_URL,
            budget=budget,
            **kwargs,
        )

    def _headers(self) -> dict[str, str]:
        return {"X-Api-Key": self.api_key, "Accept": "application/json"}

    def _checked(self, endpoint: str, params: Mapping[str, Any]) -> Any:
        payload = self._request(endpoint, params)
        if isinstance(payload, dict) and payload.get("error"):
            raise ProviderAPIError(self.provider, str(payload["error"]))
        return payload

    def matches(self, **params: Any) -> Any:
        return self._checked("soccermatches", params)

    def standings(self, **params: Any) -> Any:
        return self._checked("soccerstandings", params)

    def clubs(self, **params: Any) -> Any:
        return self._checked("soccerclubs", params)

    def players(self, **params: Any) -> Any:
        return self._checked("soccerplayers", params)


class APIFootballClient(_JSONClient):
    """API-Football v3 client; account-season coverage is determined live."""

    provider = "api_football"
    DEFAULT_BASE_URL = "https://v3.football.api-sports.io"

    def __init__(self, *, api_key: str | None = None, budget: RequestBudget, **kwargs: Any):
        key = api_key or os.getenv("API_FOOTBALL_API_KEY") or os.getenv("APISPORTS_API_KEY")
        super().__init__(
            api_key=key or "",
            base_url=self.DEFAULT_BASE_URL,
            budget=budget,
            **kwargs,
        )

    def _headers(self) -> dict[str, str]:
        return {"x-apisports-key": self.api_key, "Accept": "application/json"}

    def get(self, endpoint: str, **params: Any) -> dict[str, Any]:
        payload = self._request(endpoint, params)
        if not isinstance(payload, dict):
            raise ProviderAPIError(self.provider, "expected a JSON object response")
        errors = payload.get("errors")
        if errors:
            is_rate_limited = isinstance(errors, dict) and bool(errors.get("rateLimit"))
            raise ProviderAPIError(
                self.provider,
                f"API returned errors: {errors}",
                status_code=429 if is_rate_limited else None,
            )
        return payload

    def status(self, **params: Any) -> dict[str, Any]:
        return self.get("status", **params)

    def countries(self, **params: Any) -> dict[str, Any]:
        return self.get("countries", **params)

    def leagues(self, **params: Any) -> dict[str, Any]:
        return self.get("leagues", **params)

    def fixtures(self, **params: Any) -> dict[str, Any]:
        return self.get("fixtures", **params)

    def standings(self, **params: Any) -> dict[str, Any]:
        return self.get("standings", **params)

    def fixture_statistics(self, **params: Any) -> dict[str, Any]:
        return self.get("fixtures/statistics", **params)

    def fixture_lineups(self, **params: Any) -> dict[str, Any]:
        return self.get("fixtures/lineups", **params)

    def injuries(self, **params: Any) -> dict[str, Any]:
        return self.get("injuries", **params)

    def squads(self, **params: Any) -> dict[str, Any]:
        return self.get("players/squads", **params)

    def players(self, **params: Any) -> dict[str, Any]:
        return self.get("players", **params)
