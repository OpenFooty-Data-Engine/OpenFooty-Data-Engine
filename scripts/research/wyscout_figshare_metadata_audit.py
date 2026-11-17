#!/usr/bin/env python3
"""Read-only Figshare metadata qualification for the Wyscout collection.

This stage never downloads dataset files. It records public item/file metadata so
licence and access gates can be reviewed before a separate content audit.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "https://api.figshare.com/v2"
COLLECTION_ID = os.environ.get("FIGSHARE_COLLECTION_ID", "4415000")
OUT = Path(os.environ.get("AUDIT_OUTPUT_DIR", "audit-artifacts/wyscout"))
USER_AGENT = "OpenFooty-Data-Engine-metadata-qualification/1.0 (public metadata only)"
TIMEOUT = 25


class AuditBlocked(RuntimeError):
    pass


def get_json(url: str):
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urlopen(req, timeout=TIMEOUT) as response:
            raw = response.read()
            return json.loads(raw), raw
    except HTTPError as exc:
        if exc.code in (403, 429):
            raise AuditBlocked(f"Figshare returned HTTP {exc.code}; stopping without retry or bypass.") from exc
        raise AuditBlocked(f"Figshare metadata request failed with HTTP {exc.code}.") from exc
    except (URLError, TimeoutError) as exc:
        raise AuditBlocked(f"Figshare metadata request failed: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise AuditBlocked("Figshare returned a non-JSON metadata response.") from exc


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    collection_url = f"{API}/collections/{COLLECTION_ID}"
    collection, collection_raw = get_json(collection_url)
    time.sleep(1.0)

    articles_url = f"{API}/collections/{COLLECTION_ID}/articles?page_size=100"
    articles, articles_raw = get_json(articles_url)
    if not isinstance(articles, list) or not articles:
        raise AuditBlocked("Collection API returned no article list; no files were downloaded.")

    records = []
    for article_stub in articles:
        article_id = article_stub.get("id")
        if not article_id:
            continue
        time.sleep(1.0)
        detail_url = f"{API}/articles/{article_id}"
        detail, detail_raw = get_json(detail_url)
        license_info = detail.get("license") or {}
        files = []
        for file_info in detail.get("files") or []:
            files.append({
                "id": file_info.get("id"),
                "name": file_info.get("name"),
                "size": file_info.get("size"),
                "computed_md5": file_info.get("computed_md5"),
                "supplied_md5": file_info.get("md5"),
                "download_url_present": bool(file_info.get("download_url")),
                "download_url": file_info.get("download_url"),
            })
        records.append({
            "article_id": article_id,
            "title": detail.get("title"),
            "doi": detail.get("doi"),
            "version": detail.get("version"),
            "published_date": detail.get("published_date"),
            "modified_date": detail.get("modified_date"),
            "license": {
                "value": license_info.get("value"),
                "name": license_info.get("name"),
                "url": license_info.get("url"),
            },
            "license_gate": "metadata_present_review_required" if license_info.get("value") and license_info.get("url") else "blocked_missing_item_level_license",
            "files": files,
            "metadata_endpoint": detail_url,
            "metadata_sha256": sha256(detail_raw),
        })

    report = {
        "audit": "wyscout_figshare_metadata_qualification",
        "stage": "metadata_only_no_dataset_downloads",
        "collection_id": COLLECTION_ID,
        "collection_title": collection.get("title"),
        "collection_url": f"https://figshare.com/collections/{COLLECTION_ID}",
        "api_collection_endpoint": collection_url,
        "api_articles_endpoint": articles_url,
        "retrieved_at_utc": started,
        "collection_metadata_sha256": sha256(collection_raw),
        "collection_articles_response_sha256": sha256(articles_raw),
        "article_count_returned": len(articles),
        "article_count_detailed": len(records),
        "articles": records,
        "decision": "held_pending_human_review",
        "limitations": [
            "No dataset file bytes were downloaded.",
            "Licence metadata presence is not a legal determination; each item licence and attribution terms require human review.",
            "The endpoint response is recorded as returned; pagination must be reviewed if the collection exceeds the page size.",
            "File checksums are provider metadata only and have not been independently recomputed.",
            "No schema, event-count, match-score, or independent-source reconciliation has been performed.",
        ],
    }
    raw_report = json.dumps(report, indent=2, sort_keys=True).encode()
    (OUT / "figshare_metadata_audit.json").write_bytes(raw_report)
    lines = [
        "# Wyscout / Figshare metadata qualification",
        "",
        f"- Collection: {report['collection_title']} (ID {COLLECTION_ID})",
        f"- Retrieved: {started}",
        f"- Articles returned / detailed: {len(articles)} / {len(records)}",
        "- Stage: metadata only; no dataset files downloaded.",
        "- Decision: **HELD — human review required**.",
        "",
        "## Item inventory",
        "",
        "| Article ID | Title | Version | Licence | Files |",
        "|---|---|---:|---|---:|",
    ]
    for item in records:
        title = (item.get("title") or "").replace("|", "\\|")
        licence = item["license"].get("name") or "MISSING"
        lines.append(f"| {item['article_id']} | {title} | {item.get('version')} | {licence} | {len(item['files'])} |")
    lines += ["", "## Required next checks", ""] + [f"- {x}" for x in report["limitations"]]
    (OUT / "figshare_metadata_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "completed_metadata_only", "article_count": len(records), "output": str(OUT)}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AuditBlocked as exc:
        OUT.mkdir(parents=True, exist_ok=True)
        failure = {
            "audit": "wyscout_figshare_metadata_qualification",
            "stage": "metadata_only_no_dataset_downloads",
            "status": "blocked",
            "reason": str(exc),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        (OUT / "figshare_metadata_audit_blocked.json").write_text(json.dumps(failure, indent=2) + "\n", encoding="utf-8")
        print(f"BLOCKED: {exc}", file=sys.stderr)
        sys.exit(2)
