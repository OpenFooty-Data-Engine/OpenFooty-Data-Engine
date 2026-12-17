"""Profile-driven federation schedule collector.

One adapter interprets a source profile instead of one Python module per
publisher. Profiles select a parser strategy and may pin field paths; the
parsers also support conservative auto-detection so a new public schedule page
can be qualified without writing source-specific scraping code.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .base import (
    USER_AGENT,
    OfficialFixture,
    OfficialScheduleAdapter,
    OfficialScheduleError,
    OfficialScheduleResult,
    RawPayload,
    classify_publication,
    utc_text,
)

PROFILE_SCHEMA_VERSION = "federation-source-profiles-v1"
QUALIFICATION_SCHEMA_VERSION = "federation-source-qualification-v1"
PROFILE_DEFINED = "PROFILE_DEFINED"
HTTP_REACHABLE = "HTTP_REACHABLE"
SCHEDULE_DATA_FOUND = "SCHEDULE_DATA_FOUND"
PARSER_VALIDATED = "PARSER_VALIDATED"
IDENTITY_QUALIFIED = "IDENTITY_QUALIFIED"
PARSER_OUTPUT_UNUSABLE = "PARSER_OUTPUT_UNUSABLE"
COLLECTION_ENABLED = "COLLECTION_ENABLED"

PARSER_STRATEGIES = {
    "json",
    "embedded_json",
    "json_ld",
    "html_table",
    "html_cards",
    "html_match_cards",
    "linked_pages",
    "xml",
    "ics",
}

STATUS_MAP = {
    "scheduled": "scheduled",
    "notstarted": "scheduled",
    "upcoming": "scheduled",
    "ns": "scheduled",
    "timed": "scheduled",
    "prematch": "scheduled",
    "live": "live",
    "inplay": "live",
    "finished": "completed",
    "completed": "completed",
    "fulltime": "completed",
    "ft": "completed",
    "postponed": "postponed",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "abandoned": "abandoned",
    "u": "scheduled",
    "l": "live",
    "c": "completed",
    "p": "postponed",
    "a": "abandoned",
}

_HOME_HINTS = ("home", "local", "hometeam")
_AWAY_HINTS = ("away", "visitor", "visitorteam", "awayteam")
_KICKOFF_HINTS = ("kickoff", "start", "date", "datetime", "utc", "timestamp", "time")
_STATUS_HINTS = ("status", "state", "period", "matchperiod")
_VENUE_HINTS = ("venue", "stadium", "ground", "location")
_ROUND_HINTS = ("round", "matchday", "gameweek", "week", "jornada")
_ID_HINTS = ("matchid", "fixtureid", "eventid", "gameid", "uid", "id")


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _name(value: object) -> str:
    if isinstance(value, Mapping):
        for key in ("name", "officialName", "displayName", "shortName", "boundname", "club"):
            nested = value.get(key)
            if isinstance(nested, Mapping):
                nested = _name(nested)
            if _text(nested):
                return _text(nested)
        return ""
    return _text(value)


def _status(value: object) -> tuple[str, str]:
    raw = _text(value)
    key = "".join(ch for ch in raw.casefold() if ch.isalnum())
    return STATUS_MAP.get(key, "unknown"), raw


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    if isinstance(value, Mapping):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            flat[path] = item
            flat.update(_flatten(item, path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            flat.update(_flatten(item, f"{prefix}[{index}]"))
    return flat


def _lookup(item: Mapping[str, Any], paths: Iterable[str]) -> Any:
    for path in paths:
        current: Any = item
        found = True
        for part in str(path).split("."):
            index = re.fullmatch(r"\[?(\d+)\]?", part)
            bracketed = re.fullmatch(r"([^\[\]]+)\[(\d+)\]", part)
            if bracketed and isinstance(current, Mapping) and bracketed.group(1) in current:
                current = current[bracketed.group(1)]
                position = int(bracketed.group(2))
                if isinstance(current, list) and position < len(current):
                    current = current[position]
                else:
                    found = False
                    break
            elif isinstance(current, Mapping) and part in current:
                current = current[part]
            elif isinstance(current, list) and index and int(index.group(1)) < len(current):
                current = current[int(index.group(1))]
            else:
                found = False
                break
        if found and current not in (None, ""):
            return current
    return None


def _first_semantic(
    item: Mapping[str, Any],
    hints: tuple[str, ...],
    *,
    exclude: tuple[str, ...] = (),
) -> Any:
    flat = _flatten(item)
    scored: list[tuple[int, str, Any]] = []
    for path, value in flat.items():
        if isinstance(value, (Mapping, list)) or value in (None, ""):
            continue
        normalized_path = re.sub(r"[^a-z0-9.]", "", path.casefold())
        leaf = normalized_path.rsplit(".", 1)[-1]
        if not any(hint in normalized_path for hint in hints):
            continue
        if any(term in normalized_path for term in exclude):
            continue
        score = 0
        for hint in hints:
            if leaf == hint:
                score += 5
            elif leaf.startswith(hint):
                score += 3
            elif hint in leaf:
                score += 2
            elif hint in normalized_path:
                score += 1
        scored.append((score, path, value))
    if not scored:
        return None
    scored.sort(key=lambda row: (-row[0], row[1]))
    return scored[0][2]


def _extract_team(item: Mapping[str, Any], hints: tuple[str, ...]) -> str:
    flat = _flatten(item)
    best: tuple[int, str] | None = None
    for path, value in flat.items():
        normalized_path = re.sub(r"[^a-z0-9.]", "", path.casefold())
        leaf = normalized_path.rsplit(".", 1)[-1]
        if not any(hint in normalized_path for hint in hints):
            continue
        candidate = _name(value)
        if not candidate:
            continue
        score = 10 if leaf in hints else 5 if any(leaf.startswith(h) for h in hints) else 3
        if best is None or score > best[0]:
            best = (score, candidate)
    return best[1] if best else ""


_OPAQUE_TEAM = re.compile(r"[A-Z]{2,}(?:-[A-Z0-9]+)+")


def _opaque_team(value: str) -> bool:
    return bool(_OPAQUE_TEAM.fullmatch(value.strip()))


def _score(value: object) -> str:
    if isinstance(value, Mapping):
        for key in ("score", "goals", "value"):
            if key in value:
                return _score(value[key])
        return ""
    text = _text(value)
    if re.fullmatch(r"\d+\.0+", text):
        return text.split(".", 1)[0]
    return text


def _kickoff_candidates(item: Mapping[str, Any]) -> list[Any]:
    flat = _flatten(item)
    values: list[tuple[int, str, Any]] = []
    for path, value in flat.items():
        if isinstance(value, (Mapping, list)) or value in (None, ""):
            continue
        leaf = re.sub(r"[^a-z0-9]", "", path.rsplit(".", 1)[-1].casefold())
        if not any(hint in leaf for hint in _KICKOFF_HINTS):
            continue
        score = 0
        if "utc" in leaf or "iso" in leaf or "timestamp" in leaf:
            score += 6
        if leaf in {"kickoff", "startdate", "datetime", "date"}:
            score += 5
        if "date" in leaf or "time" in leaf:
            score += 2
        values.append((score, path, value))
    values.sort(key=lambda row: (-row[0], row[1]))
    return [value for _, _, value in values]


def _localize(clock: datetime, zone_name: str) -> datetime:
    try:
        zone = ZoneInfo(zone_name)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise OfficialScheduleError(f"Unknown timezone {zone_name!r}") from error
    first = clock.replace(tzinfo=zone, fold=0)
    second = clock.replace(tzinfo=zone, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise OfficialScheduleError(
            f"Ambiguous local kickoff {clock.isoformat()} in {zone_name}; refusing to guess."
        )
    round_trip = first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
    if round_trip != clock:
        raise OfficialScheduleError(
            f"Nonexistent local kickoff {clock.isoformat()} in {zone_name}; refusing to guess."
        )
    return first.astimezone(timezone.utc)


def parse_kickoff(value: Any, timezone_name: str) -> tuple[str, str, bool]:
    """Return (utc, local clock, date_only) without inventing a missing clock."""
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 10_000_000_000:
            seconds /= 1000.0
        parsed = datetime.fromtimestamp(seconds, tz=timezone.utc)
        return utc_text(parsed), parsed.astimezone(ZoneInfo(timezone_name)).strftime("%H:%M"), False
    text = _text(value)
    if not text:
        raise OfficialScheduleError("Kickoff value is empty")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        day = date.fromisoformat(text)
        return f"{day.isoformat()}T00:00:00Z", "", True
    if re.fullmatch(r"\d{10,13}", text):
        return parse_kickoff(int(text), timezone_name)
    normalized = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as error:
        for pattern in ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M", "%d.%m.%Y %H:%M"):
            try:
                parsed = datetime.strptime(text, pattern)
                break
            except ValueError:
                continue
        else:
            raise OfficialScheduleError(f"Unrecognized kickoff {text!r}") from error
    if parsed.tzinfo is None:
        parsed = _localize(parsed, timezone_name)
    parsed = parsed.astimezone(timezone.utc)
    local = parsed.astimezone(ZoneInfo(timezone_name))
    date_only = parsed.hour == 0 and parsed.minute == 0 and parsed.second == 0 and (
        "T00:00" in text or text.endswith(" 00:00:00")
    )
    return utc_text(parsed), local.strftime("%H:%M"), date_only


def _json_score(value: Any) -> int:
    if not isinstance(value, list) or not value:
        return 0
    sample = [item for item in value[:8] if isinstance(item, Mapping)]
    if not sample:
        return 0
    score = 0
    for item in sample:
        flat = _flatten(item)
        keys = " ".join(flat).casefold()
        if any(hint in keys for hint in _HOME_HINTS):
            score += 2
        if any(hint in keys for hint in _AWAY_HINTS):
            score += 2
        if any(hint in keys for hint in _KICKOFF_HINTS):
            score += 2
        if any(hint in keys for hint in ("team", "club")):
            score += 1
    return score


def _candidate_lists(value: Any, prefix: str = "") -> list[tuple[int, str, list[Any]]]:
    found: list[tuple[int, str, list[Any]]] = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(item, list):
                score = _json_score(item)
                if score:
                    found.append((score, path, item))
            found.extend(_candidate_lists(item, path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_candidate_lists(item, f"{prefix}[{index}]"))
    return found


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            if any(self._row):
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None


def _card_date(value: str) -> str:
    text = _text(value)
    match = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    if match:
        day, month, year = match.groups()
        return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    cleaned = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", text, flags=re.I)
    for fmt in ("%A %d %B %Y", "%d %B %Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date().isoformat()
        except ValueError:
            continue
    match = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", text)
    return match.group(0) if match else ""


def _card_time(value: str) -> str:
    match = re.search(r"\b(\d{1,2}:\d{2})\b", _text(value))
    return match.group(1) if match else ""


def _card_status(value: str) -> str:
    key = re.sub(r"[^a-z]", "", _text(value).casefold())
    if "postpon" in key:
        return "postponed"
    if "cancel" in key:
        return "cancelled"
    if "abandon" in key:
        return "abandoned"
    if "live" in key or "inplay" in key:
        return "live"
    if "post" in key or "full" in key or "finished" in key or key == "ft":
        return "completed"
    return "scheduled"


class _FixtureCardParser(HTMLParser):
    """Extract fixture cards and match rows from federation fixture pages."""

    def __init__(self, round_name: str = "") -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict[str, Any]] = []
        self.round = round_name
        self._stack: list[str] = []
        self._card: dict[str, Any] | None = None
        self._card_level = 0
        self._capture: dict[str, Any] | None = None
        self._capture_level = 0
        self._capture_text: list[str] = []
        self._td_class = ""
        self._td_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.casefold()
        values = {key.casefold(): str(value or "") for key, value in attrs}
        classes = values.get("class", "").casefold()
        self._stack.append(tag)
        if self._card is None:
            if values.get("data-fixture"):
                self._start_card(values["data-fixture"], values.get("data-state", ""))
            elif tag == "tr" and "haftaninmaclaritr" in classes:
                self._start_card("", "")
            return
        if tag == "td":
            self._td_class = classes
            self._td_text = []
        elif tag == "a":
            href = values.get("href", "")
            match = re.search(r"macid=(\d+)", href, re.I)
            if match and not self._card.get("source_record_id"):
                self._card["source_record_id"] = match.group(1)
            if "haftaninmaclari" not in self._td_class:
                self._start_capture(tag, "team")
        elif tag == "p" and "group__day" in classes:
            self._start_capture(tag, "date")
        elif tag == "dt":
            self._start_capture(tag, "time")
        elif tag == "span":
            identifier = values.get("id", "").casefold()
            if "lbltarih" in identifier:
                self._start_capture(tag, "date")
            elif "lblsaat" in identifier:
                self._start_capture(tag, "time")

    def handle_data(self, data: str) -> None:
        if self._capture is not None:
            self._capture_text.append(data)
        if self._card is not None and self._td_class:
            self._td_text.append(data)
        if self._card is None and not self.round:
            match = re.search(r"(\d+)\.\s*Hafta", data, re.I)
            if match:
                self.round = match.group(1)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.casefold()
        if self._card is not None:
            if tag == "td" and self._td_class:
                text = _text(" ".join(self._td_text))
                if "haftaninmaclaritarih" in self._td_class:
                    self._card["_date_time"] = text
                elif "haftaninmaclariev" in self._td_class or "haftaninmaclarideplasman" in self._td_class:
                    self._card["teams"].append(text)
                self._td_class = ""
                self._td_text = []
            if self._capture is not None and tag == self._capture["tag"] and len(self._stack) == self._capture_level:
                self._apply_capture(_text(" ".join(self._capture_text)))
                self._capture = None
                self._capture_text = []
            if len(self._stack) == self._card_level:
                self._finish_card()
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
        else:
            for index in range(len(self._stack) - 1, -1, -1):
                if self._stack[index] == tag:
                    del self._stack[index:]
                    break

    def _start_card(self, source_record_id: str, state: str) -> None:
        self._card = {
            "source_record_id": source_record_id,
            "status": _card_status(state),
            "teams": [],
            "date": "",
            "time": "",
            "_date_time": "",
        }
        self._card_level = len(self._stack)

    def _start_capture(self, tag: str, kind: str) -> None:
        self._capture = {"tag": tag, "kind": kind}
        self._capture_level = len(self._stack)
        self._capture_text = []

    def _apply_capture(self, text: str) -> None:
        if self._card is None or not text:
            return
        kind = self._capture["kind"]
        if kind == "date":
            self._card["date"] = text
        elif kind == "time":
            self._card["time"] = text
        elif kind == "team":
            self._card["teams"].append(text)

    def _finish_card(self) -> None:
        card = self._card
        self._card = None
        if card is None:
            return
        teams = [team for team in (_text(value) for value in card["teams"]) if team]
        if len(teams) < 2:
            return
        date_value = _card_date(card.get("date", ""))
        time_value = _card_time(card.get("time", ""))
        if card.get("_date_time"):
            date_value = _card_date(card["_date_time"]) or date_value
            time_value = _card_time(card["_date_time"]) or time_value
        if not date_value:
            return
        kickoff = f"{date_value}T{time_value}" if time_value else date_value
        source_record_id = _text(card.get("source_record_id")) or hashlib.sha256(
            f"{teams[0]}|{teams[1]}|{kickoff}".encode("utf-8")
        ).hexdigest()
        self.items.append({
            "source_record_id": source_record_id,
            "home_team": teams[0],
            "away_team": teams[1],
            "kickoff": kickoff,
            "status": card.get("status") or "scheduled",
            "round": self.round,
        })



_MONTHS = {
    "it": {
        "gennaio": 1,
        "febbraio": 2,
        "marzo": 3,
        "aprile": 4,
        "maggio": 5,
        "giugno": 6,
        "luglio": 7,
        "agosto": 8,
        "settembre": 9,
        "ottobre": 10,
        "novembre": 11,
        "dicembre": 12,
    },
    "fr": {
        "janvier": 1,
        "février": 2,
        "fevrier": 2,
        "mars": 3,
        "avril": 4,
        "mai": 5,
        "juin": 6,
        "juillet": 7,
        "août": 8,
        "aout": 8,
        "septembre": 9,
        "octobre": 10,
        "novembre": 11,
        "décembre": 12,
        "decembre": 12,
    },
    "es": {
        "enero": 1,
        "febrero": 2,
        "marzo": 3,
        "abril": 4,
        "mayo": 5,
        "junio": 6,
        "julio": 7,
        "agosto": 8,
        "septiembre": 9,
        "octubre": 10,
        "noviembre": 11,
        "diciembre": 12,
    },
    "de": {
        "januar": 1,
        "februar": 2,
        "märz": 3,
        "maerz": 3,
        "april": 4,
        "mai": 5,
        "juni": 6,
        "juli": 7,
        "august": 8,
        "september": 9,
        "oktober": 10,
        "november": 11,
        "dezember": 12,
    },
    "en": {
        "january": 1,
        "february": 2,
        "march": 3,
        "april": 4,
        "may": 5,
        "june": 6,
        "july": 7,
        "august": 8,
        "september": 9,
        "october": 10,
        "november": 11,
        "december": 12,
    },
}


def _class_tokens(value: object) -> list[str]:
    return [token for token in _text(value).casefold().split() if token]


def _has_classes(classes: str, required: object) -> bool:
    wanted = _class_tokens(required)
    return bool(wanted) and all(token in _class_tokens(classes) for token in wanted)


def _parse_card_datetime(value: str, locale: str) -> tuple[str, str]:
    text = _text(value)
    months = _MONTHS.get(locale.casefold() or "en", _MONTHS["en"])
    date_value = ""
    match = re.search(r"(\d{1,2})\s+([^\W\d_]+)\s+(\d{4})", text, re.UNICODE)
    if match:
        month = months.get(match.group(2).casefold())
        if month:
            date_value = f"{int(match.group(3)):04d}-{month:02d}-{int(match.group(1)):02d}"
    if not date_value:
        date_value = _card_date(text)
    return date_value, _card_time(text)


class _MatchCardParser(HTMLParser):
    """Extract configurable match cards with stable IDs, sides and date text."""

    def __init__(self, config: Mapping[str, Any]) -> None:
        super().__init__(convert_charrefs=True)
        self.config = dict(config)
        self.items: list[dict[str, Any]] = []
        self.round = _text(config.get("round"))
        self.locale = _text(config.get("month_locale")) or "en"
        self._stack: list[str] = []
        self._card: dict[str, Any] | None = None
        self._card_depth = 0
        self._side = ""
        self._side_depth = 0
        self._capture: dict[str, Any] | None = None
        self._capture_level = 0
        self._capture_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.casefold()
        values = {key.casefold(): str(value or "") for key, value in attrs}
        classes = values.get("class", "")
        self._stack.append(tag)
        if self._card is None:
            if tag in {"div", "li", "article", "tr"} and _has_classes(
                classes, self.config.get("card_class")
            ):
                self._start_card()
            return
        record_attr = _text(self.config.get("record_id_attr")).casefold()
        if record_attr and values.get(record_attr) and not self._card["source_record_id"]:
            self._card["source_record_id"] = values[record_attr]
        if _has_classes(classes, self.config.get("home_class")):
            self._side = "home"
            self._side_depth = len(self._stack)
        elif _has_classes(classes, self.config.get("away_class")):
            self._side = "away"
            self._side_depth = len(self._stack)
        if self._side and tag in {"span", "div", "a", "strong", "b"} and _has_classes(
            classes, self.config.get("team_class")
        ):
            self._start_capture(tag, f"team_{self._side}")
        if _has_classes(classes, self.config.get("datetime_class")):
            self._start_capture(tag, "datetime")
        if _has_classes(classes, self.config.get("score_class")):
            self._start_capture(tag, "score")

    def handle_data(self, data: str) -> None:
        if self._capture is not None:
            self._capture_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.casefold()
        if (
            self._capture is not None
            and tag == self._capture["tag"]
            and len(self._stack) == self._capture_level
        ):
            self._apply_capture(_text(" ".join(self._capture_text)))
            self._capture = None
            self._capture_text = []
        if self._card is not None:
            if self._side and len(self._stack) == self._side_depth:
                self._side = ""
            if len(self._stack) == self._card_depth:
                self._finish_card()
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
        else:
            for index in range(len(self._stack) - 1, -1, -1):
                if self._stack[index] == tag:
                    del self._stack[index:]
                    break

    def _start_card(self) -> None:
        self._card = {
            "source_record_id": "",
            "home_team": "",
            "away_team": "",
            "datetime_text": "",
            "score_text": "",
        }
        self._card_depth = len(self._stack)

    def _start_capture(self, tag: str, kind: str) -> None:
        self._capture = {"tag": tag, "kind": kind}
        self._capture_level = len(self._stack)
        self._capture_text = []

    def _apply_capture(self, text: str) -> None:
        if self._card is None or not text:
            return
        kind = self._capture["kind"]
        if kind in {"team_home", "team_away"}:
            key = "home_team" if kind == "team_home" else "away_team"
            if not self._card[key]:
                self._card[key] = text
        elif kind == "datetime":
            self._card["datetime_text"] = text
        elif kind == "score":
            self._card["score_text"] = text

    def _finish_card(self) -> None:
        card = self._card
        self._card = None
        self._side = ""
        if card is None:
            return
        home = _text(card["home_team"])
        away = _text(card["away_team"])
        if not home or not away:
            return
        date_value, time_value = _parse_card_datetime(card["datetime_text"], self.locale)
        if not date_value:
            return
        kickoff = f"{date_value}T{time_value}" if time_value else date_value
        score = re.search(r"(\d+)\s*[-–]\s*(\d+)", _text(card["score_text"]))
        source_record_id = _text(card["source_record_id"]) or hashlib.sha256(
            f"{home}|{away}|{kickoff}".encode("utf-8")
        ).hexdigest()
        self.items.append({
            "source_record_id": source_record_id,
            "home_team": home,
            "away_team": away,
            "kickoff": kickoff,
            "status": "completed" if score else "scheduled",
            "home_score": score.group(1) if score else "",
            "away_score": score.group(2) if score else "",
            "round": self.round,
        })


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if href:
            self.links.append(str(href))


@dataclass
class FederationProfile:
    source_id: str
    publisher: str
    competition_id: str
    season_id: str
    timezone: str
    pages: list[dict[str, Any]] = field(default_factory=list)
    field_map: dict[str, Any] = field(default_factory=dict)
    request_budget: dict[str, Any] = field(default_factory=dict)
    qualification_status: str = PROFILE_DEFINED
    collection_enabled: bool = False
    bootstrap_enabled: bool = False
    supported_fields: list[str] = field(default_factory=list)
    parser_version: str = "federation-parser-v1"
    notes: list[str] = field(default_factory=list)

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any]) -> "FederationProfile":
        return cls(
            source_id=_text(payload.get("source_id")),
            publisher=_text(payload.get("publisher")),
            competition_id=_text(payload.get("competition_id")),
            season_id=_text(payload.get("season_id")),
            timezone=_text(payload.get("timezone")) or "UTC",
            pages=[dict(page) for page in payload.get("pages", []) if isinstance(page, Mapping)],
            field_map=dict(payload.get("field_map") or {}),
            request_budget=dict(payload.get("request_budget") or {}),
            qualification_status=_text(payload.get("qualification_status")) or PROFILE_DEFINED,
            collection_enabled=payload.get("collection_enabled") is True,
            bootstrap_enabled=payload.get("bootstrap_enabled") is True,
            supported_fields=[_text(item) for item in payload.get("supported_fields", [])],
            parser_version=_text(payload.get("parser_version")) or "federation-parser-v1",
            notes=[_text(item) for item in payload.get("notes", [])],
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "publisher": self.publisher,
            "competition_id": self.competition_id,
            "season_id": self.season_id,
            "timezone": self.timezone,
            "pages": self.pages,
            "field_map": self.field_map,
            "request_budget": self.request_budget,
            "qualification_status": self.qualification_status,
            "collection_enabled": self.collection_enabled,
            "bootstrap_enabled": self.bootstrap_enabled,
            "supported_fields": self.supported_fields,
            "parser_version": self.parser_version,
            "notes": self.notes,
        }


def load_profiles(config_path: str | Path) -> list[FederationProfile]:
    payload = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != PROFILE_SCHEMA_VERSION:
        raise ValueError("Unsupported federation source profile registry")
    return [
        FederationProfile.from_mapping(item)
        for item in payload.get("profiles", [])
        if isinstance(item, Mapping) and _text(item.get("source_id"))
    ]


class ConditionalHttpClient:
    """Small conditional HTTP client with bounded retries and cached bodies."""

    def __init__(
        self,
        *,
        state_path: str | Path,
        cache_dir: str | Path,
        timeout: int = 30,
        max_bytes: int = 8_000_000,
        retries: int = 2,
    ) -> None:
        self.state_path = Path(state_path)
        self.cache_dir = Path(cache_dir)
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.retries = retries
        self.state = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {}
        try:
            payload = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return payload if isinstance(payload, dict) else {}

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            json.dumps(self.state, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    def fetch(self, url: str) -> RawPayload:
        cached = self.state.get(url) or {}
        headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
        if cached.get("etag"):
            headers["If-None-Match"] = str(cached["etag"])
        if cached.get("last_modified"):
            headers["If-Modified-Since"] = str(cached["last_modified"])
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            request = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body = response.read(self.max_bytes + 1)
                    if len(body) > self.max_bytes:
                        raise OfficialScheduleError(
                            f"GET {url} exceeded the {self.max_bytes}-byte response limit"
                        )
                    payload = RawPayload(
                        url=url,
                        body=body,
                        content_type=response.headers.get("content-type", ""),
                        status=getattr(response, "status", 200),
                        etag=response.headers.get("etag", ""),
                        last_modified=response.headers.get("last-modified", ""),
                    )
                    self._remember(payload)
                    return payload
            except urllib.error.HTTPError as error:
                if error.code == 304 and cached.get("body_sha256"):
                    body = self._cached_body(str(cached["body_sha256"]))
                    if body is not None:
                        return RawPayload(
                            url=url,
                            body=body,
                            content_type=str(cached.get("content_type") or ""),
                            status=304,
                            etag=str(cached.get("etag") or ""),
                            last_modified=str(cached.get("last_modified") or ""),
                            not_modified=True,
                        )
                last_error = error
                if error.code in {429, 503} and attempt < self.retries:
                    time.sleep(self._retry_after(error, attempt))
                    continue
                if 500 <= error.code < 600 and attempt < self.retries:
                    time.sleep(1 + attempt)
                    continue
                raise OfficialScheduleError(
                    f"GET {url} failed with HTTP {error.code}"
                ) from error
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                last_error = error
                if attempt < self.retries:
                    time.sleep(1 + attempt)
        raise OfficialScheduleError(f"GET {url} failed: {last_error}") from last_error

    def _remember(self, payload: RawPayload) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path = self.cache_dir / f"{payload.sha256}.body"
        if not path.exists():
            path.write_bytes(payload.body)
        self.state[payload.url] = {
            "etag": payload.etag,
            "last_modified": payload.last_modified,
            "body_sha256": payload.sha256,
            "content_type": payload.content_type,
        }
        self._save_state()

    def _cached_body(self, digest: str) -> bytes | None:
        path = self.cache_dir / f"{digest}.body"
        try:
            return path.read_bytes()
        except OSError:
            return None

    @staticmethod
    def _retry_after(error: urllib.error.HTTPError, attempt: int) -> float:
        value = error.headers.get("retry-after", "") if error.headers else ""
        try:
            return max(0.0, float(value))
        except (TypeError, ValueError):
            try:
                when = parsedate_to_datetime(value)
                return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError):
                return 1.0 + attempt


class FederationScheduleAdapter(OfficialScheduleAdapter):
    """Interpret one federation source profile through a shared parser registry."""

    def __init__(
        self,
        config: Mapping[str, Any],
        *,
        now_utc: datetime | None = None,
        client: ConditionalHttpClient | None = None,
        qualification_mode: bool = False,
    ) -> None:
        super().__init__(config, now_utc=now_utc)
        profile_payload = config.get("profile")
        if not isinstance(profile_payload, Mapping):
            profile_payload = {
                key: value
                for key, value in config.items()
                if key
                in {
                    "source_id", "publisher", "competition_id", "season_id", "timezone",
                    "pages", "field_map", "request_budget", "qualification_status",
                    "collection_enabled", "supported_fields", "parser_version", "notes",
                }
            }
        self.profile = FederationProfile.from_mapping(profile_payload)
        self.source_id = self.profile.source_id or self.source_id
        self.competition_id = self.profile.competition_id or self.competition_id
        self.season_id = self.profile.season_id or self.season_id
        self.timezone = self.profile.timezone or self.timezone
        self.qualification_mode = qualification_mode
        self.client = client or ConditionalHttpClient(
            state_path=config.get("http_state_path") or "data/cache/federation_http_state.json",
            cache_dir=config.get("http_cache_dir") or "data/cache/federation_http",
            max_bytes=int(self.profile.request_budget.get("max_bytes") or 8_000_000),
            retries=int(self.profile.request_budget.get("retries") or 2),
        )
        self.health: dict[str, Any] = {
            "source_id": self.source_id,
            "state": PROFILE_DEFINED,
            "http_reachable": False,
            "schedule_data_found": False,
            "parser_validated": False,
            "identity_qualified": False,
            "collection_enabled": self.profile.collection_enabled,
            "items_extracted": 0,
            "fixtures_normalized": 0,
            "failures": [],
            "urls": [],
            "parser_version": self.profile.parser_version,
        }

    def collect(self) -> OfficialScheduleResult:
        if not self.profile.pages:
            return self._failed(OfficialScheduleError("Federation profile has no pages"))
        if not self.profile.collection_enabled and not self.qualification_mode:
            result = self._failed(
                OfficialScheduleError(
                    f"Federation profile {self.source_id} is not qualified for collection"
                )
            )
            result.source_status = "PROFILE_NOT_QUALIFIED"
            result.notes.append("Set collection_enabled=true after qualification.")
            return result
        fixtures: list[OfficialFixture] = []
        payloads: list[RawPayload] = []
        budget = int(self.profile.request_budget.get("max_requests") or 20)
        for page in self.profile.pages:
            if len(payloads) >= budget:
                break
            try:
                fixtures.extend(self._collect_page(page, payloads, budget))
            except OfficialScheduleError as error:
                self.health["failures"].append({"url": _text(page.get("url")), "error": str(error)})
        self._finalize_health(len(fixtures))
        if not fixtures and self.health["failures"]:
            result = self._failed(OfficialScheduleError("; ".join(
                f"{item['url']}: {item['error']}" for item in self.health["failures"][:5]
            )))
            if self.health["items_extracted"]:
                result.source_status = PARSER_OUTPUT_UNUSABLE
            result.payloads = payloads
            result.notes.extend(self.profile.notes)
            return result
        return self._result(fixtures, payloads, notes=self.profile.notes)

    def _collect_page(
        self, page: Mapping[str, Any], payloads: list[RawPayload], budget: int
    ) -> list[OfficialFixture]:
        url = _text(page.get("url"))
        if not url:
            raise OfficialScheduleError("Federation page has no URL")
        parser_name = _text(page.get("parser")) or "json"
        if parser_name not in PARSER_STRATEGIES:
            raise OfficialScheduleError(f"Unsupported federation parser {parser_name!r}")
        payload = self.client.fetch(url)
        payloads.append(payload)
        self.health["urls"].append({"url": url, "status": payload.status, "bytes": len(payload.body)})
        if payload.status in {200, 304}:
            self.health["http_reachable"] = True
        parser_config = dict(page.get("parser_config") or {})
        normalize_parser = parser_name
        if parser_name == "linked_pages":
            items = self._parse_linked_pages(payload, parser_config, payloads, budget)
            normalize_parser = _text(parser_config.get("page_parser")) or "html_table"
        else:
            items = self._parse_items(parser_name, payload, parser_config)
        self.health["items_extracted"] += len(items)
        if items:
            self.health["schedule_data_found"] = True
        fixtures = []
        for item in items:
            try:
                item_url = _text(item.get("_source_url")) if isinstance(item, Mapping) else ""
                item_hash = _text(item.get("_payload_sha256")) if isinstance(item, Mapping) else ""
                fixture = self._normalize(
                    item, item_url or url, item_hash or payload.sha256, normalize_parser
                )
            except OfficialScheduleError as error:
                self.health["failures"].append({
                    "url": url,
                    "source_record_id": _text((item or {}).get("id")) if isinstance(item, Mapping) else "",
                    "error": str(error),
                })
                continue
            if fixture is not None:
                fixtures.append(fixture)
        return fixtures

    def _parse_linked_pages(
        self,
        payload: RawPayload,
        config: Mapping[str, Any],
        payloads: list[RawPayload],
        budget: int,
    ) -> list[dict[str, Any]]:
        parser = _LinkParser()
        parser.feed(payload.text())
        pattern = re.compile(_text(config.get("link_pattern")) or r".")
        base = _text(config.get("base_url")) or payload.url
        links = []
        for href in parser.links:
            absolute = urllib.parse.urljoin(base, href)
            if pattern.search(absolute) and absolute not in links:
                links.append(absolute)
        limit = min(int(config.get("max_pages") or 50), max(0, budget - len(payloads)))
        items: list[dict[str, Any]] = []
        page_parser = _text(config.get("page_parser")) or "html_table"
        page_config = dict(config.get("page_parser_config") or {})
        for link in links[:limit]:
            child = self.client.fetch(link)
            payloads.append(child)
            for item in self._parse_items(page_parser, child, page_config):
                if isinstance(item, Mapping):
                    item = dict(item)
                    item["_source_url"] = link
                    item["_payload_sha256"] = child.sha256
                items.append(item)
        return items

    def _parse_items(
        self, parser_name: str, payload: RawPayload, config: Mapping[str, Any]
    ) -> list[Any]:
        if parser_name == "json":
            body = self._json(payload)
            return self._items_from_json(body, config)
        if parser_name == "embedded_json":
            bodies = self._embedded_json(payload.text(), config)
            items: list[Any] = []
            for body in bodies:
                items.extend(self._items_from_json(body, config))
            return items
        if parser_name == "json_ld":
            return self._json_ld(payload.text())
        if parser_name == "html_table":
            return self._html_table(payload.text(), config)
        if parser_name == "html_cards":
            return self._html_cards(payload.text(), config)
        if parser_name == "html_match_cards":
            return self._html_match_cards(payload.text(), config)
        if parser_name == "xml":
            return self._xml(payload.text(), config)
        if parser_name == "ics":
            return self._ics(payload.text())
        raise OfficialScheduleError(f"Unsupported federation parser {parser_name!r}")

    @staticmethod
    def _json(payload: RawPayload) -> Any:
        try:
            return json.loads(payload.text())
        except json.JSONDecodeError as error:
            raise OfficialScheduleError(f"{payload.url} did not return JSON") from error

    def _items_from_json(self, body: Any, config: Mapping[str, Any]) -> list[Any]:
        if isinstance(body, list) and _json_score(body):
            return body
        items_path = _text(config.get("items_path"))
        if items_path:
            current = body
            for part in items_path.split("."):
                if isinstance(current, Mapping) and part in current:
                    current = current[part]
                else:
                    current = None
                    break
            if isinstance(current, list):
                return current
        candidates = _candidate_lists(body)
        if not candidates:
            return []
        candidates.sort(key=lambda row: (-row[0], row[1]))
        return candidates[0][2]

    @staticmethod
    def _embedded_json(html: str, config: Mapping[str, Any]) -> list[Any]:
        script_id = _text(config.get("script_id"))
        pattern = (
            rf'<script[^>]*id=["\']{re.escape(script_id)}["\'][^>]*>(.*?)</script>'
            if script_id
            else r'<script[^>]*type=["\']application/json["\'][^>]*>(.*?)</script>'
        )
        bodies = []
        for match in re.finditer(pattern, html, re.S | re.I):
            try:
                bodies.append(json.loads(match.group(1)))
            except json.JSONDecodeError:
                continue
        if not bodies and script_id:
            pattern = rf'<script[^>]*id=["\']{re.escape(script_id)}["\'][^>]*>(.*?)</script>'
            for match in re.finditer(pattern, html, re.S | re.I):
                try:
                    bodies.append(json.loads(match.group(1)))
                except json.JSONDecodeError:
                    continue
        return bodies

    def _json_ld(self, html: str) -> list[dict[str, Any]]:
        events = []
        for match in re.finditer(
            r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            html,
            re.S | re.I,
        ):
            try:
                body = json.loads(match.group(1))
            except json.JSONDecodeError:
                continue
            stack = body if isinstance(body, list) else [body]
            while stack:
                item = stack.pop()
                if isinstance(item, list):
                    stack.extend(item)
                    continue
                if not isinstance(item, Mapping):
                    continue
                if "@graph" in item:
                    stack.extend(item["@graph"] if isinstance(item["@graph"], list) else [])
                if str(item.get("@type") or "").casefold() in {"sportsevent", "event"}:
                    events.append(dict(item))
                for value in item.values():
                    if isinstance(value, (Mapping, list)):
                        stack.append(value)
        return events

    def _html_table(self, html: str, config: Mapping[str, Any]) -> list[dict[str, Any]]:
        parser = _TableParser()
        parser.feed(html)
        if not parser.tables:
            return []
        table_index = int(config.get("table_index") or 0)
        table = parser.tables[min(table_index, len(parser.tables) - 1)]
        if not table:
            return []
        columns = config.get("columns") or {}
        if columns:
            rows = []
            for row in table:
                rows.append({name: row[int(index)] if int(index) < len(row) else "" for name, index in columns.items()})
            return rows
        header = [cell.casefold() for cell in table[0]]
        has_header = any(
            any(hint in cell for hint in ("home", "away", "date", "time", "fixture", "match"))
            for cell in header
        )
        body = table[1:] if has_header else table
        rows = []
        for row in body:
            if has_header:
                rows.append({header[index]: value for index, value in enumerate(row) if index < len(header)})
            else:
                rows.append({str(index): value for index, value in enumerate(row)})
        return rows

    def _html_cards(self, html: str, config: Mapping[str, Any]) -> list[dict[str, Any]]:
        parser = _FixtureCardParser(_text(config.get("round")))
        parser.feed(html)
        return parser.items

    @staticmethod
    def _html_match_cards(html: str, config: Mapping[str, Any]) -> list[dict[str, Any]]:
        parser = _MatchCardParser(config)
        parser.feed(html)
        return parser.items

    @staticmethod
    def _xml(text: str, config: Mapping[str, Any]) -> list[dict[str, Any]]:
        try:
            root = ET.fromstring(text)
        except ET.ParseError as error:
            raise OfficialScheduleError("Federation XML payload was not well formed") from error
        path = _text(config.get("items_path")) or ".//match"
        rows = []
        for element in root.findall(path):
            row: dict[str, Any] = {}
            for child in element.iter():
                tag = child.tag.rsplit("}", 1)[-1]
                if child.text and child.text.strip():
                    row[tag] = child.text.strip()
                for key, value in child.attrib.items():
                    row[f"{tag}_{key}"] = value
            rows.append(row)
        return rows

    @staticmethod
    def _ics(text: str) -> list[dict[str, Any]]:
        unfolded = re.sub(r"\r?\n[ \t]", "", text)
        events = []
        for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", unfolded, re.S):
            row: dict[str, Any] = {}
            for line in block.splitlines():
                if ":" not in line:
                    continue
                key, value = line.split(":", 1)
                name = key.split(";", 1)[0].upper()
                row[name] = value.strip()
                if "TZID=" in key:
                    row[f"{name}_TZID"] = key.split("TZID=", 1)[1].split(";", 1)[0]
            if row:
                events.append(row)
        return events

    def _normalize(
        self,
        item: Mapping[str, Any],
        page_url: str,
        payload_hash: str,
        parser_name: str,
    ) -> OfficialFixture | None:
        mapping = self.profile.field_map
        if parser_name == "ics":
            return self._normalize_ics(item, page_url, payload_hash)
        source_record_id = _text(
            _lookup(item, self._paths(mapping.get("source_record_id")))
            or _first_semantic(item, _ID_HINTS)
        )
        if not source_record_id:
            source_record_id = hashlib.sha256(
                json.dumps(item, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
        home = _text(
            _lookup(item, self._paths(mapping.get("home_team")))
            or _extract_team(item, _HOME_HINTS)
        )
        away = _text(
            _lookup(item, self._paths(mapping.get("away_team")))
            or _extract_team(item, _AWAY_HINTS)
        )
        home_team_id = _text(_lookup(item, self._paths(mapping.get("home_team_id"))))
        away_team_id = _text(_lookup(item, self._paths(mapping.get("away_team_id"))))
        if not (source_record_id and home and away):
            if len(self.health["failures"]) < 20:
                self.health["failures"].append({
                    "url": page_url,
                    "error": "Federation item has no home/away identity",
                    "item_keys": sorted(str(key) for key in item)[:12],
                })
            return None
        kickoff_value = _lookup(item, self._paths(mapping.get("kickoff")))
        if kickoff_value is None:
            for candidate in _kickoff_candidates(item):
                try:
                    parse_kickoff(candidate, self.timezone)
                except OfficialScheduleError:
                    continue
                kickoff_value = candidate
                break
        if kickoff_value is None:
            raise OfficialScheduleError("Federation item has no usable kickoff value")
        if isinstance(kickoff_value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", kickoff_value):
            clock_value = _first_semantic(item, ("time",), exclude=("date", "datetime"))
            if isinstance(clock_value, str) and re.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?", clock_value):
                kickoff_value = f"{kickoff_value}T{clock_value}"
        kickoff_utc, local_clock, date_only = parse_kickoff(kickoff_value, self.timezone)
        raw_status_value = _lookup(item, self._paths(mapping.get("status"))) or _first_semantic(
            item, _STATUS_HINTS
        )
        status, raw_status = _status(raw_status_value or "scheduled")
        venue = _text(
            _lookup(item, self._paths(mapping.get("venue")))
            or _first_semantic(item, _VENUE_HINTS, exclude=("type", "id", "url"))
        )
        round_name = _text(
            _lookup(item, self._paths(mapping.get("round")))
            or _first_semantic(item, _ROUND_HINTS)
        )
        fixture = self._fixture(
            source_record_id=source_record_id,
            home_team=home,
            away_team=away,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            kickoff_utc=kickoff_utc,
            kickoff_timezone=self.timezone,
            kickoff_time_local=local_clock,
            status=status,
            raw_status=raw_status,
            source_url=page_url,
            venue=venue,
            round=round_name,
            home_score=_score(_lookup(item, self._paths(mapping.get("home_score")))),
            away_score=_score(_lookup(item, self._paths(mapping.get("away_score")))),
            publication_state=classify_publication(
                kickoff_utc=kickoff_utc, date_only=date_only
            ),
            payload_sha256=payload_hash,
        )
        return self._validate_fixture(fixture, page_url)

    def _normalize_ics(
        self, item: Mapping[str, Any], page_url: str, payload_hash: str
    ) -> OfficialFixture | None:
        summary = _text(item.get("SUMMARY"))
        if " - " not in summary:
            return None
        home, away = [part.strip() for part in summary.split(" - ", 1)]
        dtstart = _text(item.get("DTSTART"))
        if not dtstart:
            return None
        timezone_name = _text(item.get("DTSTART_TZID")) or self.timezone
        if dtstart.endswith("Z"):
            kickoff_utc, local_clock, date_only = parse_kickoff(dtstart, timezone_name)
        else:
            local = datetime.strptime(dtstart, "%Y%m%dT%H%M%S")
            kickoff_utc, local_clock, date_only = parse_kickoff(
                local.isoformat(), timezone_name
            )
        status, raw_status = _status(item.get("STATUS") or "scheduled")
        if local_clock == "00:00":
            date_only = True
        fixture = self._fixture(
            source_record_id=_text(item.get("UID")) or hashlib.sha256(
                f"{page_url}|{summary}|{dtstart}".encode("utf-8")
            ).hexdigest(),
            home_team=home,
            away_team=away,
            kickoff_utc=kickoff_utc,
            kickoff_timezone=timezone_name,
            kickoff_time_local=local_clock,
            status=status,
            raw_status=raw_status,
            source_url=_text(item.get("URL")) or page_url,
            venue=_text(item.get("LOCATION")),
            round=re.search(r"(?:jornada|round|matchday)\s*(\d+)", _text(item.get("DESCRIPTION")), re.I).group(1)
            if re.search(r"(?:jornada|round|matchday)\s*(\d+)", _text(item.get("DESCRIPTION")), re.I)
            else "",
            publication_state=classify_publication(
                kickoff_utc=kickoff_utc, date_only=date_only
            ),
            payload_sha256=payload_hash,
        )
        return self._validate_fixture(fixture, page_url)

    def _validate_fixture(
        self, fixture: OfficialFixture, page_url: str
    ) -> OfficialFixture | None:
        try:
            kickoff = datetime.fromisoformat(fixture.kickoff_utc.replace("Z", "+00:00"))
        except ValueError:
            kickoff = None
        if kickoff is None or not (2000 <= kickoff.year <= self.now_utc.year + 2):
            self._record_failure(page_url, "Federation fixture has an implausible kickoff instant")
            return None
        if _opaque_team(fixture.home_team) or _opaque_team(fixture.away_team):
            self._record_failure(page_url, "Federation fixture exposes opaque team identifiers")
            return None
        return fixture

    def _record_failure(self, page_url: str, error: str) -> None:
        if len(self.health["failures"]) < 20:
            self.health["failures"].append({"url": page_url, "error": error})

    @staticmethod
    def _paths(value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        if isinstance(value, (list, tuple)):
            return [str(item) for item in value]
        return []

    def _finalize_health(self, normalized: int) -> None:
        self.health["fixtures_normalized"] = normalized
        self.health["parser_validated"] = normalized > 0
        self.health["identity_qualified"] = normalized > 0
        if self.profile.collection_enabled and self.health["identity_qualified"]:
            self.health["state"] = COLLECTION_ENABLED
        elif self.health["identity_qualified"]:
            self.health["state"] = IDENTITY_QUALIFIED
        elif self.health["parser_validated"]:
            self.health["state"] = PARSER_VALIDATED
        elif self.health["schedule_data_found"]:
            self.health["state"] = PARSER_OUTPUT_UNUSABLE
        elif self.health["http_reachable"]:
            self.health["state"] = HTTP_REACHABLE


def qualify_federation_profiles(
    profiles: Iterable[FederationProfile],
    *,
    raw_dir: str | Path,
    output_dir: str | Path | None = None,
    now_utc: datetime | None = None,
    profile_ids: Iterable[str] | None = None,
    client_factory: Any | None = None,
) -> dict[str, Any]:
    """Fetch and parse profiles without canonical writes."""
    now = now_utc or datetime.now(timezone.utc)
    selected = set(profile_ids or [])
    results = []
    for profile in profiles:
        if selected and profile.source_id not in selected:
            continue
        config = profile.as_dict()
        client = None
        if client_factory is not None:
            client = client_factory(profile)
        adapter = FederationScheduleAdapter(
            config, now_utc=now, client=client, qualification_mode=True
        )
        result = adapter.collect()
        written = []
        directory = Path(raw_dir) / profile.source_id
        directory.mkdir(parents=True, exist_ok=True)
        for payload in result.payloads:
            suffix = ".json" if "json" in payload.content_type else ".html"
            if "xml" in payload.content_type:
                suffix = ".xml"
            if payload.url.endswith(".ics") or "calendar" in payload.content_type:
                suffix = ".ics"
            path = directory / f"{payload.sha256}{suffix}"
            if not path.exists():
                path.write_bytes(payload.body)
            written.append({"url": payload.url, "sha256": payload.sha256, "path": str(path)})
        results.append({
            **adapter.health,
            "publisher": profile.publisher,
            "competition_id": profile.competition_id,
            "season_id": profile.season_id,
            "qualification_status": profile.qualification_status,
            "supported_fields": profile.supported_fields,
            "raw_payloads": written,
            "source_status": result.source_status,
            "sample_fixtures": [fixture.to_record() for fixture in result.fixtures[:5]],
            "errors": result.errors,
            "notes": result.notes,
        })
    counts = Counter(item["state"] for item in results)
    report = {
        "schema_version": QUALIFICATION_SCHEMA_VERSION,
        "generated_at_utc": now.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": {
            "profiles": len(results),
            **dict(sorted(counts.items())),
            "collection_enabled": sum(1 for item in results if item["collection_enabled"]),
            "canonical_writes": False,
        },
        "profiles": results,
    }
    if output_dir is not None:
        directory = Path(output_dir)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "federation_source_qualification.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (directory / "federation_source_qualification.md").write_text(
            render_qualification(report), encoding="utf-8"
        )
    return report


def render_qualification(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Federation source qualification",
        "",
        f"- Profiles: {summary['profiles']}",
        f"- Collection enabled: {summary['collection_enabled']}",
        f"- Canonical writes: {summary['canonical_writes']}",
        "",
        "| Source | State | Items | Fixtures | Failures | Collection |",
        "|---|---|---:|---:|---:|---|",
    ]
    for item in report["profiles"]:
        lines.append(
            f"| {item['source_id']} | {item['state']} | {item['items_extracted']} | "
            f"{item['fixtures_normalized']} | {len(item['failures'])} | "
            f"{item['collection_enabled']} |"
        )
    lines.extend(["", "HTTP reachability alone is not source qualification.", ""])
    return "\n".join(lines)
