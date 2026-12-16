"""Bounded sitemap discovery with gzip, index traversal and explicit failures.

The 2 MB HTML extractor limit is not the sitemap protocol limit. This module
streams sitemap responses in chunks, enforces independent compressed and
decompressed caps, follows sitemap indexes within depth/child budgets, and
records a distinct status for access denial, missing sitemaps, rate limits,
server errors, invalid XML and size limits.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

USER_AGENT = "OpenFootyDataEngine/0.3 (+https://github.com/OpenFooty-Data-Engine)"
DEFAULT_MAX_BYTES = 10_000_000
DEFAULT_MAX_URLS = 50_000
DEFAULT_MAX_CHILD_SITEMAPS = 20
DEFAULT_MAX_DEPTH = 2
CHUNK_BYTES = 64 * 1024
FALLBACK_PATHS = ("/sitemap.xml", "/sitemap_index.xml", "/sitemap.xml.gz", "/wp-sitemap.xml")
_LOC = re.compile(r"<loc>\s*(.*?)\s*</loc>", re.IGNORECASE | re.DOTALL)
_ROBOTS_SITEMAP = re.compile(r"(?im)^\s*sitemap\s*:\s*(\S+)\s*$")

ACCESS_DENIED = "ACCESS_DENIED"
SITEMAP_NOT_FOUND = "SITEMAP_NOT_FOUND"
RATE_LIMITED = "RATE_LIMITED"
SERVER_ERROR = "SERVER_ERROR"
INVALID_SITEMAP = "INVALID_SITEMAP"
SIZE_LIMIT_EXCEEDED = "SIZE_LIMIT_EXCEEDED"
NETWORK_ERROR = "NETWORK_ERROR"
OK = "OK"


class SitemapError(RuntimeError):
    """A sitemap could not be retrieved or parsed safely."""

    def __init__(self, status: str, reason: str):
        super().__init__(reason)
        self.status = status
        self.reason = reason


@dataclass(frozen=True)
class SitemapDocument:
    url: str
    final_url: str
    status: str
    http_status: int | None
    content_sha256: str
    compressed_bytes: int
    decompressed_bytes: int
    urls: tuple[str, ...]
    child_sitemaps: tuple[str, ...]
    raw_path: str
    metadata_path: str
    reason: str


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _utc(value: datetime | None = None) -> datetime:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("sitemap timestamps must be timezone-aware")
    return current.astimezone(timezone.utc)


def _validate(url: str, allowed_hosts: Iterable[str]) -> None:
    parsed = urlparse(url)
    hosts = {host.lower() for host in allowed_hosts}
    if parsed.scheme != "https" or not parsed.hostname:
        raise SitemapError(INVALID_SITEMAP, "sitemap URL must be absolute HTTPS")
    if parsed.hostname.lower() not in hosts:
        raise SitemapError(INVALID_SITEMAP, f"host is not allowlisted: {parsed.hostname}")
    if parsed.username or parsed.password:
        raise SitemapError(INVALID_SITEMAP, "credentials in sitemap URLs are not permitted")


def _read_stream(response: Any, *, max_bytes: int) -> tuple[bytes, bool, int]:
    headers = getattr(response, "headers", {}) or {}
    content_length = headers.get("Content-Length")
    if content_length:
        try:
            if int(content_length) > max_bytes:
                raise SitemapError(SIZE_LIMIT_EXCEEDED, "Content-Length exceeds the sitemap cap")
        except ValueError:
            pass
    encoding = str(headers.get("Content-Encoding", "") or "").lower()
    compressed = "gzip" in encoding
    downloaded = 0
    decompressed = 0
    inflater = zlib.decompressobj(16 + zlib.MAX_WBITS) if compressed else None
    chunks: list[bytes] = []
    while True:
        chunk = response.read(CHUNK_BYTES)
        if not chunk:
            break
        downloaded += len(chunk)
        if downloaded > max_bytes:
            raise SitemapError(SIZE_LIMIT_EXCEEDED, "compressed sitemap exceeds the cap")
        if inflater is None and chunk[:2] == b"\x1f\x8b":
            inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
            compressed = True
        if inflater is not None:
            try:
                decoded = inflater.decompress(chunk, max_bytes - decompressed + 1)
            except zlib.error as exc:
                raise SitemapError(INVALID_SITEMAP, f"gzip decompression failed: {exc}") from exc
            decompressed += len(decoded)
            if decompressed > max_bytes:
                raise SitemapError(SIZE_LIMIT_EXCEEDED, "decompressed sitemap exceeds the cap")
            chunks.append(decoded)
        else:
            chunks.append(chunk)
    if inflater is not None:
        try:
            tail = inflater.flush()
        except zlib.error as exc:
            raise SitemapError(INVALID_SITEMAP, f"gzip decompression failed: {exc}") from exc
        decompressed += len(tail)
        if decompressed > max_bytes:
            raise SitemapError(SIZE_LIMIT_EXCEEDED, "decompressed sitemap exceeds the cap")
        chunks.append(tail)
    body = b"".join(chunks)
    return body, compressed, downloaded


def _archive(output_dir: Path, source_id: str, body: bytes, document: Mapping[str, Any]) -> tuple[str, str]:
    directory = output_dir / "sitemaps" / source_id
    directory.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(body).hexdigest()
    raw_path = directory / f"sitemap_{digest}.xml"
    if not raw_path.exists():
        raw_path.write_bytes(body)
    metadata_path = directory / f"sitemap_{digest}.json"
    payload = json.dumps(dict(document), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if not metadata_path.exists():
        metadata_path.write_text(payload, encoding="utf-8")
    return str(raw_path), str(metadata_path)


def fetch_sitemap(
    url: str,
    *,
    allowed_hosts: Iterable[str],
    source_id: str,
    output_dir: str | Path,
    opener: Callable = urlopen,
    robots_checker: Callable[[str], bool] | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
    timeout: float = 20.0,
    now: datetime | None = None,
) -> SitemapDocument:
    _validate(url, allowed_hosts)
    if max_bytes < 1:
        raise ValueError("max_bytes must be positive")
    if robots_checker is not None:
        try:
            allowed = robots_checker(url)
        except Exception as exc:  # noqa: BLE001 - a robots outage is a recorded failure
            raise SitemapError(NETWORK_ERROR, f"robots policy unavailable: {exc}") from exc
        if not allowed:
            raise SitemapError(ACCESS_DENIED, "robots.txt disallows sitemap retrieval")
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml, text/xml, */*"})
    status: int | None = None
    final_url = url
    body = b""
    compressed = False
    downloaded = 0
    try:
        with opener(request, timeout=timeout) as response:
            status = int(getattr(response, "status", 200))
            final_url = str(getattr(response, "geturl", lambda: url)() or url)
            _validate(final_url, allowed_hosts)
            if status != 200:
                raise SitemapError(SERVER_ERROR, f"unexpected HTTP status {status}")
            body, compressed, downloaded = _read_stream(response, max_bytes=max_bytes)
    except HTTPError as exc:
        status = int(exc.code)
        if status in (401, 403):
            raise SitemapError(ACCESS_DENIED, f"HTTP {status}") from exc
        if status == 404:
            raise SitemapError(SITEMAP_NOT_FOUND, "HTTP 404") from exc
        if status == 429:
            raise SitemapError(RATE_LIMITED, "HTTP 429") from exc
        if 500 <= status <= 599:
            raise SitemapError(SERVER_ERROR, f"HTTP {status}") from exc
        raise SitemapError(INVALID_SITEMAP, f"HTTP {status}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise SitemapError(NETWORK_ERROR, type(exc).__name__) from exc

    text = body.decode("utf-8", errors="replace")
    locations = [html.unescape(match).strip() for match in _LOC.findall(text)]
    if not locations:
        raise SitemapError(INVALID_SITEMAP, "no <loc> entries found")
    children: list[str] = []
    pages: list[str] = []
    for location in locations:
        target = urljoin(final_url, location)
        parsed = urlparse(target)
        if parsed.scheme != "https" or not parsed.hostname:
            continue
        lowered = parsed.path.casefold()
        if lowered.endswith((".xml", ".xml.gz")) and "sitemap" in lowered:
            children.append(target)
        else:
            pages.append(target)
    document = {
        "source_id": source_id,
        "url": url,
        "final_url": final_url,
        "status": OK,
        "http_status": status,
        "retrieved_at_utc": _iso(_utc(now)),
        "content_sha256": hashlib.sha256(body).hexdigest(),
        "compressed": compressed,
        "compressed_bytes": downloaded,
        "decompressed_bytes": len(body),
        "url_count": len(pages),
        "child_sitemap_count": len(children),
        "parser_version": "sitemap-discovery-v1",
    }
    raw_path, metadata_path = _archive(Path(output_dir), source_id, body, document)
    return SitemapDocument(
        url=url, final_url=final_url, status=OK, http_status=status,
        content_sha256=document["content_sha256"], compressed_bytes=downloaded,
        decompressed_bytes=len(body), urls=tuple(dict.fromkeys(pages)),
        child_sitemaps=tuple(dict.fromkeys(children)), raw_path=raw_path,
        metadata_path=metadata_path, reason="",
    )


def read_robots_sitemaps(
    robots_url: str,
    *,
    allowed_hosts: Iterable[str],
    opener: Callable = urlopen,
    timeout: float = 10.0,
    max_bytes: int = 256_000,
) -> tuple[str, ...]:
    if not robots_url:
        return ()
    _validate(robots_url, allowed_hosts)
    request = Request(robots_url, headers={"User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=timeout) as response:
            body = response.read(max_bytes + 1)
    except (HTTPError, URLError, TimeoutError, OSError):
        return ()
    if len(body) > max_bytes:
        return ()
    text = body.decode("utf-8", errors="replace")
    return tuple(dict.fromkeys(
        urljoin(robots_url, match) for match in _ROBOTS_SITEMAP.findall(text)
    ))


def discover_sitemap_urls(
    entry_urls: Iterable[str],
    *,
    source_id: str,
    allowed_hosts: Iterable[str],
    output_dir: str | Path,
    opener: Callable = urlopen,
    robots_checker: Callable[[str], bool] | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
    max_urls: int = DEFAULT_MAX_URLS,
    max_child_sitemaps: int = DEFAULT_MAX_CHILD_SITEMAPS,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_sitemaps: int = 20,
    fallback_paths: bool = True,
    timeout: float = 20.0,
    now: datetime | None = None,
) -> dict[str, Any]:
    hosts = tuple(allowed_hosts)
    entries = tuple(entry_urls)
    queue: list[tuple[str, int]] = [(url, 0) for url in entries]
    visited: set[str] = set()
    urls: list[str] = []
    documents: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    fetched = 0
    while queue and fetched < max_sitemaps and len(urls) < max_urls:
        url, depth = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        try:
            document = fetch_sitemap(
                url, allowed_hosts=hosts, source_id=source_id,
                output_dir=output_dir, opener=opener,
                robots_checker=robots_checker, max_bytes=max_bytes,
                timeout=timeout, now=now,
            )
        except SitemapError as exc:
            failures.append({"source_id": source_id, "url": url, "status": exc.status, "reason": exc.reason})
            if exc.status == SITEMAP_NOT_FOUND and fallback_paths:
                origin = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
                for path in FALLBACK_PATHS:
                    candidate = origin + path
                    if candidate not in visited and candidate not in {item[0] for item in queue}:
                        queue.append((candidate, depth))
            continue
        fetched += 1
        documents.append({
            "url": document.url, "final_url": document.final_url,
            "status": document.status, "http_status": document.http_status,
            "content_sha256": document.content_sha256,
            "compressed_bytes": document.compressed_bytes,
            "decompressed_bytes": document.decompressed_bytes,
            "url_count": len(document.urls),
            "child_sitemap_count": len(document.child_sitemaps),
            "raw_path": document.raw_path, "metadata_path": document.metadata_path,
        })
        for page_url in document.urls:
            if page_url not in urls:
                urls.append(page_url)
            if len(urls) >= max_urls:
                break
        if depth < max_depth:
            for child in document.child_sitemaps[:max_child_sitemaps]:
                if child not in visited:
                    queue.append((child, depth + 1))
    return {
        "schema_version": "sitemap-discovery-v1",
        "source_id": source_id,
        "generated_at_utc": _iso(_utc(now)),
        "urls": urls,
        "documents": documents,
        "failures": failures,
        "summary": {
            "sitemaps_fetched": fetched,
            "urls": len(urls),
            "failures": len(failures),
            "truncated": bool(queue) or len(urls) >= max_urls,
        },
    }
