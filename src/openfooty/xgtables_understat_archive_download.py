"""One-shot retrieval of the pinned 2025/26 Understat archive target files."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from .source_control import require_source_operation, source_permission_snapshot
from .xgtables_understat_file_audit import (
    INDEX_SHA256,
    TARGET_FILES,
    TARGET_LEAGUES,
    audit_dataset,
)
from .xgtables_understat_index_probe import INDEX_URL, summarise_index

SOURCE_ID = "xgtables_understat_archive"
ARCHIVE_BASE_URL = "https://www.xgtables.io/history/"
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
ALLOWED_HOSTS = {"www.xgtables.io", "xgtables.io"}
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_TOTAL_BYTES = 75 * 1024 * 1024
TIMEOUT_SECONDS = 30


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _status(response: Any) -> int:
    value = getattr(response, "status", None)
    return int(value if value is not None else response.getcode())


def _headers(response: Any) -> dict[str, str]:
    headers = response.headers
    return {
        "content_type": headers.get("Content-Type", ""),
        "content_length": headers.get("Content-Length", ""),
        "etag": headers.get("ETag", ""),
        "last_modified": headers.get("Last-Modified", ""),
        "date": headers.get("Date", ""),
    }


def _safe_download_url(relative_path: str) -> str:
    parsed = urlsplit(relative_path)
    path = PurePosixPath(relative_path)
    if (
        parsed.scheme
        or parsed.netloc
        or relative_path.startswith("/")
        or ".." in path.parts
        or not relative_path.endswith((".csv", ".zip"))
    ):
        raise ValueError(f"Unsafe archive path: {relative_path!r}")
    url = urljoin(ARCHIVE_BASE_URL, relative_path)
    resolved = urlsplit(url)
    if resolved.scheme != "https" or resolved.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Archive path resolved outside the approved host: {url}")
    if not url.startswith(ARCHIVE_BASE_URL):
        raise ValueError(f"Archive path escaped the pinned base URL: {url}")
    return url


def _target_downloads(index: dict[str, Any]) -> list[dict[str, str]]:
    downloads: list[dict[str, str]] = []
    for league in TARGET_LEAGUES:
        matches = [
            item for item in index.get("seasons", [])
            if isinstance(item, dict)
            and str(item.get("season", "")) == "2025"
            and str(item.get("league", "")) == league
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected exactly one 2025 archive entry for {league}; found {len(matches)}"
            )
        for filename in TARGET_FILES:
            relative_path = matches[0].get("downloads", {}).get(filename)
            if not isinstance(relative_path, str) or not relative_path:
                raise ValueError(f"Missing {filename} path for {league}")
            downloads.append({
                "league": league,
                "filename": filename,
                "relative_path": relative_path,
                "url": _safe_download_url(relative_path),
            })
    return downloads


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def collect(
    output_dir: str | Path,
    *,
    opener: Callable[..., Any] = urlopen,
) -> dict[str, Any]:
    """Fetch the index once and up to 15 target files once each; never retry."""
    require_source_operation(SOURCE_ID, "quarantine_collection")
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    request_count = 0
    raw_files: dict[str, bytes] = {}
    metadata: dict[str, dict[str, Any]] = {}
    failures: list[dict[str, Any]] = []
    stop_reason: str | None = None
    index_body = b""
    index_payload: dict[str, Any] = {}
    index_metadata: dict[str, Any] = {
        "http_status": None,
        "sha256": None,
        "size_bytes": 0,
    }

    index_request = Request(
        INDEX_URL,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    request_count += 1
    try:
        with opener(index_request, timeout=TIMEOUT_SECONDS) as response:
            index_status = _status(response)
            index_body = response.read(MAX_FILE_BYTES + 1)
            index_headers = _headers(response)
            final_url = response.geturl()
        if urlsplit(final_url).hostname not in ALLOWED_HOSTS:
            raise ValueError(f"Index redirected outside the approved host: {final_url}")
        index_metadata = {
            "http_status": index_status,
            "sha256": _sha256(index_body),
            "size_bytes": len(index_body),
            **index_headers,
            "url": INDEX_URL,
            "final_url": final_url,
        }
        if index_status != 200:
            stop_reason = f"index_http_{index_status}"
        elif len(index_body) > MAX_FILE_BYTES:
            stop_reason = "index_exceeded_size_limit"
        elif index_metadata["sha256"] != INDEX_SHA256:
            stop_reason = "pinned_index_hash_mismatch"
        else:
            index_payload = json.loads(index_body.decode("utf-8"))
    except HTTPError as exc:
        index_metadata.update({
            "http_status": exc.code,
            "url": INDEX_URL,
            "error": f"HTTPError {exc.code}: {exc.reason}",
        })
        stop_reason = f"index_http_{exc.code}"
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        index_metadata["error"] = f"{type(exc).__name__}: {exc}"
        stop_reason = "index_retrieval_or_validation_error"

    if index_body:
        index_name = "index.json" if index_payload else "index-response.bin"
        (output / index_name).write_bytes(index_body)

    if index_payload and stop_reason is None:
        try:
            downloads = _target_downloads(index_payload)
        except ValueError as exc:
            downloads = []
            stop_reason = f"index_path_validation_error: {exc}"
    else:
        downloads = []

    total_bytes = 0
    for item in downloads:
        key = f"{item['league']}|{item['filename']}"
        request = Request(
            item["url"],
            headers={
                "Accept": "text/csv, application/zip, application/octet-stream",
                "User-Agent": USER_AGENT,
            },
        )
        request_count += 1
        try:
            with opener(request, timeout=TIMEOUT_SECONDS) as response:
                status = _status(response)
                file_headers = _headers(response)
                final_url = response.geturl()
                if urlsplit(final_url).hostname not in ALLOWED_HOSTS:
                    raise ValueError(f"File redirected outside the approved host: {final_url}")
                content_length = int(file_headers["content_length"] or 0)
                if content_length > MAX_FILE_BYTES:
                    body = b""
                    file_error = "file_exceeded_per_file_size_limit"
                else:
                    body = response.read(MAX_FILE_BYTES + 1)
                    file_error = (
                        "file_exceeded_per_file_size_limit"
                        if len(body) > MAX_FILE_BYTES
                        else None
                    )
            if status == 200 and body and file_error is None:
                if total_bytes + len(body) > MAX_TOTAL_BYTES:
                    file_error = "archive_exceeded_total_size_limit"
                    body = b""
                else:
                    total_bytes += len(body)
                    raw_files[key] = body
                    destination = raw_dir / item["league"] / item["filename"]
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(body)
            metadata[key] = {
                "url": item["url"],
                "final_url": final_url,
                "http_status": status,
                "size_bytes": len(body) if body else None,
                "sha256": _sha256(body) if body else None,
                **file_headers,
                "error": file_error,
            }
            if status in (403, 429):
                stop_reason = f"provider_http_{status}_stop_without_retry"
                failures.append({"file": key, "status": status, "error": stop_reason})
                break
            if file_error:
                failures.append({"file": key, "status": status, "error": file_error})
                if "total_size" in file_error:
                    stop_reason = file_error
                    break
        except HTTPError as exc:
            metadata[key] = {
                "url": item["url"],
                "http_status": exc.code,
                "size_bytes": None,
                "sha256": None,
                "error": f"HTTPError {exc.code}: {exc.reason}",
            }
            failures.append({"file": key, "status": exc.code, "error": metadata[key]["error"]})
            if exc.code in (403, 429):
                stop_reason = f"provider_http_{exc.code}_stop_without_retry"
                break
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            message = f"{type(exc).__name__}: {exc}"
            metadata[key] = {
                "url": item["url"],
                "http_status": None,
                "size_bytes": None,
                "sha256": None,
                "error": message,
            }
            failures.append({"file": key, "status": None, "error": message})
            stop_reason = "network_or_redirect_error_stop_without_retry"
            break

    audit = audit_dataset(
        index_payload,
        raw_files,
        metadata,
        index_metadata,
        retrieved_at_utc=retrieved_at,
    )
    report = {
        "schema_version": 1,
        "report_type": "xgtables_understat_archive_file_retrieval",
        "retrieved_at_utc": retrieved_at,
        "source": {
            "source_id": SOURCE_ID,
            "publisher": "xGTables",
            "underlying_data_source": "Understat",
            "index_url": INDEX_URL,
            "archive_base_url": ARCHIVE_BASE_URL,
            "source_permissions": source_permission_snapshot(SOURCE_ID),
        },
        "retrieval": {
            "request_count": request_count,
            "maximum_requests": 16,
            "files_expected": len(TARGET_LEAGUES) * len(TARGET_FILES),
            "files_saved": len(raw_files),
            "total_saved_bytes": total_bytes,
            "retry_count": 0,
            "blocked_status_stops_without_retry": True,
            "anti_bot_or_access_controls_bypassed": False,
            "stop_reason": stop_reason,
            "failures": failures,
        },
        "index": {
            "http_status": index_metadata.get("http_status"),
            "size_bytes": index_metadata.get("size_bytes"),
            "sha256": index_metadata.get("sha256"),
            "pinned_sha256": INDEX_SHA256,
            "hash_matches": index_metadata.get("sha256") == INDEX_SHA256,
            "summary": summarise_index(index_payload) if index_payload else None,
        },
        "file_metadata": metadata,
        "audit": audit,
        "qualification": {
            "status": audit["qualification"]["status"],
            "canonical_ingestion": False,
            "training": False,
            "prediction": False,
        },
        "limitations": [
            "This is a private source-file retrieval and structural audit, not official validation.",
            "A CANDIDATE_ONLY result does not authorize feature promotion or model use.",
            "Historical Understat xG is not directly comparable with 2026/27 Sportmonks xG.",
        ],
    }
    _write_json(output / "metadata.json", metadata)
    _write_json(output / "report.json", report)
    (output / "report.md").write_text(render_markdown(report), encoding="utf-8")
    return report


def render_markdown(report: dict[str, Any]) -> str:
    retrieval = report["retrieval"]
    audit = report["audit"]
    lines = [
        "# xGTables Understat archive file retrieval",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Qualification: **{report['qualification']['status']}**",
        f"- Requests: {retrieval['request_count']}/16 (no retries)",
        f"- Files saved: {retrieval['files_saved']}/15",
        f"- Total saved bytes: {retrieval['total_saved_bytes']}",
        f"- Stop reason: {retrieval['stop_reason'] or 'none'}",
        f"- Index SHA-256: {report['index']['sha256']}",
        "",
        "| Competition | Fixtures | Expected | Shots | Expected | Maps | Expected | Details ZIP |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for league, item in audit["leagues"].items():
        lines.append(
            f"| {league} | {item['fixture_rows']} | {item['expected_fixture_rows']} | "
            f"{item['shot_rows']} | {item['expected_shot_rows']} | "
            f"{item['shot_map_fixture_ids']} | {item['expected_shot_maps']} | "
            f"{item['details_zip_valid']} |"
        )
    lines.extend(["", "## Integrity summary", ""])
    for key, value in audit["summary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "No canonical ingestion, training or prediction is enabled.",
            "Missing and conflicting observations remain explicit; no repair or imputation is performed.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = collect(args.output_dir)
    print(json.dumps({
        "qualification": report["qualification"]["status"],
        "request_count": report["retrieval"]["request_count"],
        "files_saved": report["retrieval"]["files_saved"],
        "stop_reason": report["retrieval"]["stop_reason"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
