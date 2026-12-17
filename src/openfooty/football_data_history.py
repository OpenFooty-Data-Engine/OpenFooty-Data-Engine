"""Fetch recent football-data.org history for kickoff-clock completion.

The daily qualification artifact covers only a seven-day window. This module
requests older completed matches in bounded windows so canonical fixtures with
missing local clocks can be filled from a grounded provider.
"""

from __future__ import annotations

import json
import os
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

USER_AGENT = (
    "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
)
COMPETITION_CODES = "BL1,CL,DED,ELC,FL1,PD,PL,PPL,SA"
WINDOW_DAYS = 8
REQUEST_GAP_SECONDS = 6.1
HISTORY_VERSION = "football-data-history-v1"


def _bounded_windows(start: date, end: date) -> list[tuple[date, date]]:
    windows = []
    cursor = start
    while cursor <= end:
        window_end = min(cursor + timedelta(days=WINDOW_DAYS - 1), end)
        windows.append((cursor, window_end))
        cursor = window_end + timedelta(days=1)
    return windows


def date_windows(days: int, *, today: date | None = None) -> list[tuple[date, date]]:
    end = today or date.today()
    return _bounded_windows(end - timedelta(days=days), end)


def future_date_windows(
    days_ahead: int, *, today: date | None = None
) -> list[tuple[date, date]]:
    start = today or date.today()
    return _bounded_windows(start, start + timedelta(days=days_ahead))


def _request(
    opener: Callable[..., Any],
    token: str,
    start: date,
    end: date,
) -> dict[str, Any]:
    url = "https://api.football-data.org/v4/matches?" + urlencode(
        {
            "competitions": COMPETITION_CODES,
            "dateFrom": start.isoformat(),
            "dateTo": end.isoformat(),
            "limit": 500,
        }
    )
    request = Request(url, headers={"X-Auth-Token": token, "User-Agent": USER_AGENT})
    with opener(request, timeout=30) as response:
        return json.load(response)


def fetch_football_data_history(
    output_dir: str | Path,
    *,
    days: int = 60,
    days_ahead: int = 0,
    today: date | None = None,
    token: str | None = None,
    opener: Callable[..., Any] = urlopen,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    token = (token if token is not None else os.environ.get("FOOTBALL_DATA_API_TOKEN", "")).strip()
    report: dict[str, Any] = {
        "history_version": HISTORY_VERSION,
        "days": days,
        "days_ahead": days_ahead,
        "status": "FETCHED",
        "windows": 0,
        "future_windows": 0,
        "requests": 0,
        "matches": 0,
        "future_matches": 0,
        "errors": [],
        "files": [],
    }
    if not token:
        report["status"] = "SKIPPED_SECRET_MISSING"
        return report

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    past_windows = date_windows(days, today=today)
    windows = [*past_windows]
    if days_ahead:
        windows.extend(future_date_windows(days_ahead, today=today))
    for index, (start, end) in enumerate(windows):
        if index:
            sleep(REQUEST_GAP_SECONDS)
        try:
            payload = _request(opener, token, start, end)
        except Exception as error:  # noqa: BLE001 - report per-window provider failures
            report["errors"].append(
                {
                    "date_from": start.isoformat(),
                    "date_to": end.isoformat(),
                    "error": type(error).__name__,
                }
            )
            continue
        report["requests"] += 1
        matches = payload.get("matches") if isinstance(payload, dict) else None
        if not isinstance(matches, list):
            continue
        path = directory / f"football_data_matches_history_{start.isoformat()}.raw"
        path.write_text(
            json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        report["windows"] += 1
        report["matches"] += len(matches)
        if index >= len(past_windows):
            report["future_windows"] += 1
            report["future_matches"] += len(matches)
        report["files"].append(str(path))
    if not report["windows"]:
        report["status"] = "NO_WINDOWS_FETCHED"
    return report
