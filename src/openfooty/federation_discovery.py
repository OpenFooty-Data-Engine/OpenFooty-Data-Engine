"""Discover public schedule evidence for federation source profiles.

Discovery is deliberately separate from qualification. It records what the
official page exposes, which same-host endpoints the page or its scripts
reference, and whether those responses contain fixture-like records. It never
changes a profile, enables collection or promotes canonical data.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from .adapters.official.federation import _candidate_lists, _flatten, _json_score

SCHEMA_VERSION = "federation-discovery-v1"
USER_AGENT = "OpenFooty-Data-Engine/1.0 (+https://github.com/OpenFooty-Data-Engine)"

INITIAL_PAGE_UNAVAILABLE = "INITIAL_PAGE_UNAVAILABLE"
NO_SCHEDULE_DATA_FOUND = "NO_SCHEDULE_DATA_FOUND"
EMBEDDED_SCHEDULE_DATA_FOUND = "EMBEDDED_SCHEDULE_DATA_FOUND"
PUBLIC_ENDPOINT_DISCOVERED = "PUBLIC_ENDPOINT_DISCOVERED"
ENDPOINT_CANDIDATES_UNVERIFIED = "ENDPOINT_CANDIDATES_UNVERIFIED"
HTML_SCHEDULE_CANDIDATE = "HTML_SCHEDULE_CANDIDATE"
TECHNICALLY_BLOCKED = "TECHNICALLY_BLOCKED"
ALREADY_QUALIFIED = "ALREADY_QUALIFIED"

_ENDPOINT_HINTS = (
    "fixture",
    "match",
    "schedule",
    "calendar",
    "calendario",
    "spielplan",
    "wedstrijd",
    "partite",
    "matchday",
    "results",
    "competition",
    "season",
    "api",
    ".json",
    ".xml",
    ".ics",
)
_REJECT_HINTS = (
    "login",
    "signin",
    "register",
    "privacy",
    "cookie",
    "terms",
    "shop",
    "ticket",
    "news",
    "video",
    "image",
    "photo",
    "podcast",
    "career",
    "contact",
    "about",
)
_SCRIPT_JSON_TYPES = {
    "application/json",
    "application/ld+json",
    "application/vnd.api+json",
}


def _text(value: object) -> str:
    return str(value or "").strip()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _header(headers: Any, name: str) -> str:
    if headers is None:
        return ""
    if hasattr(headers, "get"):
        value = headers.get(name)
        if value is None:
            value = headers.get(name.lower())
        return _text(value)
    return ""


def _defrag(url: str) -> str:
    return urllib.parse.urldefrag(url)[0]


def _same_site(left: str, right: str) -> bool:
    left_host = urllib.parse.urlsplit(left).netloc.casefold().removeprefix("www.")
    right_host = urllib.parse.urlsplit(right).netloc.casefold().removeprefix("www.")
    if not left_host or not right_host:
        return False
    return (
        left_host == right_host
        or left_host.endswith("." + right_host)
        or right_host.endswith("." + left_host)
    )


def _looks_like_schedule_url(url: str) -> bool:
    lowered = url.casefold()
    return any(hint in lowered for hint in _ENDPOINT_HINTS) and not any(
        hint in lowered for hint in _REJECT_HINTS
    )


def _candidate_score(url: str, kind: str) -> int:
    lowered = url.casefold()
    score = 0
    if kind == "script_reference":
        score += 5
    elif kind == "script_source":
        score += 3
    if any(suffix in lowered for suffix in (".json", ".xml", ".ics")):
        score += 6
    if "/api" in lowered or "apim" in lowered or "api." in lowered:
        score += 4
    if any(hint in lowered for hint in ("fixture", "match", "schedule", "calendar")):
        score += 3
    if any(hint in lowered for hint in ("other-competitions", "femenino", "easports", "genuine")):
        score -= 4
    if any(hint in lowered for hint in ("-int.", "internal", "staging", "localhost", "webview")):
        score -= 10
    return score


def _urls_in_text(text: str, base_url: str) -> list[tuple[str, str]]:
    """Extract same-site schedule URLs referenced by HTML or JavaScript."""
    found: dict[str, str] = {}
    normalized = text.replace("\\/", "/")
    for match in re.finditer(r'["\'](https?://[^"\']+|/[A-Za-z0-9_\-./?=&%:]+)["\']', normalized):
        absolute = _defrag(urllib.parse.urljoin(base_url, match.group(1)))
        if not absolute.startswith(("http://", "https://")):
            continue
        if not _same_site(base_url, absolute):
            continue
        if not _looks_like_schedule_url(absolute):
            continue
        if absolute == _defrag(base_url):
            continue
        found.setdefault(absolute, "text_reference")
    return sorted(found.items())


@dataclass
class _Page:
    scripts: list[tuple[dict[str, str], str]] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    script_sources: list[str] = field(default_factory=list)
    text: str = ""


class _Inspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.page = _Page()
        self._script_attrs: dict[str, str] | None = None
        self._script_data: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "script":
            self._script_attrs = values
            self._script_data = []
            source = values.get("src", "")
            if source:
                self.page.script_sources.append(source)
        elif tag == "a" and values.get("href"):
            self.page.links.append(values["href"])
        elif tag == "link" and values.get("href"):
            self.page.links.append(values["href"])

    def handle_data(self, data: str) -> None:
        if self._script_attrs is not None:
            self._script_data.append(data)
        self.page.text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._script_attrs is not None:
            self.page.scripts.append((self._script_attrs, "".join(self._script_data)))
            self._script_attrs = None
            self._script_data = []


def _parse_html(text: str) -> _Page:
    parser = _Inspector()
    try:
        parser.feed(text)
    except Exception:  # noqa: BLE001 - malformed public HTML must not abort discovery
        pass
    return parser.page


def _inline_json(text: str) -> list[Any]:
    bodies: list[Any] = []
    decoder = json.JSONDecoder()
    for match in re.finditer(
        r"(?:window\.)?(?:__NEXT_DATA__|__INITIAL_STATE__|__APOLLO_STATE__|__NUXT__)\s*=\s*",
        text,
    ):
        start = text.find("{", match.end())
        if start < 0:
            continue
        try:
            body, _ = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            continue
        bodies.append(body)
    return bodies


def _json_ld_events(text: str) -> list[Mapping[str, Any]]:
    events: list[Mapping[str, Any]] = []
    for match in re.finditer(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        text,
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
            if str(item.get("@type") or "").casefold() in {"sportsevent", "event"}:
                events.append(item)
            stack.extend(value for value in item.values() if isinstance(value, (Mapping, list)))
    return events


def _fixture_item_score(item: Mapping[str, Any]) -> int:
    paths = " ".join(_flatten(item)).casefold()
    has_home = "home" in paths
    has_away = "away" in paths
    has_team = any(term in paths for term in ("team", "club", "competitor"))
    has_schedule = any(
        term in paths
        for term in ("kickoff", "startdate", "datetime", "date", "time", "status", "round", "matchday", "venue")
    )
    if has_home and has_away and has_schedule:
        return 3
    if has_home and has_away and has_team:
        return 2
    return 0


def _fixture_records(body: Any) -> tuple[int, list[str], str]:
    candidates = []
    if isinstance(body, list) and _json_score(body):
        candidates.append((_json_score(body), "root", body))
    candidates.extend(_candidate_lists(body))
    if not candidates:
        return 0, [], ""
    candidates.sort(key=lambda row: (-row[0], row[1]))
    score, path, items = candidates[0]
    matched = [
        item
        for item in items[:50]
        if isinstance(item, Mapping) and _fixture_item_score(item) >= 2
    ]
    if not matched:
        return 0, [], f"score={score};path={path};fixture_fields=0"
    fields = sorted({str(key) for item in matched for key in item})
    return len(matched), fields, f"score={score};path={path}"


def _embedded_bodies(page: _Page) -> list[tuple[str, Any]]:
    bodies: list[tuple[str, Any]] = []
    for attrs, data in page.scripts:
        script_type = _text(attrs.get("type")).casefold()
        script_id = _text(attrs.get("id"))
        if script_type not in _SCRIPT_JSON_TYPES and script_id not in {
            "__NEXT_DATA__",
            "__NUXT__",
        }:
            continue
        try:
            bodies.append((script_id or script_type, json.loads(data)))
        except json.JSONDecodeError:
            continue
    for body in _inline_json(page.text):
        bodies.append(("inline_state", body))
    return bodies


def _candidate_urls(page: _Page, base_url: str) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for source, kind in [
        *((url, "page_link") for url in page.links),
        *((url, "script_source") for url in page.script_sources),
    ]:
        absolute = _defrag(urllib.parse.urljoin(base_url, source))
        if not absolute.startswith(("http://", "https://")):
            continue
        if absolute == _defrag(base_url):
            continue
        if not _same_site(base_url, absolute):
            continue
        if not _looks_like_schedule_url(absolute):
            continue
        found.setdefault(absolute, kind)
    for attrs, data in page.scripts:
        for match in re.finditer(r'["\'](/[^"\']+|https?://[^"\']+)["\']', data):
            absolute = _defrag(urllib.parse.urljoin(base_url, match.group(1)))
            if not absolute.startswith(("http://", "https://")):
                continue
            if absolute == _defrag(base_url):
                continue
            if not _same_site(base_url, absolute):
                continue
            if not _looks_like_schedule_url(absolute):
                continue
            found.setdefault(absolute, "script_reference")
    return sorted(found.items())


def _fetch(
    url: str,
    *,
    timeout: float,
    max_bytes: int,
    opener: Callable[..., Any] | None,
) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    result: dict[str, Any] = {
        "url": url,
        "final_url": "",
        "http_status": None,
        "content_type": "",
        "bytes": 0,
        "sha256": "",
        "text": "",
        "error": "",
    }
    try:
        open_url = opener or urllib.request.urlopen
        with open_url(request, timeout=timeout) as response:  # noqa: S310 - public URL
            raw = response.read(max_bytes)
            result.update(
                {
                    "final_url": response.geturl(),
                    "http_status": response.status,
                    "content_type": _header(response.headers, "Content-Type"),
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "text": raw.decode("utf-8", errors="replace"),
                }
            )
    except urllib.error.HTTPError as error:
        result.update(
            {
                "http_status": error.code,
                "content_type": _header(error.headers, "Content-Type"),
                "error": str(error),
            }
        )
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        result["error"] = str(error)
    return result


def _response_kind(content_type: str, text: str) -> str:
    lowered = content_type.casefold()
    stripped = text.lstrip()
    if "json" in lowered or stripped.startswith(("{", "[")):
        return "json"
    if "html" in lowered or "<html" in text[:500].casefold():
        return "html"
    if "xml" in lowered:
        return "xml"
    if "calendar" in lowered or "BEGIN:VCALENDAR" in text[:200]:
        return "ics"
    return "other"


def _inspect_body(url: str, content_type: str, text: str) -> dict[str, Any]:
    kind = _response_kind(content_type, text)
    result: dict[str, Any] = {
        "kind": kind,
        "fixture_records": 0,
        "fixture_fields": [],
        "json_path": "",
        "embedded_bodies": 0,
        "json_ld_events": 0,
        "html_links": 0,
    }
    if kind == "json":
        try:
            body = json.loads(text)
        except json.JSONDecodeError:
            return result
        records, fields, path = _fixture_records(body)
        result.update(
            {
                "fixture_records": records,
                "fixture_fields": fields,
                "json_path": path,
            }
        )
        return result
    if kind == "html":
        page = _parse_html(text)
        result["html_links"] = len(page.links) + len(page.script_sources)
        for _, body in _embedded_bodies(page):
            records, fields, path = _fixture_records(body)
            result["embedded_bodies"] += 1
            if records > result["fixture_records"]:
                result.update(
                    {
                        "fixture_records": records,
                        "fixture_fields": fields,
                        "json_path": path,
                    }
                )
        events = _json_ld_events(text)
        result["json_ld_events"] = len(events)
        if len(events) > result["fixture_records"]:
            result.update(
                {
                    "fixture_records": len(events),
                    "fixture_fields": sorted({str(key) for item in events for key in item}),
                    "json_path": "json_ld",
                }
            )
    return result


def discover_profile(
    profile: Mapping[str, Any],
    *,
    opener: Callable[..., Any] | None = None,
    timeout: float = 15.0,
    max_bytes: int = 2_000_000,
    max_requests: int = 8,
) -> dict[str, Any]:
    source_id = _text(profile.get("source_id"))
    pages = profile.get("pages") if isinstance(profile.get("pages"), list) else []
    start_url = _text((pages[0] or {}).get("url")) if pages else ""
    budget = profile.get("request_budget") if isinstance(profile.get("request_budget"), Mapping) else {}
    max_requests = max(1, min(max_requests, int(budget.get("max_requests") or max_requests)))
    max_bytes = max(1, min(max_bytes, int(budget.get("max_bytes") or max_bytes)))
    report: dict[str, Any] = {
        "source_id": source_id,
        "competition_id": _text(profile.get("competition_id")),
        "season_id": _text(profile.get("season_id")),
        "start_url": start_url,
        "state": INITIAL_PAGE_UNAVAILABLE,
        "collection_enabled": bool(profile.get("collection_enabled")),
        "auto_enable_performed": False,
        "requests_attempted": 0,
        "initial_page": {},
        "embedded": [],
        "endpoints": [],
        "candidate_urls": [],
        "failure": "",
    }
    if (
        _text(profile.get("qualification_status")) == "IDENTITY_QUALIFIED"
        and bool(profile.get("collection_enabled"))
    ):
        report["state"] = ALREADY_QUALIFIED
        report["failure"] = "SKIPPED_ALREADY_QUALIFIED"
        return report
    if not start_url.startswith(("http://", "https://")):
        report["failure"] = "PROFILE_HAS_NO_HTTP_START_URL"
        return report

    initial = _fetch(start_url, timeout=timeout, max_bytes=max_bytes, opener=opener)
    report["requests_attempted"] += 1
    report["initial_page"] = {
        key: initial[key]
        for key in (
            "url",
            "final_url",
            "http_status",
            "content_type",
            "bytes",
            "sha256",
            "error",
        )
    }
    if initial["http_status"] is None or initial["http_status"] >= 400:
        report["failure"] = initial["error"] or f"HTTP_{initial['http_status']}"
        report["state"] = (
            TECHNICALLY_BLOCKED
            if initial["http_status"] in {401, 403, 429}
            else INITIAL_PAGE_UNAVAILABLE
        )
        return report

    inspection = _inspect_body(start_url, initial["content_type"], initial["text"])
    report["initial_page"].update(inspection)
    report["state"] = NO_SCHEDULE_DATA_FOUND
    page = _parse_html(initial["text"]) if inspection["kind"] == "html" else _Page()
    for label, body in _embedded_bodies(page) if inspection["kind"] == "html" else []:
        records, fields, path = _fixture_records(body)
        report["embedded"].append(
            {
                "label": label,
                "fixture_records": records,
                "fixture_fields": fields,
                "json_path": path,
            }
        )

    candidates = _candidate_urls(page, initial["final_url"] or start_url)
    pending = list(candidates)
    seen = {_defrag(start_url), *(_defrag(url) for url, _ in pending)}
    if inspection["fixture_records"]:
        report["state"] = (
            PUBLIC_ENDPOINT_DISCOVERED
            if inspection["kind"] == "json"
            else EMBEDDED_SCHEDULE_DATA_FOUND
        )

    while pending and report["requests_attempted"] < max_requests:
        pending.sort(key=lambda item: (-_candidate_score(*item), item[0]))
        url, kind = pending.pop(0)
        response = _fetch(url, timeout=timeout, max_bytes=max_bytes, opener=opener)
        report["requests_attempted"] += 1
        body_inspection = _inspect_body(url, response["content_type"], response["text"])
        endpoint = {
            "url": url,
            "kind": kind,
            "candidate_score": _candidate_score(url, kind),
            "final_url": response["final_url"],
            "http_status": response["http_status"],
            "content_type": response["content_type"],
            "bytes": response["bytes"],
            "sha256": response["sha256"],
            "error": response["error"],
            **body_inspection,
        }
        report["endpoints"].append(endpoint)
        if body_inspection["fixture_records"]:
            report["state"] = PUBLIC_ENDPOINT_DISCOVERED
        discovered: list[tuple[str, str]] = []
        if body_inspection["kind"] == "html":
            discovered = _candidate_urls(
                _parse_html(response["text"]), response["final_url"] or url
            )
        elif body_inspection["kind"] == "json" and "javascript" not in response["content_type"].casefold():
            discovered = []
        else:
            discovered = _urls_in_text(
                response["text"], response["final_url"] or url
            )
        for found_url, found_kind in discovered:
            if found_url not in seen:
                seen.add(found_url)
                pending.append((found_url, found_kind))
    report["candidate_urls"] = [
        {"url": url, "kind": kind, "score": _candidate_score(url, kind)}
        for url, kind in sorted(
            set(candidates) | {(row["url"], row["kind"]) for row in report["endpoints"]},
            key=lambda item: (-_candidate_score(*item), item[0]),
        )
    ]

    if report["state"] in {INITIAL_PAGE_UNAVAILABLE, TECHNICALLY_BLOCKED}:
        return report
    if report["state"] not in {EMBEDDED_SCHEDULE_DATA_FOUND, PUBLIC_ENDPOINT_DISCOVERED}:
        if report["candidate_urls"] or report["endpoints"]:
            report["state"] = ENDPOINT_CANDIDATES_UNVERIFIED
        elif inspection["kind"] == "html" and any(
            hint in initial["text"].casefold()
            for hint in ("fixture", "match", "calendar", "schedule")
        ):
            report["state"] = HTML_SCHEDULE_CANDIDATE
        else:
            report["state"] = NO_SCHEDULE_DATA_FOUND
    return report


def discover_profiles(
    profiles: Iterable[Mapping[str, Any]],
    *,
    opener: Callable[..., Any] | None = None,
    timeout: float = 15.0,
    max_bytes: int = 2_000_000,
    max_requests: int = 8,
) -> dict[str, Any]:
    results = [
        discover_profile(
            profile,
            opener=opener,
            timeout=timeout,
            max_bytes=max_bytes,
            max_requests=max_requests,
        )
        for profile in profiles
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": _now(),
        "summary": {
            "profiles": len(results),
            "by_state": dict(sorted(Counter(row["state"] for row in results).items())),
            "with_fixture_records": sum(
                row["initial_page"].get("fixture_records", 0) > 0
                or any(item["fixture_records"] > 0 for item in row["endpoints"])
                for row in results
            ),
            "collection_enabled": sum(row["collection_enabled"] for row in results),
            "auto_enable_performed": False,
        },
        "profiles": results,
    }


def load_profiles(path: str | Path) -> list[dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    profiles = payload.get("profiles")
    if not isinstance(profiles, list):
        raise ValueError("Federation profile registry has no profiles")
    return [dict(item) for item in profiles if isinstance(item, Mapping)]


def write_discovery_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "federation_discovery.json"
    path.write_text(
        json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
