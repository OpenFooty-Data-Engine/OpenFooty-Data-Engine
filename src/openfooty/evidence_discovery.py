"""Evidence-first source discovery for the completion queue.

Models never supply URLs. This module finds pages from a registered source
registry, fetches them under the existing robots-aware public extractor, keeps
the raw response, and emits quotable passages. A model may only select one of
those evidence IDs.

Queue discovery builds a shared source index once per run, then matches every
queue item locally against the indexed records. Source request budgets therefore
bound source retrieval, not the number of queue items that can be examined.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date as date_type, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import urlparse
from urllib.request import urlopen

from .completion_queue import canonical_sha256, investigation_priority
from .evidence_retrieval import _visible_text
from .evidence_sources import EvidenceSource, load_evidence_sources, sources_for_field
from .sitemap_discovery import (
    DEFAULT_MAX_BYTES as SITEMAP_MAX_BYTES,
    discover_sitemap_urls,
    read_robots_sitemaps,
)
from .website_extraction import (
    USER_AGENT,
    ExtractionError,
    PublicWebsiteExtractor,
    _read_robots,
)

DISCOVERY_VERSION = "evidence-discovery-v2"


def _discovered_order(item: Mapping[str, Any], today: str) -> tuple[Any, ...]:
    kickoff_date = _entity_value(item, "kickoff_date") or "9999-12-31"
    return (
        investigation_priority(item, today),
        0 if item.get("evidence") else 1,
        str(item.get("dataset") or ""),
        kickoff_date,
        str(item.get("entity_key") or ""),
        str(item.get("field_name") or ""),
        str(item.get("state") or ""),
    )


_LOC = re.compile(r"<loc>\s*(.*?)\s*</loc>", re.IGNORECASE | re.DOTALL)
_RSS_LINK = re.compile(r"<link>\s*(https://[^<\s]+)\s*</link>", re.IGNORECASE)
_RSS_HREF = re.compile(r"<link[^>]+href=[\"'](https://[^\"']+)[\"']", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
_SPACE = re.compile(r"\s+")
_DATE_TOKEN = re.compile(r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})\b")
_COMPACT_DATE_TOKEN = re.compile(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)")

_FIELD_KEYWORDS = {
    "kickoff_utc": ("kick-off", "kickoff", "kick off", "start", "starts", "utc", "gmt"),
    "kickoff_time_local": ("kick-off", "kickoff", "kick off", "start", "starts", "local"),
    "kickoff_timezone": ("timezone", "time zone", "utc", "gmt", "cet", "bst", "local time"),
    "venue": ("venue", "stadium", "ground", "at the", "played at"),
    "round": ("round", "matchday", "gameweek", "md"),
    "status": ("full-time", "full time", "postponed", "cancelled", "abandoned", "scheduled", "live", "ft"),
    "result_status": ("full-time", "full time", "postponed", "cancelled", "abandoned", "scheduled", "live", "ft"),
    "home_score": ("full-time", "full time", "ft", "score", "result", "beat", "drew"),
    "away_score": ("full-time", "full time", "ft", "score", "result", "beat", "drew"),
    "half_time_home_score": ("half-time", "half time", "ht", "score"),
    "half_time_away_score": ("half-time", "half time", "ht", "score"),
}


class EvidenceDiscoveryError(ValueError):
    """The discovery input or registry is invalid."""


@dataclass
class _IndexedPage:
    source: EvidenceSource
    url: str
    result: Any
    text: str
    events: list[dict[str, Any]]


def _clean(value: object) -> str:
    return _SPACE.sub(" ", str(value or "")).strip()


def _slug(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _clean(value).casefold()).strip("-")


def _url_dates(url: str) -> set[str]:
    dates = {
        f"{year}-{int(month):02d}-{int(day):02d}"
        for year, month, day in _DATE_TOKEN.findall(url)
    }
    dates.update(
        f"{year}-{month}-{day}"
        for year, month, day in _COMPACT_DATE_TOKEN.findall(url)
    )
    return dates


def _utc_now(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise EvidenceDiscoveryError("discovery time must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _evidence_id(source_id: str, url: str, quote: str, content_sha256: str) -> str:
    body = "\x1f".join((source_id, url, quote, content_sha256)).encode("utf-8")
    return "ev_" + hashlib.sha256(body).hexdigest()[:24]


def _field_keywords(field_name: str) -> tuple[str, ...]:
    return _FIELD_KEYWORDS.get(field_name, ("fixture", "match", "team", "score"))


def _sentences(text: str) -> list[str]:
    cleaned = _SPACE.sub(" ", text)
    rows = []
    for sentence in _SENTENCE.split(cleaned):
        sentence = _clean(sentence)
        if 30 <= len(sentence) <= 700:
            rows.append(sentence)
    return rows


def _entity_value(item: Mapping[str, Any], key: str) -> str:
    entity = item.get("entity") if isinstance(item.get("entity"), Mapping) else {}
    return _clean(entity.get(key) or item.get(key))


def _render_template(template: str, item: Mapping[str, Any]) -> str:
    values = {
        "home_slug": _slug(_entity_value(item, "home_team")),
        "away_slug": _slug(_entity_value(item, "away_team")),
        "home": _slug(_entity_value(item, "home_team")),
        "away": _slug(_entity_value(item, "away_team")),
        "date": _entity_value(item, "kickoff_date"),
        "competition": _slug(_entity_value(item, "competition_id")),
        "season": _slug(_entity_value(item, "season_id")),
        "fixture_id": _slug(item.get("entity_key")),
    }
    try:
        return template.format(**values)
    except KeyError:
        return ""


def _team_key(value: object) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", _clean(value).casefold()).split())


def _same_team(left: object, right: object) -> bool:
    a, b = _team_key(left), _team_key(right)
    if not a or not b:
        return False
    return a == b or (min(len(a), len(b)) >= 6 and (a in b or b in a))


def _date_close(left: str, right: str) -> bool:
    try:
        a = date_type.fromisoformat(left[:10])
        b = date_type.fromisoformat(right[:10])
    except ValueError:
        return left[:10] == right[:10]
    return abs((a - b).days) <= 1


def _json_object_from_start(raw: str, start: int) -> str:
    if start < 0:
        return ""
    depth = 0
    in_string = False
    escaped = False
    for offset in range(start, len(raw)):
        char = raw[offset]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return raw[start:offset + 1]
    return ""


def _json_object_slice(raw: str, match_id: object) -> str:
    """Return the exact JSON object text for one feed match, preserving byte fidelity."""
    marker = re.search(rf'"matchID"\s*:\s*{re.escape(str(match_id))}\b', raw)
    if marker is None:
        return ""
    return _json_object_from_start(raw, raw.rfind("{", 0, marker.start()))


def _feed_team_name(value: object) -> str:
    if isinstance(value, Mapping):
        return _clean(value.get("teamName") or value.get("name"))
    return _clean(value)


def _feed_pair(match: Mapping[str, Any]) -> tuple[str, str]:
    teams = match.get("teams")
    if isinstance(teams, list) and len(teams) >= 2:
        first, second = teams[0], teams[1]
        return (
            _feed_team_name(first.get("team") if isinstance(first, Mapping) else first),
            _feed_team_name(second.get("team") if isinstance(second, Mapping) else second),
        )
    return _feed_team_name(match.get("team1")), _feed_team_name(match.get("team2"))


def _feed_kickoff(match: Mapping[str, Any]) -> str:
    kickoff = _clean(match.get("matchDateTimeUTC") or match.get("matchDateTime"))
    if kickoff:
        return kickoff
    kickoff = match.get("kickoff")
    if isinstance(kickoff, Mapping):
        millis = kickoff.get("millis")
        if isinstance(millis, (int, float)) and not isinstance(millis, bool):
            return datetime.fromtimestamp(millis / 1000, tz=timezone.utc).isoformat(
                timespec="seconds"
            ).replace("+00:00", "Z")
    match_date = _clean(match.get("date"))
    match_time = _clean(match.get("time"))
    if match_date and match_time:
        return f"{match_date}T{match_time}"
    return match_date


def _json_object_for_match(raw: str, match: Mapping[str, Any]) -> str:
    home = _feed_team_name(match.get("team1"))
    away = _feed_team_name(match.get("team2"))
    match_date = _clean(match.get("date"))
    marker = 0
    while True:
        index = raw.find('"team1"', marker)
        if index < 0:
            return ""
        start = raw.rfind("{", 0, index)
        candidate = _json_object_from_start(raw, start)
        if candidate:
            try:
                parsed = json.loads(candidate)
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if (
                isinstance(parsed, Mapping)
                and _feed_team_name(parsed.get("team1")) == home
                and _feed_team_name(parsed.get("team2")) == away
                and (not match_date or _clean(parsed.get("date")) == match_date)
            ):
                return candidate
        marker = index + 1


def _json_object_for_team_pair(raw: str, match: Mapping[str, Any]) -> str:
    home, away = _feed_pair(match)
    kickoff = _clean(_feed_kickoff(match))
    marker = 0
    while True:
        index = raw.find('"gameweek"', marker)
        if index < 0:
            return ""
        candidate = _json_object_from_start(raw, raw.rfind("{", 0, index))
        if candidate:
            try:
                parsed = json.loads(candidate)
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if (
                isinstance(parsed, Mapping)
                and _feed_pair(parsed) == (home, away)
                and (not kickoff or _feed_kickoff(parsed) == kickoff)
            ):
                return candidate
        marker = index + 1


def _feed_quote(raw: str, match: Mapping[str, Any]) -> str:
    # A synthetic summary would not appear verbatim in the archived feed, so
    # independent quote verification would fail. Quote the provider's exact object.
    match_id = match.get("matchID")
    if match_id not in (None, ""):
        return _json_object_slice(raw, match_id)
    if isinstance(match.get("teams"), list):
        return _json_object_for_team_pair(raw, match)
    return _json_object_for_match(raw, match)


class EvidenceDiscovery:
    """Find, fetch and quote evidence for completion queue items."""

    def __init__(
        self,
        sources: Iterable[EvidenceSource],
        output_dir: str | Path,
        *,
        opener: Callable = urlopen,
        robots_checker: Callable[[str, str], bool] | None = None,
        now: datetime | None = None,
        max_passages_per_page: int = 3,
    ) -> None:
        self.sources = tuple(sources)
        if not self.sources:
            raise EvidenceDiscoveryError("at least one evidence source is required")
        self.output_dir = Path(output_dir)
        self.opener = opener
        self.now = now
        self.max_passages_per_page = max_passages_per_page
        self._robots: dict[str, Any] = {}
        self._feed_cache: dict[str, tuple[Any, str, Any]] = {}
        self._robots_checker = robots_checker
        self._extractors = {
            source.source_id: PublicWebsiteExtractor(
                source.source_policy(),
                self.output_dir,
                opener=opener,
                robots_checker=self._robots_allowed,
                sleeper=lambda _seconds: None,
                clock=lambda: 0.0,
            )
            for source in self.sources
        }
        self._pages: dict[str, Any] = {}
        self._sitemap_cache: dict[str, dict[str, Any]] = {}
        self._sitemap_buckets: dict[str, dict[str, Any]] = {}
        self._failures: list[dict[str, str]] = []
        self._requests: Counter[str] = Counter()
        self._pages_fetched = 0
        self._pages_failed = 0
        self._index_pages: list[_IndexedPage] = []
        self._index_pages_without_events: list[_IndexedPage] = []
        self._index_events_by_date: dict[str, list[dict[str, Any]]] = {}
        self._index_undated_events: list[dict[str, Any]] = []
        self._index_all_events: list[dict[str, Any]] = []
        self._index_urls: set[str] = set()
        self._index_stats: dict[str, dict[str, Any]] = {}

    def _robots_allowed(self, url: str, user_agent: str) -> bool:
        if self._robots_checker is not None:
            return bool(self._robots_checker(url, user_agent))
        host = urlparse(url).hostname or ""
        source = next((row for row in self.sources if host in row.hosts), None)
        if source is None:
            return False
        if source.source_id not in self._robots:
            self._robots[source.source_id] = _read_robots(
                source.robots_url or source.base_url.rstrip("/") + "/robots.txt",
                USER_AGENT,
                self.opener,
            )
        return bool(self._robots[source.source_id].can_fetch(user_agent, url))

    def _extract(self, source: EvidenceSource, url: str):
        if url in self._pages:
            return self._pages[url]
        if self._requests[source.source_id] >= source.request_budget:
            self._failures.append({
                "source_id": source.source_id, "url": url,
                "reason": "SOURCE_REQUEST_BUDGET_EXHAUSTED",
            })
            return None
        self._requests[source.source_id] += 1
        try:
            result = self._extractors[source.source_id].extract(url)
        except (ExtractionError, OSError, ValueError) as exc:
            self._pages_failed += 1
            self._failures.append({
                "source_id": source.source_id, "url": url,
                "reason": f"{type(exc).__name__}: {exc}"[:300],
            })
            self._pages[url] = None
            return None
        self._pages_fetched += 1
        self._pages[url] = result
        return result

    def _raw_document(self, result: Any) -> str:
        try:
            return Path(result.raw_evidence_path).read_bytes().decode("utf-8", errors="replace")
        except OSError:
            return ""

    def _document_text(self, result: Any) -> str:
        try:
            raw = Path(result.raw_evidence_path).read_bytes()
        except OSError:
            return ""
        return _visible_text(raw, result.content_type or "")

    def _sitemap_url_buckets(self, source: EvidenceSource, cached: Mapping[str, Any]) -> dict[str, Any]:
        buckets = self._sitemap_buckets.get(source.source_id)
        if buckets is None:
            by_date: dict[str, list[str]] = {}
            undated: list[str] = []
            for url in cached["urls"]:
                dates = _url_dates(url.casefold())
                if dates:
                    for date in dates:
                        by_date.setdefault(date, []).append(url)
                else:
                    undated.append(url)
            buckets = {
                "by_date": {date: tuple(dict.fromkeys(urls)) for date, urls in by_date.items()},
                "undated": tuple(dict.fromkeys(undated)),
            }
            self._sitemap_buckets[source.source_id] = buckets
        return buckets


    def _sitemap_candidates(self, source: EvidenceSource, item: Mapping[str, Any]) -> list[str]:
        cached = self._sitemap_cache.get(source.source_id)
        if cached is None:
            entries = list(source.sitemap_urls)
            entries.extend(read_robots_sitemaps(
                source.robots_url,
                allowed_hosts=source.hosts,
                opener=self.opener,
            ))
            remaining = max(0, source.request_budget - self._requests[source.source_id])
            cached = discover_sitemap_urls(
                entries,
                source_id=source.source_id,
                allowed_hosts=source.hosts,
                output_dir=self.output_dir,
                opener=self.opener,
                robots_checker=lambda url: self._robots_allowed(url, USER_AGENT),
                max_bytes=SITEMAP_MAX_BYTES,
                max_sitemaps=remaining,
                fallback_paths=(
                    not source.sitemap_urls
                    and not source.feed_urls
                    and not source.feed_competition_urls
                ),
                now=self.now,
            )
            self._sitemap_cache[source.source_id] = cached
            self._requests[source.source_id] += int(cached["summary"]["sitemaps_fetched"])
            for failure in cached["failures"]:
                self._failures.append({
                    "source_id": failure["source_id"],
                    "url": failure["url"],
                    "reason": f"{failure['status']}: {failure['reason']}",
                })
        home = _slug(_entity_value(item, "home_team"))
        away = _slug(_entity_value(item, "away_team"))
        date = _entity_value(item, "kickoff_date")
        date_compact = date.replace("-", "")
        buckets = self._sitemap_url_buckets(source, cached)
        pool = list(buckets["by_date"].get(date, ())) if date else []
        pool.extend(buckets["undated"][:50])
        candidates: list[str] = []
        for url in dict.fromkeys(pool):
            lowered = url.casefold()
            url_dates = _url_dates(lowered)
            if date and url_dates and date not in url_dates:
                continue
            has_home = bool(home) and home in lowered
            has_away = bool(away) and away in lowered
            has_date = bool(date) and (date in lowered or date_compact in lowered)
            if (has_home and has_away) or has_date:
                candidates.append(url)
        return candidates

    def _rss_candidates(self, source: EvidenceSource, item: Mapping[str, Any]) -> list[str]:
        home = _slug(_entity_value(item, "home_team"))
        away = _slug(_entity_value(item, "away_team"))
        candidates: list[str] = []
        for rss_url in source.rss_urls:
            result = self._extract(source, rss_url)
            if result is None:
                continue
            text = self._raw_document(result)
            links = _RSS_LINK.findall(text) + _RSS_HREF.findall(text)
            for url in links:
                lowered = url.casefold()
                if (home and home in lowered) or (away and away in lowered):
                    candidates.append(html.unescape(url))
        return candidates

    def _template_candidates(self, source: EvidenceSource, item: Mapping[str, Any]) -> list[str]:
        return [
            rendered for template in source.url_templates
            if (rendered := _render_template(template, item))
        ]

    def _existing_observation_urls(self, item: Mapping[str, Any]) -> list[tuple[EvidenceSource, str]]:
        found = []
        for observation in item.get("observations") or []:
            if not isinstance(observation, Mapping):
                continue
            url = _clean(observation.get("source_url"))
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.hostname:
                continue
            source = next((row for row in self.sources if parsed.hostname in row.hosts), None)
            if source is not None:
                found.append((source, url))
        return found

    def _passages(self, text: str, item: Mapping[str, Any]) -> list[str]:
        field_name = _clean(item.get("field_name"))
        keywords = _field_keywords(field_name)
        teams = {
            _entity_value(item, "home_team").casefold(),
            _entity_value(item, "away_team").casefold(),
        } - {""}
        date = _entity_value(item, "kickoff_date")
        scored: list[tuple[int, str]] = []
        for sentence in _sentences(text):
            lowered = sentence.casefold()
            score = sum(2 for keyword in keywords if keyword in lowered)
            score += sum(3 for team in teams if team in lowered)
            if date and date in sentence:
                score += 2
            if score:
                scored.append((score, sentence))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [sentence for _score, sentence in scored[: self.max_passages_per_page]]

    def _evidence_for_page(
        self,
        source: EvidenceSource,
        result: Any,
        item: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        text = self._document_text(result)
        rows = []
        for quote in self._passages(text, item):
            rows.append({
                "evidence_id": _evidence_id(
                    source.source_id, result.final_url, quote, result.payload_sha256
                ),
                "source_id": source.source_id,
                "source_name": source.name,
                "source_category": source.category,
                "authority": source.authority,
                "independence_group": source.independence_group,
                "historical": source.historical_only,
                "url": result.final_url,
                "retrieved_at_utc": result.retrieved_at_utc,
                "content_sha256": result.payload_sha256,
                "quote": quote,
                "field_name": _clean(item.get("field_name")),
                "raw_evidence_path": result.raw_evidence_path,
                "metadata_path": result.metadata_path,
            })
        return rows

    def _feed_evidence(
        self,
        source: EvidenceSource,
        item: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        home = _entity_value(item, "home_team")
        away = _entity_value(item, "away_team")
        date = _entity_value(item, "kickoff_date")
        competition = _clean(item.get("competition_id"))
        feed_urls = source.feed_urls
        if source.feed_competition_urls:
            feed_urls = source.feed_competition_urls.get(competition, ())
        for feed_url in feed_urls:
            cached = self._feed_cache.get(feed_url)
            if cached is None:
                result = self._extract(source, feed_url)
                if result is None:
                    continue
                raw_text = self._raw_document(result)
                try:
                    payload = json.loads(raw_text)
                except (json.JSONDecodeError, TypeError):
                    self._failures.append({
                        "source_id": source.source_id, "url": feed_url,
                        "reason": "FEED_IS_NOT_JSON",
                    })
                    continue
                cached = (result, raw_text, payload)
                self._feed_cache[feed_url] = cached
            result, raw_text, payload = cached
            matches = (
                payload.get("matches") or payload.get("content")
                if isinstance(payload, Mapping) else payload
            )
            if not isinstance(matches, list):
                continue
            for match in matches:
                if not isinstance(match, Mapping):
                    continue
                feed_home, feed_away = _feed_pair(match)
                if not (_same_team(home, feed_home) and _same_team(away, feed_away)):
                    continue
                kickoff = _feed_kickoff(match)
                if date and not _date_close(kickoff, date):
                    continue
                quote = _feed_quote(raw_text, match)
                if not quote:
                    self._failures.append({
                        "source_id": source.source_id, "url": feed_url,
                        "reason": "FEED_MATCH_NOT_FOUND_IN_RAW_CONTENT",
                    })
                    continue
                rows.append({
                    "evidence_id": _evidence_id(
                        source.source_id, feed_url, quote, result.payload_sha256
                    ),
                    "source_id": source.source_id,
                    "source_name": source.name,
                    "source_category": source.category,
                    "authority": source.authority,
                    "independence_group": source.independence_group,
                    "historical": source.historical_only,
                    "url": feed_url,
                    "retrieved_at_utc": result.retrieved_at_utc,
                    "content_sha256": result.payload_sha256,
                    "quote": quote,
                    "field_name": _clean(item.get("field_name")),
                    "raw_evidence_path": result.raw_evidence_path,
                    "metadata_path": result.metadata_path,
                })
        return rows

    def _index_event(
        self,
        source: EvidenceSource,
        url: str,
        result: Any,
        *,
        home_team: str,
        away_team: str,
        kickoff: str = "",
        competition_id: str = "",
        native_id: str = "",
        quote: str = "",
    ) -> dict[str, Any] | None:
        if not home_team or not away_team:
            return None
        return {
            "source": source,
            "url": url,
            "result": result,
            "home_team": home_team,
            "away_team": away_team,
            "kickoff": kickoff,
            "kickoff_date": kickoff[:10] if kickoff else "",
            "competition_id": competition_id,
            "native_id": native_id,
            "quote": quote,
            "page": None,
        }

    def _index_payload_events(
        self,
        source: EvidenceSource,
        url: str,
        result: Any,
        payload: Any,
        raw_text: str,
        *,
        competition_id: str = "",
    ) -> list[dict[str, Any]]:
        matches = (
            payload.get("matches") or payload.get("content")
            if isinstance(payload, Mapping) else payload
        )
        if not isinstance(matches, list):
            return []
        rows: list[dict[str, Any]] = []
        for match in matches:
            if not isinstance(match, Mapping):
                continue
            home, away = _feed_pair(match)
            event = self._index_event(
                source,
                url,
                result,
                home_team=home,
                away_team=away,
                kickoff=_feed_kickoff(match),
                competition_id=(
                    _clean(match.get("competition_id") or match.get("competitionId"))
                    or competition_id
                ),
                native_id=_clean(
                    match.get("matchID")
                    or match.get("id")
                    or match.get("fixture_id")
                    or match.get("eventId")
                ),
                quote=_feed_quote(raw_text, match),
            )
            if event:
                rows.append(event)
        return rows

    def _index_json_ld_events(
        self, source: EvidenceSource, url: str, result: Any
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for block in result.json_ld or []:
            candidates = block if isinstance(block, list) else [block]
            for event in candidates:
                if not isinstance(event, Mapping):
                    continue
                home = _feed_team_name(event.get("homeTeam"))
                away = _feed_team_name(event.get("awayTeam"))
                if not home or not away:
                    continue
                row = self._index_event(
                    source,
                    url,
                    result,
                    home_team=home,
                    away_team=away,
                    kickoff=_clean(event.get("startDate") or event.get("doorTime")),
                    competition_id=(
                        _clean(event.get("superEvent"))
                        if isinstance(event.get("superEvent"), str) else ""
                    ),
                    native_id=_clean(event.get("@id") or event.get("url")),
                )
                if row:
                    rows.append(row)
        return rows

    def _index_table_events(
        self, source: EvidenceSource, url: str, result: Any
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for table in result.html_tables or []:
            if len(table) < 2:
                continue
            header = [str(cell).casefold() for cell in table[0]]
            for values in table[1:]:
                if len(values) < 2:
                    continue
                cells = dict(zip(header, values))
                home = next(
                    (
                        cells[key] for key in header
                        if any(hint in key for hint in ("home", "local", "team1"))
                    ),
                    "",
                )
                away = next(
                    (
                        cells[key] for key in header
                        if any(hint in key for hint in ("away", "visitor", "team2"))
                    ),
                    "",
                )
                date_value = next(
                    (
                        cells[key] for key in header
                        if any(hint in key for hint in ("date", "kickoff", "time"))
                    ),
                    "",
                )
                row = self._index_event(
                    source,
                    url,
                    result,
                    home_team=_clean(home),
                    away_team=_clean(away),
                    kickoff=_clean(date_value),
                    competition_id="",
                    native_id="",
                )
                if row:
                    rows.append(row)
        return rows

    def _add_index_page(
        self,
        source: EvidenceSource,
        url: str,
        result: Any,
        *,
        competition_id: str = "",
    ) -> None:
        if url in self._index_urls:
            return
        raw_text = self._raw_document(result)
        text = self._document_text(result)
        payload = result.json_data
        if payload is None and raw_text.lstrip().startswith(("{", "[")):
            try:
                payload = json.loads(raw_text)
            except (json.JSONDecodeError, TypeError):
                payload = None
        events: list[dict[str, Any]] = []
        if payload is not None:
            events.extend(
                self._index_payload_events(
                    source, url, result, payload, raw_text,
                    competition_id=competition_id,
                )
            )
        events.extend(self._index_json_ld_events(source, url, result))
        events.extend(self._index_table_events(source, url, result))
        page = _IndexedPage(
            source=source, url=url, result=result, text=text, events=events
        )
        self._index_pages.append(page)
        if events:
            for event in events:
                event["page"] = page
                self._index_all_events.append(event)
                kickoff_date = _clean(event.get("kickoff_date"))
                if kickoff_date:
                    self._index_events_by_date.setdefault(kickoff_date, []).append(event)
                else:
                    self._index_undated_events.append(event)
        else:
            self._index_pages_without_events.append(page)
        self._index_urls.add(url)

    def _index_source(self, source: EvidenceSource, items: Iterable[Mapping[str, Any]]) -> None:
        started = self._requests[source.source_id]
        feed_urls = list(dict.fromkeys([
            *source.feed_urls,
            *(url for urls in source.feed_competition_urls.values() for url in urls),
        ]))
        competition_for_feed = {
            url: competition
            for competition, urls in source.feed_competition_urls.items()
            for url in urls
        }
        for feed_url in feed_urls:
            result = self._extract(source, feed_url)
            if result is not None:
                self._add_index_page(
                    source, feed_url, result,
                    competition_id=competition_for_feed.get(feed_url, ""),
                )
        candidates: Counter[str] = Counter()
        for item in items:
            for observed_source, url in self._existing_observation_urls(item):
                if observed_source.source_id == source.source_id:
                    candidates[url] += 1
            for url in self._template_candidates(source, item):
                candidates[url] += 1
            if source.sitemap_urls or source.robots_url:
                for url in self._sitemap_candidates(source, item):
                    candidates[url] += 1
        remaining = max(0, source.request_budget - self._requests[source.source_id])
        cached_sitemap = self._sitemap_cache.get(source.source_id)
        if cached_sitemap:
            buckets = self._sitemap_url_buckets(source, cached_sitemap)
            for url in buckets["undated"][:remaining]:
                candidates.setdefault(url, 0)
        for url, _count in sorted(candidates.items(), key=lambda pair: (-pair[1], pair[0])):
            if remaining <= 0:
                break
            if url in self._index_urls:
                continue
            result = self._extract(source, url)
            remaining -= 1
            if result is not None:
                self._add_index_page(source, url, result)
        self._index_stats[source.source_id] = {
            "requests": self._requests[source.source_id] - started,
            "pages": sum(1 for page in self._index_pages if page.source.source_id == source.source_id),
            "events": sum(len(page.events) for page in self._index_pages if page.source.source_id == source.source_id),
        }

    def build_source_index(self, items: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        rows = [item for item in items if isinstance(item, Mapping)]
        self._index_pages = []
        self._index_pages_without_events = []
        self._index_events_by_date = {}
        self._index_undated_events = []
        self._index_all_events = []
        self._index_urls = set()
        self._index_stats = {}
        for source in sorted(self.sources, key=lambda row: (-row.authority, row.source_id)):
            if source.historical_only:
                continue
            self._index_source(source, rows)
        return {
            "sources_indexed": len(self._index_stats),
            "pages_indexed": len(self._index_pages),
            "events_indexed": sum(len(page.events) for page in self._index_pages),
            "source_requests_used": sum(self._requests.values()),
            "by_source": dict(sorted(self._index_stats.items())),
        }

    def _event_matches(self, event: Mapping[str, Any], item: Mapping[str, Any]) -> bool:
        if not (
            _same_team(_entity_value(item, "home_team"), event.get("home_team"))
            and _same_team(_entity_value(item, "away_team"), event.get("away_team"))
        ):
            return False
        item_date = _entity_value(item, "kickoff_date")
        event_date = _clean(event.get("kickoff_date"))
        if item_date and event_date and not _date_close(item_date, event_date):
            return False
        item_competition = _clean(item.get("competition_id"))
        event_competition = _clean(event.get("competition_id"))
        if item_competition and event_competition and item_competition != event_competition:
            return False
        return True

    def _page_text_matches(self, text: str, item: Mapping[str, Any]) -> bool:
        normalized = f" {_team_key(text)} "
        home = _team_key(_entity_value(item, "home_team"))
        away = _team_key(_entity_value(item, "away_team"))
        return bool(home and away and f" {home} " in normalized and f" {away} " in normalized)

    def _evidence_from_event(
        self,
        page: _IndexedPage,
        event: Mapping[str, Any],
        item: Mapping[str, Any],
    ) -> dict[str, Any] | None:
        quote = _clean(event.get("quote"))
        if not quote:
            passages = self._passages(page.text, item)
            quote = passages[0] if passages else ""
        if not quote:
            return None
        source = page.source
        result = page.result
        return {
            "evidence_id": _evidence_id(
                source.source_id, page.url, quote, result.payload_sha256
            ),
            "source_id": source.source_id,
            "source_name": source.name,
            "source_category": source.category,
            "authority": source.authority,
            "independence_group": source.independence_group,
            "historical": source.historical_only,
            "url": page.url,
            "retrieved_at_utc": result.retrieved_at_utc,
            "content_sha256": result.payload_sha256,
            "quote": quote,
            "field_name": _clean(item.get("field_name")),
            "raw_evidence_path": result.raw_evidence_path,
            "metadata_path": result.metadata_path,
        }

    def _candidate_events(self, item: Mapping[str, Any]) -> list[dict[str, Any]]:
        date = _entity_value(item, "kickoff_date")
        if not date:
            return self._index_all_events
        dates = {date[:10]}
        try:
            current = date_type.fromisoformat(date[:10])
            dates = {
                (current + timedelta(days=offset)).isoformat()
                for offset in (-1, 0, 1)
            }
        except ValueError:
            pass
        rows: list[dict[str, Any]] = []
        seen: set[int] = set()
        for value in sorted(dates):
            for event in self._index_events_by_date.get(value, ()):
                marker = id(event)
                if marker not in seen:
                    seen.add(marker)
                    rows.append(event)
        rows.extend(self._index_undated_events)
        return rows

    def _discover_item_from_index(self, item: Mapping[str, Any]) -> dict[str, Any]:
        enriched = dict(item)
        evidence: list[dict[str, Any]] = []
        identity_matched = False
        allowed = {
            source.source_id
            for source in sources_for_field(self.sources, _clean(item.get("field_name")))
            if not source.historical_only
        }
        seen: set[str] = set()
        for event in self._candidate_events(item):
            page = event.get("page")
            if page is None or page.source.source_id not in allowed:
                continue
            if not self._event_matches(event, item):
                continue
            identity_matched = True
            row = self._evidence_from_event(page, event, item)
            if row and row["evidence_id"] not in seen:
                seen.add(row["evidence_id"])
                evidence.append(row)
        for page in self._index_pages_without_events:
            if page.source.source_id not in allowed:
                continue
            if not self._page_text_matches(page.text, item):
                continue
            identity_matched = True
            for quote in self._passages(page.text, item):
                row = {
                    "evidence_id": _evidence_id(
                        page.source.source_id, page.url, quote, page.result.payload_sha256
                    ),
                    "source_id": page.source.source_id,
                    "source_name": page.source.name,
                    "source_category": page.source.category,
                    "authority": page.source.authority,
                    "independence_group": page.source.independence_group,
                    "historical": page.source.historical_only,
                    "url": page.url,
                    "retrieved_at_utc": page.result.retrieved_at_utc,
                    "content_sha256": page.result.payload_sha256,
                    "quote": quote,
                    "field_name": _clean(item.get("field_name")),
                    "raw_evidence_path": page.result.raw_evidence_path,
                    "metadata_path": page.result.metadata_path,
                }
                if row["evidence_id"] not in seen:
                    seen.add(row["evidence_id"])
                    evidence.append(row)
        evidence.sort(key=lambda row: (-float(row["authority"]), row["source_id"], row["url"], row["quote"]))
        enriched["evidence"] = evidence
        enriched["evidence_status"] = "FOUND" if evidence else "NONE"
        enriched["evidence_failures"] = []
        enriched["evidence_identity_matched"] = identity_matched
        return enriched



    def discover_item(self, item: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(item, Mapping):
            raise EvidenceDiscoveryError("queue item must be an object")
        enriched = dict(item)
        failure_start = len(self._failures)
        evidence: list[dict[str, Any]] = []
        seen: set[str] = set()
        sources = sources_for_field(self.sources, _clean(item.get("field_name")))
        candidates: list[tuple[EvidenceSource, str]] = self._existing_observation_urls(item)
        for source in sources:
            if source.historical_only:
                continue
            for row in self._feed_evidence(source, item):
                if row["evidence_id"] not in {existing["evidence_id"] for existing in evidence}:
                    evidence.append(row)
            for url in (
                *self._template_candidates(source, item),
                *self._sitemap_candidates(source, item),
                *self._rss_candidates(source, item),
            ):
                if urlparse(url).hostname in source.hosts:
                    candidates.append((source, url))
        for source, url in candidates:
            if url in seen:
                continue
            seen.add(url)
            result = self._extract(source, url)
            if result is None:
                continue
            for row in self._evidence_for_page(source, result, item):
                if row["evidence_id"] not in {existing["evidence_id"] for existing in evidence}:
                    evidence.append(row)
        evidence.sort(key=lambda row: (-float(row["authority"]), row["source_id"], row["url"], row["quote"]))
        enriched["evidence"] = evidence
        enriched["evidence_status"] = "FOUND" if evidence else "NONE"
        enriched["evidence_failures"] = self._failures[failure_start:]
        return enriched

    def discover_queue(
        self,
        queue: Mapping[str, Any],
        *,
        max_items: int | None = None,
    ) -> dict[str, Any]:
        if not isinstance(queue, Mapping) or not isinstance(queue.get("items"), list):
            raise EvidenceDiscoveryError("completion queue must contain an items list")
        if any(not isinstance(item, Mapping) for item in queue["items"]):
            raise EvidenceDiscoveryError("completion queue items must be objects")
        feed_competitions = {
            competition
            for source in self.sources
            for competition in source.feed_competitions
        }
        feed_fields = {
            "kickoff_utc", "kickoff_time_local", "home_score", "away_score",
            "half_time_home_score", "half_time_away_score", "round", "status",
            "result_status",
        }
        field_order = {
            "kickoff_time_local": 0, "kickoff_utc": 1, "venue": 2,
            "round": 3, "status": 4, "result_status": 5,
            "home_score": 6, "away_score": 7,
        }
        today = (self.now or datetime.now(timezone.utc)).date().isoformat()

        def _is_future(item: Mapping[str, Any]) -> bool:
            kickoff_date = _entity_value(item, "kickoff_date")
            return bool(kickoff_date) and kickoff_date >= today

        def _state_priority(item: Mapping[str, Any]) -> int:
            if str(item.get("state") or "") == "CONFLICTING":
                return 0
            if item.get("observations"):
                return 1
            if str(item.get("state") or "") == "UNVERIFIED":
                return 2
            return 3

        ordered = sorted(
            queue["items"],
            key=lambda item: (
                0 if (
                    isinstance(item, Mapping)
                    and str(item.get("competition_id") or "") in feed_competitions
                    and str(item.get("field_name") or "") in feed_fields
                ) else 1,
                0 if isinstance(item, Mapping) and _is_future(item) else 1,
                _state_priority(item) if isinstance(item, Mapping) else 3,
                _entity_value(item, "kickoff_date") or "9999-12-31"
                if isinstance(item, Mapping) else "9999-12-31",
                field_order.get(str(item.get("field_name") or ""), 9)
                if isinstance(item, Mapping) else 9,
                str(item.get("entity_key") or "") if isinstance(item, Mapping) else "",
            ),
        )
        index_summary = self.build_source_index(ordered)
        items = ordered[:max_items] if max_items is not None else ordered
        discovered = [self._discover_item_from_index(item) for item in items]
        discovered.sort(key=lambda item: _discovered_order(item, today))
        result = dict(queue)
        result["items"] = discovered
        per_source_failures = Counter(row["source_id"] for row in self._failures)
        items_with_evidence = sum(1 for item in discovered if item.get("evidence"))
        result["discovery"] = {
            "discovery_version": DISCOVERY_VERSION,
            "generated_at_utc": _utc_now(self.now),
            "summary": {
                "items": len(discovered),
                "queue_items_available": len(ordered),
                "items_examined": len(discovered),
                "items_with_evidence": items_with_evidence,
                "evidence": sum(len(item.get("evidence") or []) for item in discovered),
                "evidence_records": sum(len(item.get("evidence") or []) for item in discovered),
                "items_unmatched_by_identity": sum(
                    1 for item in discovered if not item.get("evidence_identity_matched")
                ),
                "items_with_no_published_evidence": len(discovered) - items_with_evidence,
                "items_eligible_for_gemini": items_with_evidence,
                "pages_fetched": self._pages_fetched,
                "pages_failed": self._pages_failed,
                "sources_attempted": len({row["source_id"] for row in self._failures}),
                "source_requests_used": sum(self._requests.values()),
                "failures": len(self._failures),
                "per_source_failures": dict(sorted(per_source_failures.items())),
            },
            "source_index": index_summary,
            "failures": self._failures[:500],
        }
        result["queue_sha256"] = canonical_sha256({
            "queue_version": result.get("queue_version"),
            "current_season": result.get("current_season"),
            "items": discovered,
        })
        return result


def write_discovered_queue(queue: Mapping[str, Any], output_dir: str | Path) -> Path:
    digest = str(queue.get("queue_sha256") or "")
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("Discovered queue is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_queue_evidence_{digest[:16]}.json"
    payload = json.dumps(queue, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise FileExistsError(f"Refusing to overwrite a different discovered queue: {path}")
    if not path.exists():
        path.write_text(payload, encoding="utf-8")
    return path


def discover_queue_paths(
    queue_path: str | Path,
    *,
    sources_path: str | Path | None = None,
    output_dir: str | Path,
    evidence_dir: str | Path | None = None,
    max_items: int | None = None,
    max_passages_per_page: int = 3,
    opener: Callable = urlopen,
    robots_checker: Callable[[str, str], bool] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    queue = json.loads(Path(queue_path).read_text(encoding="utf-8"))
    discovery = EvidenceDiscovery(
        load_evidence_sources(sources_path),
        evidence_dir or output_dir,
        opener=opener,
        robots_checker=robots_checker,
        now=now,
        max_passages_per_page=max_passages_per_page,
    )
    result = discovery.discover_queue(queue, max_items=max_items)
    path = write_discovered_queue(result, output_dir)
    result["discovery"]["queue_path"] = str(queue_path)
    result["discovery"]["output_path"] = str(path)
    return result
