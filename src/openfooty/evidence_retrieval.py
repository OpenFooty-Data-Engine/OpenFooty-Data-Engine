"""Independent evidence retrieval and quote verification.

The offline candidate validator checks shape, scheme and host. This module adds
the missing step: fetch the cited page, hash the bytes, and prove that the quoted
passage actually appears in the retrieved content.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .completion_evidence import is_aggregator_host, is_allowlisted_host

USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine)"
MAX_BYTES = 2_000_000
TIMEOUT_SECONDS = 20
TEXT_CONTENT_TYPES = (
    "text/html", "application/xhtml+xml", "application/json",
    "text/plain", "application/xml", "text/xml",
)
_TAG = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_MARKUP = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")


class EvidenceRetrievalError(ValueError):
    """The evidence request cannot be made safely."""


class _AllowlistedRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlparse(newurl)
        if target.scheme != "https" or not is_allowlisted_host(newurl) or is_aggregator_host(newurl):
            raise HTTPError(newurl, 403, "redirect target is not allowlisted", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_SAFE_OPENER = build_opener(_AllowlistedRedirectHandler())


@dataclass(frozen=True)
class EvidenceResult:
    status: str
    url: str
    final_url: str
    http_status: int | None
    content_type: str
    content_sha256: str
    content_bytes: int
    quote_found: bool
    retrieved_at_utc: str
    excerpt: str
    artifact_path: str | None
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None or value.utcoffset() is None:
        raise EvidenceRetrievalError("retrieval timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return _utc(value).isoformat(timespec="seconds").replace("+00:00", "Z")


def _normalize(text: str) -> str:
    return _SPACE.sub(" ", html.unescape(text)).strip().casefold()


def _visible_text(raw: bytes, content_type: str) -> str:
    charset = "utf-8"
    match = re.search(r"charset=([^;\s]+)", content_type, re.IGNORECASE)
    if match:
        charset = match.group(1).strip("\"'")
    try:
        text = raw.decode(charset, errors="replace")
    except LookupError:
        text = raw.decode("utf-8", errors="replace")
    if "html" in content_type or "xml" in content_type:
        text = _TAG.sub(" ", text)
        text = _MARKUP.sub(" ", text)
    return text


def _excerpt(text: str, quote: str) -> str:
    normalized_text = _normalize(text)
    normalized_quote = _normalize(quote)
    index = normalized_text.find(normalized_quote) if normalized_quote else -1
    if index < 0:
        return _SPACE.sub(" ", text).strip()[:500]
    start = max(0, index - 200)
    end = min(len(normalized_text), index + len(normalized_quote) + 200)
    return normalized_text[start:end][:900]


def _write_artifact(output: Path, digest: str, raw: bytes, result: EvidenceResult) -> str:
    output.mkdir(parents=True, exist_ok=True)
    raw_path = output / f"evidence_{digest}.raw"
    if raw_path.exists() and raw_path.read_bytes() != raw:
        raise EvidenceRetrievalError(f"Refusing to overwrite different evidence bytes: {raw_path}")
    if not raw_path.exists():
        raw_path.write_bytes(raw)
    json_path = output / f"evidence_{digest}.json"
    payload = json.dumps(result.as_dict(), indent=2, sort_keys=True) + "\n"
    # The raw bytes are immutable and content-addressed. A later fetch of the
    # same bytes legitimately has a different timestamp; keep the first metadata
    # record and return the shared artifact instead of failing the candidate.
    if not json_path.exists():
        json_path.write_text(payload, encoding="utf-8")
    return str(raw_path)


def retrieve_evidence(
    url: str,
    quote: str,
    output_dir: str | Path,
    *,
    opener=_SAFE_OPENER.open,
    timeout: int = TIMEOUT_SECONDS,
    max_bytes: int = MAX_BYTES,
    now: datetime | None = None,
) -> EvidenceResult:
    """Fetch one cited page and check whether the quote appears in its visible text."""
    if not isinstance(url, str) or not url.strip():
        raise EvidenceRetrievalError("source_url is required")
    if not isinstance(quote, str) or not quote.strip():
        raise EvidenceRetrievalError("quoted_evidence is required")
    if timeout < 1 or max_bytes < 1:
        raise EvidenceRetrievalError("timeout and max_bytes must be positive")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise EvidenceRetrievalError("evidence URL must be HTTPS")
    if is_aggregator_host(url):
        raise EvidenceRetrievalError("aggregator mirror is not independent evidence")
    if not is_allowlisted_host(url):
        raise EvidenceRetrievalError("evidence host is not allowlisted")

    retrieved = _utc(now)
    output = Path(output_dir)
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json,text/plain"})
    status: int | None = None
    final_url = url
    content_type = ""
    raw = b""
    reason = ""
    try:
        with opener(request, timeout=timeout) as response:
            status = int(getattr(response, "status", 200))
            final_url = str(getattr(response, "geturl", lambda: url)() or url)
            headers = getattr(response, "headers", {}) or {}
            content_type = str(headers.get("Content-Type", "") or "")
            raw = response.read(max_bytes + 1)
    except HTTPError as exc:
        status = int(exc.code)
        raw = exc.read(max_bytes + 1)
        content_type = str((getattr(exc, "headers", {}) or {}).get("Content-Type", "") or "")
        reason = f"HTTP_{status}"
    except (URLError, TimeoutError, OSError) as exc:
        reason = type(exc).__name__

    final = urlparse(final_url)
    if final.scheme != "https" or (final.hostname and not is_allowlisted_host(final_url)):
        reason = "REDIRECT_HOST_NOT_ALLOWED"
    if reason:
        status_value = "UNREACHABLE" if status is None else "HTTP_ERROR"
        result = EvidenceResult(
            status=status_value, url=url, final_url=final_url, http_status=status,
            content_type=content_type, content_sha256="", content_bytes=len(raw),
            quote_found=False, retrieved_at_utc=_iso(retrieved), excerpt="",
            artifact_path=None, reason=reason,
        )
        return result
    if len(raw) > max_bytes:
        return EvidenceResult(
            status="CONTENT_TOO_LARGE", url=url, final_url=final_url, http_status=status,
            content_type=content_type, content_sha256="", content_bytes=len(raw),
            quote_found=False, retrieved_at_utc=_iso(retrieved), excerpt="",
            artifact_path=None, reason="MAX_BYTES_EXCEEDED",
        )
    if content_type and not any(item in content_type.casefold() for item in TEXT_CONTENT_TYPES):
        return EvidenceResult(
            status="UNSUPPORTED_CONTENT", url=url, final_url=final_url, http_status=status,
            content_type=content_type, content_sha256="", content_bytes=len(raw),
            quote_found=False, retrieved_at_utc=_iso(retrieved), excerpt="",
            artifact_path=None, reason="NON_TEXT_CONTENT",
        )
    if status != 200:
        return EvidenceResult(
            status="HTTP_ERROR", url=url, final_url=final_url, http_status=status,
            content_type=content_type, content_sha256="", content_bytes=len(raw),
            quote_found=False, retrieved_at_utc=_iso(retrieved), excerpt="",
            artifact_path=None, reason=f"HTTP_{status}",
        )

    digest = hashlib.sha256(raw).hexdigest()
    text = _visible_text(raw, content_type)
    found = _normalize(quote) in _normalize(text)
    result = EvidenceResult(
        status="VERIFIED" if found else "QUOTE_NOT_FOUND",
        url=url,
        final_url=final_url,
        http_status=status,
        content_type=content_type,
        content_sha256=digest,
        content_bytes=len(raw),
        quote_found=found,
        retrieved_at_utc=_iso(retrieved),
        excerpt=_excerpt(text, quote),
        artifact_path=None,
        reason="" if found else "QUOTE_NOT_IN_RETRIEVED_CONTENT",
    )
    artifact_path = _write_artifact(output, digest, raw, result)
    result = EvidenceResult(**{**result.as_dict(), "artifact_path": artifact_path})
    return result


def verify_candidate_evidence(
    candidate: Mapping[str, Any],
    output_dir: str | Path,
    *,
    opener=_SAFE_OPENER.open,
    timeout: int = TIMEOUT_SECONDS,
    max_bytes: int = MAX_BYTES,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return an evidence verification envelope for one candidate."""
    if not isinstance(candidate, Mapping):
        raise EvidenceRetrievalError("candidate must be an object")
    result = retrieve_evidence(
        str(candidate.get("source_url") or ""),
        str(candidate.get("quoted_evidence") or ""),
        output_dir,
        opener=opener,
        timeout=timeout,
        max_bytes=max_bytes,
        now=now,
    )
    return result.as_dict()


