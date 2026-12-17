"""Ligue de Football Professionnel official match feed (Ligue 1)."""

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

STATUS_MAP = {
    "prematch": "scheduled",
    "live": "live",
    "finished": "completed",
    "postponed": "postponed",
    "cancelled": "cancelled",
}


class Ligue1ScheduleAdapter(OfficialScheduleAdapter):
    timezone = "Europe/Paris"

    def collect(self):
        retrieval = self.config.get("retrieval") or {}
        base_url = str(retrieval.get("url") or "")
        weeks = retrieval.get("weeks") or list(range(1, 35))
        if not base_url:
            return self._failed(OfficialScheduleError("Ligue 1 retrieval URL is not configured"))
        fixtures: list[OfficialFixture] = []
        payloads = []
        for week in weeks:
            url = base_url.format(week=int(week))
            try:
                payload = http_get(url)
                payloads.append(payload)
                body = json_payload(payload)
                for match in body.get("matches", []):
                    fixture = self._normalize(match, url, payload.sha256)
                    if fixture is not None:
                        fixtures.append(fixture)
            except OfficialScheduleError as error:
                return self._failed(error)
        return self._result(fixtures, payloads)

    def _normalize(
        self, match: Mapping[str, Any], url: str, payload_hash: str
    ) -> OfficialFixture | None:
        raw_kickoff = str(match.get("date") or "").strip()
        if not raw_kickoff:
            return None
        try:
            kickoff = datetime.fromisoformat(raw_kickoff.replace("Z", "+00:00"))
        except ValueError as error:
            raise OfficialScheduleError(f"Invalid Ligue 1 kickoff {raw_kickoff!r}") from error
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo=timezone.utc)
        raw_status = str(match.get("period") or "preMatch")
        home = (match.get("home") or {}).get("clubIdentity") or {}
        away = (match.get("away") or {}).get("clubIdentity") or {}
        return self._fixture(
            source_record_id=str(match.get("matchId") or ""),
            home_team=str(home.get("displayName") or home.get("name") or ""),
            away_team=str(away.get("displayName") or away.get("name") or ""),
            kickoff_utc=utc_text(kickoff),
            kickoff_timezone=self.timezone,
            status=STATUS_MAP.get(raw_status.casefold(), "unknown"),
            raw_status=raw_status,
            source_url=url,
            round=str(match.get("gameWeekNumber") or ""),
            publication_state=classify_publication(
                kickoff_utc=utc_text(kickoff),
                date_only=(kickoff.hour == 0 and kickoff.minute == 0),
            ),
            payload_sha256=payload_hash,
        )
