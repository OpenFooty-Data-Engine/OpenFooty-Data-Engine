"""Discover public xGTables historical and current-season data indexes."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, build_opener

from openfooty.source_control import SourceControlError, require_source_operation, source_status

SOURCE_ID = "xgtables-public-data"
BASE_URL = "https://www.xgtables.io"
USER_AGENT = "OpenFooty-Data-Engine-private-research/1.0"

PAGES = (
    {"id": "understat_data", "url": f"{BASE_URL}/understat-data/", "kind": "html"},
    {"id": "history_index", "url": f"{BASE_URL}/history/index.json", "kind": "json"},
    {"id": "data_index", "url": f"{BASE_URL}/data/", "kind": "html"},
    {"id": "sources", "url": f"{BASE_URL}/sources/", "kind": "html"},
)

HISTORICAL_LEAGUES = {
    "epl": "Premier League",
    "la-liga": "La Liga",
    "serie-a": "Serie A",
    "bundesliga": "Bundesliga",
    "ligue-1": "Ligue 1",
}
EXPECTED_HISTORICAL_FILES = (
    "fixtures.csv",
    "standings.csv",
    "players.csv",
    "shots.csv",
    "appearances.csv",
)


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.text_parts: list[str] = []
        self._active_href: str | None = None
        self._active_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() == "a":
            values = dict(attrs)
            self._active_href = values.get("href")
            self._active_text = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.text_parts.append(data.strip())
        if self._active_href is not None and data.strip():
            self._active_text.append(data.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.casefold() == "a" and self._active_href is not None:
            self.links.append(
                {
                    "href": self._active_href,
                    "text": " ".join(self._active_text).strip(),
                }
            )
            self._active_href = None
            self._active_text = []


def _file_record(value: str) -> dict[str, str] | None:
    candidate = value.strip()
    if not candidate:
        return None
    absolute = urljoin(f"{BASE_URL}/", candidate)
    path = urlparse(absolute).path
    match = re.search(r"(?:^|/)history/([^/]+)/(\d{4})/([^/]+)$", path)
    if not match:
        return None
    league_slug, start_year, filename = match.groups()
    if not filename.casefold().endswith((".csv", ".zip", ".json")):
        return None
    return {
        "league_slug": league_slug,
        "start_year": start_year,
        "filename": filename,
        "url": absolute,
    }


def _walk_index_files(value: Any, path: tuple[str, ...] = ()):
    if isinstance(value, dict):
        for key, item in value.items():
            next_path = path + (str(key),)
            if isinstance(item, str):
                direct = _file_record(item)
                if direct:
                    yield direct
                    continue
                if item.casefold().endswith((".csv", ".zip", ".json")):
                    joined = "/".join(next_path + (item,))
                    league_slug = next(
                        (
                            slug for slug in HISTORICAL_LEAGUES
                            if re.search(
                                rf"(?:^|[/_-]){re.escape(slug)}(?:$|[/_-])",
                                joined,
                            )
                        ),
                        None,
                    )
                    year_match = re.search(r"(?<!\\d)(20\\d{2})(?!\\d)", joined)
                    if league_slug and year_match:
                        filename = Path(item).name
                        yield {
                            "league_slug": league_slug,
                            "start_year": year_match.group(1),
                            "filename": filename,
                            "url": f"{BASE_URL}/history/{league_slug}/{year_match.group(1)}/{filename}",
                        }
            else:
                yield from _walk_index_files(item, next_path)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_index_files(item, path)
    elif isinstance(value, str):
        direct = _file_record(value)
        if direct:
            yield direct
        elif value.casefold().endswith((".csv", ".zip", ".json")):
            joined = "/".join(path + (value,))
            league_slug = next(
                (
                    slug for slug in HISTORICAL_LEAGUES
                    if re.search(rf"(?:^|[/_-]){re.escape(slug)}(?:$|[/_-])", joined)
                ),
                None,
            )
            year_match = re.search(r"(?<!\\d)(20\\d{2})(?!\\d)", joined)
            if league_slug and year_match:
                filename = Path(value).name
                yield {
                    "league_slug": league_slug,
                    "start_year": year_match.group(1),
                    "filename": filename,
                    "url": f"{BASE_URL}/history/{league_slug}/{year_match.group(1)}/{filename}",
                }


def _parse_page(body: bytes) -> tuple[list[dict[str, str]], str]:
    parser = _PageParser()
    parser.feed(body.decode("utf-8", errors="replace"))
    return parser.links, " ".join(parser.text_parts)


def _selected_headers(headers: dict[str, str]) -> dict[str, str]:
    wanted = {"content-type", "etag", "last-modified", "date", "content-length"}
    return {key: value for key, value in headers.items() if key.casefold() in wanted}


def discover(
    output_dir: str | Path,
    *,
    run_id: str | None = None,
    now: datetime | None = None,
    opener: Any | None = None,
    sleep_fn: Any = time.sleep,
    delay_seconds: int = 2,
    source_controls_path: str | Path | None = None,
    pages: tuple[dict[str, str], ...] = PAGES,
) -> dict[str, Any]:
    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    retrieved = now or datetime.now(timezone.utc)
    if retrieved.tzinfo is None:
        retrieved = retrieved.replace(tzinfo=timezone.utc)
    retrieved = retrieved.astimezone(timezone.utc)

    try:
        switch_state = source_status(SOURCE_ID, path=source_controls_path)
        require_source_operation(SOURCE_ID, "discovery", path=source_controls_path)
    except SourceControlError as error:
        return {
            "schema_version": 1,
            "report_type": "xgtables_source_discovery",
            "retrieved_at_utc": retrieved.isoformat(),
            "run_id": run_id,
            "source_switch": {"enabled": False, "status": error.status, "message": str(error)},
            "source": {"source_id": SOURCE_ID, "request_count": 0, "requests_attempted": 0, "requests_succeeded": 0, "retry_count": 0, "api_key_used": False},
            "responses": {},
            "historical_archive": {
                "index_status": "NOT_FETCHED",
                "index_sha256": None,
                "index_top_level_type": None,
                "index_top_level_keys": [],
                "historical_file_path_count": 0,
                "historical_file_types": [],
                "files_by_league_2025_26": {name: [] for name in HISTORICAL_LEAGUES.values()},
                "target_2025_26_files": [],
                "missing_expected_files": {name: list(EXPECTED_HISTORICAL_FILES) for name in HISTORICAL_LEAGUES.values()},
                "five_file_sets_complete": False,
                "publisher_claims": {},
                "known_gaps_reported_by_publisher": [],
                "historical_index_url": f"{BASE_URL}/history/index.json",
            },
            "current_season": {
                "data_index_status": None,
                "current_data_pages": [],
                "current_download_links": [],
                "current_json_directory_url": None,
                "data_dictionary_url": None,
                "source_claims": {},
                "data_index_text_contains_fixtures_results_scheduled": False,
            },
            "qualification": {"status": error.status, "data_downloaded": False, "canonical_ingestion": False, "training_enabled": False, "prediction_enabled": False, "reason": "Source switch/preflight prevented network retrieval; no request was sent."},
        }

    if opener is None:
        opener = build_opener()

    response_meta: dict[str, Any] = {}
    parsed_pages: dict[str, dict[str, Any]] = {}
    request_attempts = 0
    request_successes = 0
    errors: list[dict[str, Any]] = []
    stop_reason = None
    index_data: Any = None

    for position, page in enumerate(pages):
        request_attempts += 1
        request_time = datetime.now(timezone.utc).isoformat()
        request = Request(
            page["url"],
            headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/html,*/*"},
        )
        status: int | None = None
        headers: dict[str, str] = {}
        body = b""
        final_url = page["url"]
        network_error = None

        try:
            with opener.open(request, timeout=30) as response:
                status = getattr(response, "status", response.getcode())
                headers = dict(response.headers.items())
                body = response.read()
                final_url = response.geturl()
        except HTTPError as error:
            status = error.code
            headers = dict(error.headers.items()) if error.headers else {}
            body = error.read()
            final_url = error.geturl()
        except (URLError, TimeoutError, OSError) as error:
            network_error = str(error)

        suffix = ".json" if page["kind"] == "json" else ".html"
        raw_path = raw_dir / f"{page['id']}{suffix}"
        headers_path = raw_dir / f"{page['id']}.headers.json"
        raw_path.write_bytes(body)
        headers_path.write_text(
            json.dumps(
                {
                    "requested_url": page["url"],
                    "final_url": final_url,
                    "http_status": status,
                    "headers": headers,
                    "retrieved_at_utc": request_time,
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        response_meta[page["id"]] = {
            "requested_url": page["url"],
            "final_url": final_url,
            "http_status": status,
            "size_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "headers": _selected_headers(headers),
            "raw_file": raw_path.name,
            "headers_file": headers_path.name,
            "retrieved_at_utc": request_time,
        }

        if network_error:
            errors.append({"page": page["id"], "type": "NETWORK_ERROR", "message": network_error})
            stop_reason = "NETWORK_ERROR"
            break
        if status != 200:
            error_type = (
                "ACCESS_RESTRICTED" if status in (401, 403) else
                "RATE_LIMITED" if status == 429 else
                "UPSTREAM_ERROR" if status is not None and status >= 500 else
                "HTTP_ERROR"
            )
            errors.append({"page": page["id"], "type": error_type, "http_status": status})
            if status in (401, 403, 429) or (status is not None and status >= 500):
                stop_reason = error_type
                break
            if position < len(pages) - 1:
                sleep_fn(delay_seconds)
            continue

        request_successes += 1
        if page["kind"] == "json":
            try:
                index_data = json.loads(body.decode("utf-8"))
                parsed_pages[page["id"]] = {"kind": "json", "top_level_type": type(index_data).__name__}
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                errors.append({"page": page["id"], "type": "INVALID_JSON", "message": str(error)})
                stop_reason = "INVALID_JSON"
                break
        else:
            links, text = _parse_page(body)
            parsed_pages[page["id"]] = {"kind": "html", "links": links, "text": text}
        if position < len(pages) - 1:
            sleep_fn(delay_seconds)

    historical_file_records: list[dict[str, str]] = []
    if index_data is not None:
        seen_urls: set[str] = set()
        for record in _walk_index_files(index_data):
            if record["url"] not in seen_urls:
                historical_file_records.append(record)
                seen_urls.add(record["url"])

    target_files = [
        record
        for record in historical_file_records
        if record["league_slug"] in HISTORICAL_LEAGUES and record["start_year"] == "2025"
    ]
    files_by_league: dict[str, list[str]] = {}
    for slug, league_name in HISTORICAL_LEAGUES.items():
        files_by_league[league_name] = sorted(
            record["filename"] for record in target_files if record["league_slug"] == slug
        )
    missing_expected = {
        league_name: sorted(set(EXPECTED_HISTORICAL_FILES) - set(files_by_league[league_name]))
        for league_name in HISTORICAL_LEAGUES.values()
    }
    coverage_complete = all(not missing for missing in missing_expected.values())

    all_links: dict[str, list[dict[str, str]]] = {}
    current_pages: dict[str, str] = {}
    current_download_links: list[dict[str, str]] = []
    data_dictionary_url = None
    current_json_directory_url = None
    for page_id, parsed in parsed_pages.items():
        if parsed["kind"] != "html":
            continue
        normalized_links = [
            {
                "url": urljoin(response_meta[page_id]["final_url"], link["href"]),
                "text": link["text"],
            }
            for link in parsed["links"]
            if link.get("href")
        ]
        all_links[page_id] = normalized_links
        for link in normalized_links:
            path = urlparse(link["url"]).path
            match = re.search(r"/data/([^/]+)/2026/?$", path)
            if match:
                current_pages[match.group(1)] = link["url"]
            if path.casefold().endswith((".csv", ".json", ".zip")):
                current_download_links.append(link)
            if "data dictionary" in link["text"].casefold():
                data_dictionary_url = link["url"]
            if "current season json directory" in link["text"].casefold():
                current_json_directory_url = link["url"]

    understat_text = parsed_pages.get("understat_data", {}).get("text", "")
    source_text = parsed_pages.get("sources", {}).get("text", "")
    data_text = parsed_pages.get("data_index", {}).get("text", "")

    index_type = type(index_data).__name__ if index_data is not None else None
    index_keys = sorted(index_data.keys()) if isinstance(index_data, dict) else []
    index_file_types = sorted({Path(record["filename"]).suffix for record in historical_file_records})
    historical_claims = {
        "league_seasons": 45 if "45 seasons" in understat_text else None,
        "matches": 16111 if "16,111 matches" in understat_text else None,
        "shot_maps": 16110 if "16,110 shot maps" in understat_text else None,
        "shots": 405363 if "405,363 shots" in understat_text else None,
        "source_model": "Understat" if "from Understat" in understat_text else None,
    }
    current_source_claims = {
        "xg_source": "Sportmonks" if "xG figure is a Sportmonks total" in source_text else None,
        "shot_location_source": "FotMob; Opta upstream" if "Shot locations from FotMob" in source_text else None,
        "odds_source": "SteamWatch (excluded)" if "Match odds from SteamWatch" in source_text else None,
        "historical_model_differs_from_current": "different xG model" in source_text or "Different model" in understat_text,
        "last_dataset_update_text": (
            source_text[source_text.find("Last dataset update"):source_text.find("Last dataset update") + 80]
            if "Last dataset update" in source_text else None
        ),
    }

    complete = (
        request_successes == len(pages)
        and index_data is not None
        and "understat_data" in parsed_pages
        and "data_index" in parsed_pages
        and "sources" in parsed_pages
    )
    qualification_status = "DISCOVERY_COMPLETE" if complete else "PARTIAL"

    return {
        "schema_version": 1,
        "report_type": "xgtables_source_discovery",
        "retrieved_at_utc": retrieved.isoformat(),
        "run_id": run_id,
        "source_switch": {
            "enabled": switch_state["enabled"],
            "global_enabled": switch_state["global_enabled"],
            "status": switch_state["status"],
        },
        "source": {
            "source_id": SOURCE_ID,
            "publisher": "xGTables",
            "base_url": BASE_URL,
            "api_key_used": False,
            "account_required": False,
            "historical_archive_download_limit_claim": "No download limit stated by publisher",
            "historical_attribution": "Credit Understat as the source of historical figures.",
            "license": "Not explicitly stated in the retrieved documentation; private research only pending rights review.",
            "requests_attempted": request_attempts,
            "requests_succeeded": request_successes,
            "retry_count": 0,
            "stop_reason": stop_reason,
            "public_access_evidence": [page["url"] for page in pages],
        },
        "responses": response_meta,
        "historical_archive": {
            "index_status": response_meta.get("history_index", {}).get("http_status"),
            "index_sha256": response_meta.get("history_index", {}).get("sha256"),
            "index_top_level_type": index_type,
            "index_top_level_keys": index_keys,
            "historical_file_path_count": len(historical_file_records),
            "historical_file_types": index_file_types,
            "files_by_league_2025_26": files_by_league,
            "target_2025_26_files": target_files,
            "missing_expected_files": missing_expected,
            "five_file_sets_complete": coverage_complete,
            "publisher_claims": historical_claims,
            "known_gaps_reported_by_publisher": [
                "One missing shot map: Holstein Kiel vs Bochum, Understat match 27930.",
                "Three match totals are flagged as unreliable.",
            ],
            "historical_index_url": f"{BASE_URL}/history/index.json",
        },
        "current_season": {
            "data_index_status": response_meta.get("data_index", {}).get("http_status"),
            "current_data_pages": [
                {"league_slug": slug, "url": url}
                for slug, url in sorted(current_pages.items())
            ],
            "current_download_links": current_download_links,
            "current_json_directory_url": current_json_directory_url,
            "data_dictionary_url": data_dictionary_url,
            "source_claims": current_source_claims,
            "data_index_text_contains_fixtures_results_scheduled": (
                "Fixtures include results and scheduled matches" in data_text
            ),
        },
        "qualification": {
            "status": qualification_status,
            "data_downloaded": False,
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": (
                "This is public source discovery only. No CSV/ZIP data files have been downloaded, hashed or audited. "
                "Historical Understat and current Sportmonks xG models must remain separate; current shot-location "
                "provenance and redistribution terms require review before any feature promotion."
            ),
        },
        "known_limits": [
            "All match and shot counts are publisher claims until the pinned index and downloaded files are independently audited.",
            "The historical Understat xG model differs from the current-season Sportmonks xG model; do not compare them directly.",
            "Current-season xG is Sportmonks-derived; shot locations are from FotMob with Opta upstream.",
            "Current odds are sourced from SteamWatch and are excluded from OpenFooty.",
            "Historical archive documentation requires attribution to Understat; exact redistribution/commercial terms are not stated in the retrieved documentation.",
            "The source is a data provider, not an official competition authority.",
            "No canonical ingestion, model feature promotion, training or prediction is enabled.",
        ],
    }


def render_markdown(report: dict[str, Any]) -> str:
    historical = report["historical_archive"]
    current = report["current_season"]
    lines = [
        "# xGTables source discovery",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Status: **{report['qualification']['status']}**",
        f"- Requests: {report['source']['requests_attempted']} attempted / {report['source']['requests_succeeded']} successful",
        f"- Historical index status: {historical['index_status']}",
        f"- Historical file paths discovered: {historical['historical_file_path_count']}",
        f"- 2025/26 target files: {len(historical['target_2025_26_files'])}",
        f"- Five expected files per target league present: {historical['five_file_sets_complete']}",
        f"- Current-season league pages discovered: {len(current['current_data_pages'])}",
        "",
        "## Historical 2025/26 file inventory",
        "",
        "| Competition | Files discovered | Missing expected files |",
        "|---|---|---|",
    ]
    for league, files in historical["files_by_league_2025_26"].items():
        missing = historical["missing_expected_files"][league]
        lines.append(
            f"| {league} | {', '.join(files) or '—'} | {', '.join(missing) or '—'} |"
        )
    lines.extend(["", "## Current-season data pages", ""])
    for item in current["current_data_pages"]:
        lines.append(f"- {item['league_slug']}: {item['url']}")
    lines.extend(
        [
            "",
            "## Source and model boundaries",
            "",
            f"- Historical publisher claims: {json.dumps(historical['publisher_claims'], ensure_ascii=False)}",
            f"- Current source claims: {json.dumps(current['source_claims'], ensure_ascii=False)}",
            "- Historical Understat xG and current Sportmonks xG are different models; do not compare them directly.",
            "- Current shot locations are attributed to FotMob with Opta upstream. SteamWatch odds are excluded.",
            "- No data files have been downloaded or promoted. This is a discovery report only.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id")
    parser.add_argument("--source-controls")
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    report = discover(
        output,
        run_id=args.run_id,
        source_controls_path=args.source_controls,
    )
    (output / "discovery_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (output / "discovery_report.md").write_text(render_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": report["qualification"]["status"],
                "requests_attempted": report["source"]["requests_attempted"],
                "requests_succeeded": report["source"]["requests_succeeded"],
                "historical_files": report["historical_archive"]["historical_file_path_count"],
                "target_2025_26_files": len(report["historical_archive"]["target_2025_26_files"]),
                "current_pages": len(report["current_season"]["current_data_pages"]),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
