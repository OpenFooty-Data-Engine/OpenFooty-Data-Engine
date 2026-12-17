"""Liga Portugal official calendar publications (Primeira Liga)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Mapping

from .base import (
    OfficialFixture,
    OfficialScheduleAdapter,
    OfficialScheduleError,
    classify_publication,
    http_get,
    utc_text,
)


class LigaPortugalScheduleAdapter(OfficialScheduleAdapter):
    timezone = "Europe/Lisbon"

    def collect(self):
        retrieval = self.config.get("retrieval") or {}
        calendar_ids = retrieval.get("calendar_ids") or []
        name_filter = str(retrieval.get("calendar_name_contains") or "Liga Portugal Betclic")
        if not calendar_ids:
            return self._failed(
                OfficialScheduleError("Liga Portugal calendar IDs are not configured")
            )
        fixtures: list[OfficialFixture] = []
        payloads = []
        for calendar_id in calendar_ids:
            url = (
                "https://calendar.google.com/calendar/ical/"
                f"{calendar_id}/public/basic.ics"
            )
            try:
                payload = http_get(url)
                payloads.append(payload)
                text = payload.text()
                if name_filter not in text:
                    continue
                for event in _events(text):
                    fixture = self._normalize(event, url, payload.sha256)
                    if fixture is not None:
                        fixtures.append(fixture)
            except OfficialScheduleError as error:
                return self._failed(error)
        return self._result(fixtures, payloads)

    def _normalize(
        self, event: Mapping[str, str], url: str, payload_hash: str
    ) -> OfficialFixture | None:
        start = event.get("DTSTART", "")
        summary = event.get("SUMMARY", "")
        if not start or " - " not in summary:
            return None
        date_only = start.endswith("T000000Z")
        try:
            kickoff = datetime.strptime(start, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        except ValueError as error:
            raise OfficialScheduleError(f"Invalid Liga Portugal kickoff {start!r}") from error
        home, away = (part.strip() for part in summary.split(" - ", 1))
        description = event.get("DESCRIPTION", "")
        round_match = re.search(r"jornada\s+(\d+)", description, re.I)
        return self._fixture(
            source_record_id=event.get("UID", ""),
            home_team=home,
            away_team=away,
            kickoff_utc=utc_text(kickoff),
            kickoff_timezone=self.timezone,
            status="scheduled",
            raw_status=event.get("STATUS", "CONFIRMED"),
            source_url=event.get("URL", url),
            venue=event.get("LOCATION", ""),
            round=round_match.group(1) if round_match else "",
            publication_state=classify_publication(
                kickoff_utc=utc_text(kickoff), date_only=date_only
            ),
            payload_sha256=payload_hash,
        )


def _events(ics: str) -> list[dict[str, str]]:
    unfolded: list[str] = []
    for line in ics.replace("\r\n", "\n").split("\n"):
        if line.startswith((" ", "\t")) and unfolded:
            unfolded[-1] += line[1:]
        else:
            unfolded.append(line)
    events: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in unfolded:
        if line == "BEGIN:VEVENT":
            current = {}
        elif line == "END:VEVENT":
            if current is not None:
                events.append(current)
            current = None
        elif current is not None and ":" in line:
            key, value = line.split(":", 1)
            current[key.split(";", 1)[0]] = _unescape(value)
    return events


def _unescape(value: str) -> str:
    return (
        value.replace("\\n", "\n")
        .replace("\\,", ",")
        .replace("\\;", ";")
        .replace("\\\\", "\\")
        .strip()
    )