def verify_candidates(
    candidates: list[Mapping[str, Any]],
    output_dir: str | Path,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """Verify a batch without letting one malformed citation hide the others."""
    verifications: list[dict[str, Any]] = []
    for candidate in candidates:
        try:
            verifications.append(verify_candidate_evidence(candidate, output_dir, **kwargs))
        except EvidenceRetrievalError as exc:
            verifications.append({
                "status": "INVALID_CITATION",
                "url": str((candidate or {}).get("source_url") or "") if isinstance(candidate, Mapping) else "",
                "final_url": "",
                "http_status": None,
                "content_type": "",
                "content_sha256": "",
                "content_bytes": 0,
                "quote_found": False,
                "retrieved_at_utc": "",
                "excerpt": "",
                "artifact_path": None,
                "reason": str(exc),
            })
    return verifications


def write_evidence_verification(
    candidates: list[Mapping[str, Any]],
    verifications: list[Mapping[str, Any]],
    output_dir: str | Path,
) -> Path:
    """Write one immutable batch artifact; never overwrite different content."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for candidate, verification in zip(candidates, verifications):
        rows.append({
            "candidate_id": str(candidate.get("candidate_id") or ""),
            "entity_key": str(candidate.get("entity_key") or ""),
            "field_name": str(candidate.get("field_name") or ""),
            "source_url": str(candidate.get("source_url") or ""),
            "verification": dict(verification),
        })
    body = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    path = output / f"evidence_verification_{digest[:16]}.json"
    payload = json.dumps({
        "schema_version": "evidence-verification-v1",
        "verification_sha256": digest,
        "count": len(rows),
        "verifications": rows,
    }, indent=2, sort_keys=True) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise EvidenceRetrievalError(f"Refusing to overwrite different verification artifact: {path}")
    if not path.exists():
        path.write_text(payload, encoding="utf-8")
    return path
