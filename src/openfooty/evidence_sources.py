"""Registered public sources for evidence-first completion investigation.

The registry is deliberately separate from provider credentials and from model
routing. A source is only usable when its host, category, trusted fields and
request budget are recorded here. Discovery never asks a model for a URL.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping
from urllib.parse import urlparse

from .website_extraction import SourcePolicy

SCHEMA_VERSION = "evidence-sources-v1"
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "evidence_sources.json"

CATEGORIES = frozenset({
    "competition", "club", "federation", "match_centre", "historical",
    "public_dataset",
})
TRUSTED_FIELDS = frozenset({
    "fixtures", "results", "standings", "statistics", "players",
    "availability", "identity", "venue", "kickoff", "round", "status",
})
_SOURCE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,80}$")
_HOST = re.compile(r"^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")


class EvidenceSourceError(ValueError):
    """The source registry is malformed or unsafe."""


@dataclass(frozen=True)
class EvidenceSource:
    source_id: str
    name: str
    category: str
    hosts: tuple[str, ...]
    base_url: str
    trusted_fields: tuple[str, ...]
    authority: float
    independence_group: str
    sitemap_urls: tuple[str, ...] = ()
    rss_urls: tuple[str, ...] = ()
    feed_urls: tuple[str, ...] = ()
    feed_competitions: tuple[str, ...] = ()
    feed_competition_urls: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    url_templates: tuple[str, ...] = ()
    robots_url: str = ""
    historical_only: bool = False
    request_budget: int = 6
    min_interval_seconds: float = 2.0
    max_pages_per_item: int = 2

    def source_policy(self) -> SourcePolicy:
        return SourcePolicy(
            source_id=self.source_id,
            allowed_hosts=self.hosts,
            robots_url=self.robots_url or self.base_url.rstrip("/") + "/robots.txt",
            min_interval_seconds=self.min_interval_seconds,
            max_response_bytes=2_000_000,
            timeout_seconds=20,
            max_attempts=2,
            operation="discovery",
            output_subdir=self.source_id,
        )


def _https_url(value: object, field: str) -> str:
    text = str(value or "").strip()
    parsed = urlparse(text)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise EvidenceSourceError(f"{field} must be an absolute HTTPS URL")
    return text


def _string_tuple(value: object, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise EvidenceSourceError(f"{field} must be a list")
    return tuple(str(item).strip() for item in value if str(item).strip())


def _host_tuple(value: object) -> tuple[str, ...]:
    hosts = tuple(host.strip().lower() for host in _string_tuple(value, "hosts"))
    if not hosts:
        raise EvidenceSourceError("hosts is required")
    for host in hosts:
        if not _HOST.fullmatch(host) or "://" in host or "/" in host:
            raise EvidenceSourceError(f"invalid host: {host}")
    return hosts


def load_evidence_sources(path: str | Path | None = None) -> tuple[EvidenceSource, ...]:
    payload = json.loads(Path(path or DEFAULT_PATH).read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise EvidenceSourceError("unsupported evidence source schema")
    raw_sources = payload.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise EvidenceSourceError("sources must be a non-empty list")
    sources: list[EvidenceSource] = []
    seen: set[str] = set()
    for raw in raw_sources:
        if not isinstance(raw, dict):
            raise EvidenceSourceError("source entries must be objects")
        source_id = str(raw.get("source_id") or "").strip()
        if not _SOURCE_ID.fullmatch(source_id):
            raise EvidenceSourceError(f"invalid source_id: {source_id}")
        if source_id in seen:
            raise EvidenceSourceError(f"duplicate source_id: {source_id}")
        seen.add(source_id)
        category = str(raw.get("category") or "").strip()
        if category not in CATEGORIES:
            raise EvidenceSourceError(f"invalid category for {source_id}: {category}")
        trusted = _string_tuple(raw.get("trusted_fields"), "trusted_fields")
        if not trusted or any(field not in TRUSTED_FIELDS for field in trusted):
            raise EvidenceSourceError(f"invalid trusted_fields for {source_id}")
        authority = raw.get("authority")
        if isinstance(authority, bool) or not isinstance(authority, (int, float)) or not 0 <= authority <= 1:
            raise EvidenceSourceError(f"authority must be between 0 and 1 for {source_id}")
        hosts = _host_tuple(raw.get("hosts"))
        base_url = _https_url(raw.get("base_url"), "base_url")
        sitemaps = tuple(
            _https_url(url, "sitemap_urls")
            for url in _string_tuple(raw.get("sitemap_urls"), "sitemap_urls")
        )
        rss = tuple(
            _https_url(url, "rss_urls")
            for url in _string_tuple(raw.get("rss_urls"), "rss_urls")
        )
        templates = tuple(
            _https_url(url, "url_templates")
            for url in _string_tuple(raw.get("url_templates"), "url_templates")
        )
        feeds = tuple(
            _https_url(url, "feed_urls")
            for url in _string_tuple(raw.get("feed_urls"), "feed_urls")
        )
        raw_feed_map = raw.get("feed_competition_urls") or {}
        if not isinstance(raw_feed_map, dict):
            raise EvidenceSourceError(f"feed_competition_urls must be an object for {source_id}")
        feed_competition_urls: dict[str, tuple[str, ...]] = {}
        for competition, urls in raw_feed_map.items():
            competition = str(competition or "").strip()
            if not competition:
                raise EvidenceSourceError(f"feed_competition_urls has an empty competition for {source_id}")
            feed_competition_urls[competition] = tuple(
                _https_url(url, "feed_competition_urls")
                for url in _string_tuple(urls, "feed_competition_urls")
            )
        feed_competitions = _string_tuple(raw.get("feed_competitions"), "feed_competitions")
        if not feed_competitions and feed_competition_urls:
            feed_competitions = tuple(feed_competition_urls)
        robots_url = str(raw.get("robots_url") or "").strip()
        if robots_url:
            robots_url = _https_url(robots_url, "robots_url")
        mapped_feeds = tuple(url for urls in feed_competition_urls.values() for url in urls)
        for url in (*sitemaps, *rss, *feeds, *mapped_feeds, *templates):
            if urlparse(url).hostname not in hosts:
                raise EvidenceSourceError(f"URL host is not registered for {source_id}: {url}")
        budget = raw.get("request_budget", 6)
        pages = raw.get("max_pages_per_item", 2)
        interval = raw.get("min_interval_seconds", 2.0)
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in (budget, pages)):
            raise EvidenceSourceError(f"request budgets must be positive integers for {source_id}")
        if isinstance(interval, bool) or not isinstance(interval, (int, float)) or interval < 0:
            raise EvidenceSourceError(f"min_interval_seconds must be non-negative for {source_id}")
        sources.append(EvidenceSource(
            source_id=source_id,
            name=str(raw.get("name") or source_id).strip(),
            category=category,
            hosts=hosts,
            base_url=base_url,
            trusted_fields=trusted,
            authority=float(authority),
            independence_group=str(raw.get("independence_group") or source_id).strip(),
            sitemap_urls=sitemaps,
            rss_urls=rss,
            feed_urls=feeds,
            feed_competitions=feed_competitions,
            feed_competition_urls=feed_competition_urls,
            url_templates=templates,
            robots_url=robots_url,
            historical_only=bool(raw.get("historical_only", False)),
            request_budget=budget,
            min_interval_seconds=float(interval),
            max_pages_per_item=pages,
        ))
    return tuple(sources)


def sources_for_field(sources: Iterable[EvidenceSource], field_name: str) -> list[EvidenceSource]:
    if field_name in {
        "home_score", "away_score", "half_time_home_score",
        "half_time_away_score", "result_status",
    }:
        needed = "results"
    elif field_name in {"kickoff_utc", "kickoff_time_local", "kickoff_timezone"}:
        needed = "kickoff"
    elif field_name == "venue":
        needed = "venue"
    elif field_name == "round":
        needed = "round"
    elif field_name == "status":
        needed = "status"
    else:
        needed = "fixtures"
    return sorted(
        (source for source in sources if needed in source.trusted_fields),
        key=lambda source: (-source.authority, source.source_id),
    )
