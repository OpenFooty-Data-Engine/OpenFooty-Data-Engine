"""LALIGA official matchday publication (LaLiga EA Sports)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Mapping

from .base import (
    OfficialFixture,
    OfficialScheduleAdapter,
    OfficialScheduleError,
    classify_publication,
    http_get,
    utc_text,
)

STATUS_MAP = {
    "prematch": "scheduled",
    "live": "live",
    "finished": "completed",
    "postponed": "postponed",
    "cancelled": "cancelled",
}


class LaLigaScheduleAdapter(OfficialScheduleAdapter):
    timezone = "Europe/Madrid"

    def collect(self):
        retrieval = self.config.get("retrieval") or {}
        base_url = str(retrieval.get("url") or "")
        weeks = retrieval.get("weeks") or list(range(1, 39))
        if not base_url:
            return self._failed(OfficialScheduleError("LALIGA retrieval URL is not configured"))
        fixtures: list[OfficialFixture] = []
        payloads = []
        for week in weeks:
            url = f"{base_url}?week={int(week)}"
            try:
                payload = http_get(url)
                payloads.append(payload)
                body = self._next_data(payload.text())
                page = body.get("props", {}).get("pageProps", {})
                round_name = str((page.get("gameweek") or {}).get("name") or f"Matchday {week}")
                for match in page.get("matches", []):
                    fixture = self._normalize(match, url, payload.sha256, round_name)
                    if fixture is not None:
                        fixtures.append(fixture)
            except OfficialScheduleError as error:
                return self._failed(error)
        return self._result(fixtures, payloads)

    @staticmethod
    def _next_data(html: str) -> dict[str, Any]:
        match = re.search(
            r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
            html,
            re.S,
        )
        if not match:
            raise OfficialScheduleError("LALIGA page did not contain __NEXT_DATA__")
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError as error:
            raise OfficialScheduleError("LALIGA __NEXT_DATA__ was not valid JSON") from error

    def _normalize(
        self,
        match: Mapping[str, Any],
        page_url: str,
        payload_hash: str,
        round_name: str,
    ) -> OfficialFixture | None:
        raw_kickoff = str(match.get("date") or match.get("time") or "").strip()
        if not raw_kickoff:
            return None
        try:
            kickoff = datetime.fromisoformat(raw_kickoff.replace("Z", "+00:00"))
        except ValueError as error:
            raise OfficialScheduleError(f"Invalid LALIGA kickoff {raw_kickoff!r}") from error
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo=timezone.utc)
        raw_status = str(match.get("status") or "PreMatch")
        home = match.get("home_team") or {}
        away = match.get("away_team") or {}
        venue = match.get("venue") or {}
        return self._fixture(
            source_record_id=str(match.get("id") or ""),
            home_team=str(home.get("boundname") or home.get("nickname") or home.get("name") or ""),
            away_team=str(away.get("boundname") or away.get("nickname") or away.get("name") or ""),
            kickoff_utc=utc_text(kickoff),
            kickoff_timezone=self.timezone,
            status=STATUS_MAP.get(raw_status.casefold(), "unknown"),
            raw_status=raw_status,
            source_url=page_url,
            venue=str(venue.get("name") or ""),
            round=round_name,
            publication_state=classify_publication(
                kickoff_utc=utc_text(kickoff),
                date_only=(kickoff.hour == 0 and kickoff.minute == 0),
            ),
            payload_sha256=payload_hash,
        )
