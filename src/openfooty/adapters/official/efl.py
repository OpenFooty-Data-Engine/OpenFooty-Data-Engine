"""English Football League official match feed (Championship)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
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
    "prematch": "scheduled",
    "firsthalf": "live",
    "halftime": "live",
    "secondhalf": "live",
    "extratimefirsthalf": "live",
    "extratimesecondhalf": "live",
    "penalties": "live",
    "fulltime": "completed",
    "finished": "completed",
    "postponed": "postponed",
    "cancelled": "cancelled",
    "abandoned": "abandoned",
}


class EFLScheduleAdapter(OfficialScheduleAdapter):
    timezone = "Europe/London"

    def collect(self):
        retrieval = self.config.get("retrieval") or {}
        base_url = str(retrieval.get("url") or "")
        if not base_url:
            return self._failed(OfficialScheduleError("EFL retrieval URL is not configured"))
        start = self.now_utc.date() - timedelta(days=int(retrieval.get("days_back", 1)))
        end = self.now_utc.date() + timedelta(days=int(retrieval.get("days_ahead", 365)))
        url = (
            f"{base_url}?page.size={int(retrieval.get('page_size', 500))}"
            f"&seasonID={retrieval.get('season_param', '2026')}"
            f"&competitionID={retrieval.get('competition_param', '10')}"
            f"&from={start.isoformat()}&to={end.isoformat()}"
        )
        fixtures: list[OfficialFixture] = []
        payloads = []
        try:
            while url:
                payload = http_get(url)
                payloads.append(payload)
                body = json_payload(payload)
                for item in body.get("data", []):
                    fixture = self._normalize(item, payload.sha256)
                    if fixture is not None:
                        fixtures.append(fixture)
                url = str((body.get("links") or {}).get("next") or "")
        except OfficialScheduleError as error:
            return self._failed(error)
        return self._result(fixtures, payloads)

    def _normalize(self, item: Mapping[str, Any], payload_hash: str) -> OfficialFixture | None:
        attributes = item.get("attributes") or {}
        raw_kickoff = str(attributes.get("kickOffDateUTC") or "").strip()
        if not raw_kickoff:
            return None
        try:
            kickoff = datetime.strptime(raw_kickoff, "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError as error:
            raise OfficialScheduleError(f"Invalid EFL kickoff {raw_kickoff!r}") from error
        tbc = bool(attributes.get("TBC")) or (kickoff.hour == 0 and kickoff.minute == 0)
        raw_status = str(attributes.get("matchPeriod") or "PreMatch")
        home = attributes.get("homeTeam") or {}
        away = attributes.get("awayTeam") or {}
        return self._fixture(
            source_record_id=str(item.get("id") or ""),
            home_team=str(home.get("name") or ""),
            away_team=str(away.get("name") or ""),
            kickoff_utc=utc_text(kickoff),
            kickoff_timezone=self.timezone,
            status=STATUS_MAP.get(raw_status.casefold(), "unknown"),
            raw_status=raw_status,
            source_url=str((item.get("links") or {}).get("self") or ""),
            home_score=_score(home.get("score")),
            away_score=_score(away.get("score")),
            publication_state=classify_publication(
                kickoff_utc=utc_text(kickoff), date_only=tbc
            ),
            payload_sha256=payload_hash,
        )
