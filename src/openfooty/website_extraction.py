"""Reusable, rights-gated extraction for permitted public football sources.

This module captures source documents as immutable raw evidence and extracts
structured JSON, JSON-LD and HTML tables. It does not normalize or promote data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable


USER_AGENT = "OpenFootyDataEngine/0.3 (+https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine)"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class ExtractionError(RuntimeError):
    """A source request or document extraction failed."""


@dataclass(frozen=True)
class SourcePolicy:
    source_id: str
    allowed_hosts: tuple[str, ...]
    robots_url: str
    min_interval_seconds: float = 2.0
    max_response_bytes: int = 2_000_000
    timeout_seconds: float = 20.0
    max_attempts: int = 3
    cache_ttl_seconds: int = 300
    operation: str = "collection"
    output_subdir: str = "raw"

    def validate_url(self, url: str) -> None:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ExtractionError("Only absolute HTTPS source URLs are permitted.")
        if parsed.hostname.lower() not in {host.lower() for host in self.allowed_hosts}:
            raise ExtractionError(f"Host is not allowlisted for {self.source_id}: {parsed.hostname}")
        if parsed.username or parsed.password:
            raise ExtractionError("Credentials in source URLs are not permitted.")


@dataclass
class ExtractionResult:
    source_id: str
    url: str
    final_url: str
    retrieved_at_utc: str
    http_status: int
    content_type: str
    payload_sha256: str
    raw_evidence_path: str
    metadata_path: str
    from_cache: bool
    json_data: Any = None
    json_ld: list[Any] | None = None
    html_tables: list[list[list[str]]] | None = None


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._jsonld: list[str] = []
        self._in_jsonld = False
        self._script_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = []
        elif tag == "script" and "ld+json" in (attributes.get("type") or "").lower():
            self._in_jsonld = True
            self._script_parts = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)
        if self._in_jsonld:
            self._script_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.tables.append(self._table)
            self._table = None
        elif tag == "script" and self._in_jsonld:
            raw = "".join(self._script_parts).strip()
            if raw:
                self._jsonld.append(raw)
            self._in_jsonld = False
            self._script_parts = []


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _retry_delay(headers: Any, attempt: int) -> float:
    retry_after = headers.get("Retry-After") if headers else None
    if retry_after:
        try:
            return min(max(float(retry_after), 0.0), 30.0)
        except ValueError:
            pass
    return min(2 ** attempt, 8)


def _read_robots(url: str, user_agent: str, opener: Callable = urllib.request.urlopen) -> urllib.robotparser.RobotFileParser:
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(url)
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with opener(request, timeout=8) as response:
            status = getattr(response, "status", 200)
            if status >= 500:
                raise ExtractionError(f"Robots policy unavailable (HTTP {status}); request denied.")
            body = response.read(256_000).decode("utf-8", errors="replace")
            parser.parse(body.splitlines())
    except urllib.error.HTTPError as error:
        if error.code == 404:
            parser.parse([])
        else:
            raise ExtractionError(f"Unable to read robots policy (HTTP {error.code}).") from error
    except (OSError, TimeoutError) as error:
        raise ExtractionError(f"Unable to read robots policy: {error}") from error
    return parser


class PublicWebsiteExtractor:
    """Fetch and archive one allowlisted public document under a source policy."""

    def __init__(
        self,
        policy: SourcePolicy,
        evidence_root: str | Path,
        *,
        opener: Callable = urllib.request.urlopen,
        robots_checker: Callable[[str, str], bool] | None = None,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.policy = policy
        self.evidence_root = Path(evidence_root) / policy.source_id
        self.opener = opener
        self.robots_checker = robots_checker
        self.sleeper = sleeper
        self.clock = clock
        self._last_request_at: dict[str, float] = {}

    def _robots_allowed(self, url: str) -> bool:
        if self.robots_checker is not None:
            return bool(self.robots_checker(url, USER_AGENT))
        parser = _read_robots(self.policy.robots_url, USER_AGENT, self.opener)
        return parser.can_fetch(USER_AGENT, url)

    def _fetch(self, url: str) -> tuple[bytes, int, str, str]:
        self.policy.validate_url(url)
        if not self._robots_allowed(url):
            raise ExtractionError(f"robots.txt disallows extraction for {url}")
        host = urllib.parse.urlparse(url).hostname or ""
        last_error: Exception | None = None
        for attempt in range(self.policy.max_attempts):
            previous = self._last_request_at.get(host)
            if previous is not None:
                wait = self.policy.min_interval_seconds - (self.clock() - previous)
                if wait > 0:
                    self.sleeper(wait)
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/json, text/html;q=0.9, */*;q=0.5",
                },
            )
            self._last_request_at[host] = self.clock()
            try:
                with self.opener(request, timeout=self.policy.timeout_seconds) as response:
                    status = getattr(response, "status", 200)
                    final_url = response.geturl() if hasattr(response, "geturl") else url
                    self.policy.validate_url(final_url)
                    if status != 200:
                        raise ExtractionError(f"Unexpected HTTP status {status} for {url}")
                    body = response.read(self.policy.max_response_bytes + 1)
                    if len(body) > self.policy.max_response_bytes:
                        raise ExtractionError(
                            f"Response exceeded {self.policy.max_response_bytes} byte limit."
                        )
                    content_type = response.headers.get("Content-Type", "")
                    return body, status, content_type, final_url
            except urllib.error.HTTPError as error:
                last_error = error
                if error.code not in RETRYABLE_STATUS or attempt + 1 >= self.policy.max_attempts:
                    raise ExtractionError(f"HTTP {error.code} while retrieving {url}") from error
                self.sleeper(_retry_delay(error.headers, attempt))
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                last_error = error
                if attempt + 1 >= self.policy.max_attempts:
                    break
                self.sleeper(_retry_delay({}, attempt))
        raise ExtractionError(f"Request failed after {self.policy.max_attempts} attempts: {last_error}")

    def extract(self, url: str) -> ExtractionResult:
        body, status, content_type, final_url = self._fetch(url)
        digest = hashlib.sha256(body).hexdigest()
        retrieved_at = _utc_now()
        suffix = mimetypes.guess_extension(content_type.split(";", 1)[0].strip()) or ".bin"
        if "json" in content_type.lower() or body.lstrip().startswith((b"{", b"[")):
            suffix = ".json"
        elif "html" in content_type.lower() or b"<html" in body[:512].lower():
            suffix = ".html"
        self.evidence_root.mkdir(parents=True, exist_ok=True)
        stem = f"{retrieved_at.replace(':', '').replace('-', '')}_{digest[:16]}"
        raw_path = self.evidence_root / f"{stem}{suffix}"
        metadata_path = self.evidence_root / f"{stem}.metadata.json"
        raw_path.write_bytes(body)
        metadata = {
            "source_id": self.policy.source_id,
            "requested_url": url,
            "final_url": final_url,
            "retrieved_at_utc": retrieved_at,
            "http_status": status,
            "content_type": content_type,
            "payload_sha256": digest,
            "byte_length": len(body),
            "parser_version": "website-extraction-v1",
            "verification_status": "UNVERIFIED",
            "canonical_ingestion": False,
            "prediction_use_authorized": False,
            "training_use_authorized": False,
            "source_policy": asdict(self.policy),
        }
        metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        text_body = body.decode("utf-8-sig", errors="replace")
        json_data = None
        json_ld: list[Any] = []
        tables: list[list[list[str]]] = []
        if suffix == ".json":
            try:
                json_data = json.loads(text_body)
            except json.JSONDecodeError as error:
                raise ExtractionError(f"Malformed JSON document: {error}") from error
        elif suffix == ".html":
            parser = _TableParser()
            parser.feed(text_body)
            tables = parser.tables
            for raw in parser._jsonld:
                try:
                    json_ld.append(json.loads(raw))
                except json.JSONDecodeError:
                    # Keep malformed JSON-LD in the raw evidence; do not silently repair it.
                    json_ld.append({"_parse_error": "invalid_json_ld", "_raw": raw})
        return ExtractionResult(
            source_id=self.policy.source_id,
            url=url,
            final_url=final_url,
            retrieved_at_utc=retrieved_at,
            http_status=status,
            content_type=content_type,
            payload_sha256=digest,
            raw_evidence_path=str(raw_path),
            metadata_path=str(metadata_path),
            from_cache=False,
            json_data=json_data,
            json_ld=json_ld,
            html_tables=tables,
        )


def load_source_policies(path: str | Path) -> dict[str, SourcePolicy]:
    import tomllib

    payload = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    policies = {}
    for item in payload.get("sources", []):
        policy = SourcePolicy(
            source_id=item["source_id"],
            allowed_hosts=tuple(item["allowed_hosts"]),
            robots_url=item["robots_url"],
            min_interval_seconds=float(item.get("min_interval_seconds", 2)),
            max_response_bytes=int(item.get("max_response_bytes", 2_000_000)),
            timeout_seconds=float(item.get("timeout_seconds", 20)),
            max_attempts=int(item.get("max_attempts", 3)),
            cache_ttl_seconds=int(item.get("cache_ttl_seconds", 300)),
            operation=item.get("operation", "collection"),
            output_subdir=item.get("output_subdir", "raw"),
        )
        if policy.source_id in policies:
            raise ValueError(f"Duplicate website extraction source: {policy.source_id}")
        policies[policy.source_id] = policy
    return policies


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract one permitted public source document to raw evidence.")
    parser.add_argument("source_id")
    parser.add_argument("url")
    parser.add_argument("--config", default="config/website_extraction_sources.toml")
    parser.add_argument("--evidence-dir", default="data/quarantine/raw_website_evidence")
    args = parser.parse_args()
    policies = load_source_policies(args.config)
    if args.source_id not in policies:
        raise SystemExit(f"Unknown or unconfigured extraction source: {args.source_id}")
    from .source_control import require_source_operation

    policy = policies[args.source_id]
    try:
        require_source_operation(policy.source_id, policy.operation)
        result = PublicWebsiteExtractor(policy, args.evidence_dir).extract(args.url)
    except Exception as error:
        report = {
            "source_id": args.source_id,
            "url": args.url,
            "attempted_at_utc": _utc_now(),
            "status": "FAILED",
            "error_type": type(error).__name__,
            "error": str(error),
            "raw_evidence_preserved": False,
            "canonical_ingestion": False,
            "prediction_use_authorized": False,
            "training_use_authorized": False,
        }
        failure_dir = Path(args.evidence_dir) / args.source_id
        failure_dir.mkdir(parents=True, exist_ok=True)
        failure_path = failure_dir / f"failure_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
        failure_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        raise SystemExit(2) from error
    summary = {
        "source_id": result.source_id,
        "url": result.url,
        "http_status": result.http_status,
        "payload_sha256": result.payload_sha256,
        "raw_evidence_path": result.raw_evidence_path,
        "metadata_path": result.metadata_path,
        "json_document": result.json_data is not None,
        "json_ld_blocks": len(result.json_ld or []),
        "html_tables": len(result.html_tables or []),
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
        "training_use_authorized": False,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
