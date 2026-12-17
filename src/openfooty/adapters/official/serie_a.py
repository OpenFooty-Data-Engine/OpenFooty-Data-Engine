"""Lega Serie A official match feed (Serie A Enilive)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from .base import (
    OfficialFixture,
    OfficialScheduleAdapter,
    OfficialScheduleError,
    classify_publication,
    http_get,
    json_payload,
    utc_text,
)

def _score(value):
    return "" if value is None else str(value)


STATUS_MAP = {
    "scheduled": "scheduled",
    "notstarted": "scheduled",
    "live": "live",
    "inprogress": "live",
    "halftime": "live",
    "finished": "completed",
    "fulltime": "completed",
    "postponed": "postponed",
    "cancelled": "cancelled",
    "abandoned": "abandoned",
    "suspended": "suspended",
    "delayed": "delayed",
}


class SerieAScheduleAdapter(OfficialScheduleAdapter):
    timezone = "Europe/Rome"

    def collect(self):
        retrieval = self.config.get("retrieval") or {}
        competition_url = str(retrieval.get("seasons_url") or "")
        matches_url = str(retrieval.get("matches_url") or "")
        season_name = str(retrieval.get("season_name") or "2026/2027")
        if not competition_url or not matches_url:
            return self._failed(OfficialScheduleError("Serie A retrieval URLs are not configured"))
        payloads = []
        try:
            seasons_payload = http_get(competition_url)
            payloads.append(seasons_payload)
            seasons = json_payload(seasons_payload).get("seasons", [])
            season = next(
                (item for item in seasons if item.get("seasonName") == season_name),
                None,
            )
            if season is None:
                raise OfficialScheduleError(f"Serie A season {season_name!r} was not published")
            url = matches_url.format(season_id=season["seasonId"])
            payload = http_get(url)
            payloads.append(payload)
            body = json_payload(payload)
        except OfficialScheduleError as error:
            return self._failed(error)
        fixtures = [
            fixture
            for match in body.get("matches", [])
            if (fixture := self._normalize(match, url, payload.sha256)) is not None
        ]
        return self._result(fixtures, payloads)

    def _normalize(
        self, match: Mapping[str, Any], url: str, payload_hash: str
    ) -> OfficialFixture | None:
        raw_kickoff = str(match.get("matchDateUtc") or "").strip()
        if not raw_kickoff:
            return None
        try:
            kickoff = datetime.fromisoformat(raw_kickoff.replace("Z", "+00:00"))
        except ValueError as error:
            raise OfficialScheduleError(f"Invalid Serie A kickoff {raw_kickoff!r}") from error
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo=timezone.utc)
        raw_status = str(match.get("status") or "SCHEDULED")
        home = match.get("home") or {}
        away = match.get("away") or {}
        unknown_time = bool(match.get("isUnknownKickOffTime"))
        return self._fixture(
            source_record_id=str(match.get("matchId") or ""),
            home_team=str(home.get("officialName") or home.get("shortName") or ""),
            away_team=str(away.get("officialName") or away.get("shortName") or ""),
            kickoff_utc=utc_text(kickoff),
            kickoff_timezone=self.timezone,
            status=STATUS_MAP.get(raw_status.casefold().replace(" ", ""), "unknown"),
            raw_status=raw_status,
            source_url=url,
            venue=str(match.get("stadiumName") or ""),
            round=str(match.get("roundName") or ""),
            home_score=_score(match.get("homeScorePush")),
            away_score=_score(match.get("awayScorePush")),
            publication_state=classify_publication(
                kickoff_utc=utc_text(kickoff), date_only=unknown_time
            ),
            payload_sha256=payload_hash,
        )
