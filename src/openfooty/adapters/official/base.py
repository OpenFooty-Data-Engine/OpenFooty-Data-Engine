"""Shared contract for official competition schedule publications."""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from ...observation_contract import normalize_observation

OFFICIAL_SOURCE_AVAILABLE = "OFFICIAL_SOURCE_AVAILABLE"
OFFICIAL_SOURCE_UNAVAILABLE = "OFFICIAL_SOURCE_UNAVAILABLE"
OFFICIAL_KICKOFF_PUBLISHED = "OFFICIAL_KICKOFF_PUBLISHED"
OFFICIAL_DATE_ONLY = "OFFICIAL_DATE_ONLY"
NOT_YET_EXPECTED_TO_BE_PUBLISHED = "NOT_YET_EXPECTED_TO_BE_PUBLISHED"

USER_AGENT = "OpenFooty-Data-Engine/1.0 (+https://github.com/OpenFooty-Data-Engine)"


class OfficialScheduleError(RuntimeError):
    """An official publication could not be retrieved or interpreted."""


@dataclass
class RawPayload:
    url: str
    body: bytes
    content_type: str = ""
    status: int = 200
    etag: str = ""
    last_modified: str = ""
    not_modified: bool = False

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.body).hexdigest()

    def text(self) -> str:
        charset = ""
        match = re.search(r"charset=[\"']?([\w.-]+)", self.content_type or "", re.I)
        if match:
            charset = match.group(1)
        if not charset:
            head = self.body[:4096].decode("ascii", "ignore")
            match = re.search(r"<meta[^>]+charset=[\"']?([\w.-]+)", head, re.I)
            if match:
                charset = match.group(1)
        if charset:
            try:
                return self.body.decode(charset)
            except (LookupError, UnicodeDecodeError):
                pass
        return self.body.decode("utf-8", "replace")


@dataclass
class OfficialFixture:
    source_id: str
    competition_id: str
    season_id: str
    source_record_id: str
    home_team: str
    away_team: str
    kickoff_utc: str
    kickoff_timezone: str
    status: str
    raw_status: str
    source_url: str
    retrieved_at_utc: str
    kickoff_time_local: str = ""
    venue: str = ""
    round: str = ""
    home_score: str = ""
    away_score: str = ""
    publication_state: str = OFFICIAL_KICKOFF_PUBLISHED
    payload_sha256: str = ""
    home_team_id: str = ""
    away_team_id: str = ""

    def to_record(self) -> dict[str, Any]:
        record = {
            "source_id": self.source_id,
            "source_record_id": self.source_record_id,
            "competition_id": self.competition_id,
            "season_id": self.season_id,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "kickoff_utc": self.kickoff_utc,
            "kickoff_timezone": self.kickoff_timezone,
            "status": self.raw_status or self.status,
            "venue": self.venue,
            "round": self.round,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "source_url": self.source_url,
            "retrieved_at_utc": self.retrieved_at_utc,
            "raw_payload_sha256": self.payload_sha256,
        }
        if self.kickoff_time_local:
            record["kickoff_time_local"] = self.kickoff_time_local
        if self.home_team_id:
            record["home_team_id"] = self.home_team_id
        if self.away_team_id:
            record["away_team_id"] = self.away_team_id
        if self.publication_state == OFFICIAL_DATE_ONLY:
            record["kickoff_date"] = self.kickoff_utc[:10]
            record["kickoff_utc"] = ""
        return record

    def observation(self) -> dict[str, Any]:
        observation = normalize_observation(
            self.to_record(),
            source_hint=self.source_id,
            retrieved_at_utc=self.retrieved_at_utc,
            source_url=self.source_url,
        )
        observation["publication_state"] = self.publication_state
        observation["authority_class"] = "OFFICIAL"
        return observation


@dataclass
class OfficialScheduleResult:
    source_id: str
    source_status: str
    fixtures: list[OfficialFixture] = field(default_factory=list)
    payloads: list[RawPayload] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def http_get(url: str, *, timeout: int = 30, retries: int = 2) -> RawPayload:
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        request = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return RawPayload(
                    url=url,
                    body=response.read(),
                    content_type=response.headers.get("content-type", ""),
                )
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt < retries:
                time.sleep(1 + attempt)
    raise OfficialScheduleError(f"GET {url} failed: {last_error}") from last_error


def json_payload(payload: RawPayload) -> Any:
    try:
        return json.loads(payload.text())
    except json.JSONDecodeError as error:
        raise OfficialScheduleError(f"{payload.url} did not return JSON") from error


def utc_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def classify_publication(
    *,
    kickoff_utc: str,
    date_only: bool = False,
    now_utc: datetime | None = None,
    expected_publication_after_days: int | None = None,
) -> str:
    if kickoff_utc and not date_only:
        return OFFICIAL_KICKOFF_PUBLISHED
    if expected_publication_after_days is not None:
        now = now_utc or datetime.now(timezone.utc)
        try:
            kickoff = datetime.fromisoformat(kickoff_utc.replace("Z", "+00:00"))
        except ValueError:
            return NOT_YET_EXPECTED_TO_BE_PUBLISHED
        if (kickoff - now).days > expected_publication_after_days:
            return NOT_YET_EXPECTED_TO_BE_PUBLISHED
    return OFFICIAL_DATE_ONLY


class OfficialScheduleAdapter:
    """Common interface implemented by every competition authority adapter."""

    source_id = ""
    competition_id = ""
    season_id = ""
    timezone = "UTC"

    def __init__(self, config: Mapping[str, Any], *, now_utc: datetime | None = None):
        self.config = config
        self.now_utc = now_utc or datetime.now(timezone.utc)
        self.source_id = str(config.get("source_id") or self.source_id)
        self.competition_id = str(config.get("competition_id") or self.competition_id)
        self.season_id = str(config.get("season_id") or self.season_id)
        self.timezone = str(config.get("timezone") or self.timezone)

    def collect(self) -> OfficialScheduleResult:
        raise NotImplementedError

    def _fixture(self, **values: Any) -> OfficialFixture:
        return OfficialFixture(
            source_id=self.source_id,
            competition_id=self.competition_id,
            season_id=self.season_id,
            retrieved_at_utc=utc_text(self.now_utc),
            **values,
        )

    def _failed(self, error: Exception) -> OfficialScheduleResult:
        return OfficialScheduleResult(
            source_id=self.source_id,
            source_status=OFFICIAL_SOURCE_UNAVAILABLE,
            errors=[str(error)],
        )

    def _result(
        self,
        fixtures: Iterable[OfficialFixture],
        payloads: Iterable[RawPayload],
        *,
        notes: Iterable[str] = (),
    ) -> OfficialScheduleResult:
        rows = list(fixtures)
        return OfficialScheduleResult(
            source_id=self.source_id,
            source_status=OFFICIAL_SOURCE_AVAILABLE,
            fixtures=rows,
            payloads=list(payloads),
            notes=list(notes),
        )
