"""Quarantined fixture collection from the independently maintained Voetbal in België site."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from . import source_control

SOURCE_ID = "voetbalinbelgie"
SOURCE_URL = (
    "https://www.voetbalinbelgie.be/en/competities/"
    "2026-2027/nationaal/mannen/eerste-nationale-vv/"
)
SOURCE_TIMEZONE = ZoneInfo("Europe/Brussels")
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
TIMEOUT_SECONDS = 25


class _MatchRowParser(HTMLParser):
    """Extract the publisher's structured match rows without executing page scripts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict] = []
        self.row: dict | None = None
        self.cell: str | None = None
        self.capture: str | None = None
        self.capture_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = set((attributes.get("class") or "").split())
        if tag == "tr" and "match-row" in classes:
            self._finish_row()
            self.row = {
                "source_event_id": None,
                "home_team": None,
                "away_team": None,
                "kickoff_local": None,
                "status": "unknown",
                "score_home": None,
                "score_away": None,
                "date_from_link": None,
                "source_event_path": None,
            }
            self.cell = None
        if self.row is None:
            return
        if tag == "td":
            if "club--home" in classes:
                self.cell = "home_team"
            elif "club--away" in classes:
                self.cell = "away_team"
            elif "result" in classes:
                self.cell = "result"
            else:
                self.cell = None
        if tag == "span":
            if "club-comp-match-club__name" in classes and self.cell in {"home_team", "away_team"}:
                self.capture = self.cell
                self.capture_text = []
            elif "score-home" in classes:
                self.capture = "score_home"
                self.capture_text = []
            elif "score-away" in classes:
                self.capture = "score_away"
                self.capture_text = []
            elif "match-result-pill--time" in classes:
                self.row["status"] = "scheduled"
            elif "match-result-pill--score" in classes:
                self.row["status"] = "completed"
            elif any("forfeit" in item.casefold() for item in classes):
                self.row["status"] = "forfeit"
            elif any("postpon" in item.casefold() for item in classes):
                self.row["status"] = "postponed"
        if tag == "time" and self.cell == "result":
            self.row["kickoff_local"] = attributes.get("datetime")
        if tag == "a":
            href = attributes.get("href") or ""
            match = re.search(r"/wedstrijd/(\d+)/(\d{2}-\d{2}-\d{4})-", href)
            if match:
                self.row["source_event_id"] = match.group(1)
                self.row["source_event_path"] = href
                self.row["date_from_link"] = datetime.strptime(match.group(2), "%d-%m-%Y").date().isoformat()

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.capture_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self.capture and self.row is not None:
            value = " ".join("".join(self.capture_text).split())
            if self.capture in {"score_home", "score_away"}:
                try:
                    self.row[self.capture] = int(value)
                except ValueError:
                    self.row[self.capture] = None
            else:
                self.row[self.capture] = value or None
            self.capture = None
            self.capture_text = []
        if tag == "td":
            self.cell = None
        if tag == "tr":
            self._finish_row()

    def _finish_row(self) -> None:
        if self.row is not None:
            self.rows.append(self.row)
            self.row = None
            self.cell = None
            self.capture = None
            self.capture_text = []


def parse_match_rows(
    html: str,
    *,
    competition_name: str = "First division Voetbal Vlaanderen, Men",
    season: str = "2026/2027",
    source_url: str = SOURCE_URL,
) -> list[dict]:
    """Parse match rows and convert Belgian local kickoff times to UTC."""
    parser = _MatchRowParser()
    parser.feed(html)
    fixtures: list[dict] = []
    seen_ids: set[str] = set()
    for row in parser.rows:
        if not row.get("source_event_id") or not row.get("home_team") or not row.get("away_team"):
            continue
        event_id = str(row["source_event_id"])
        if event_id in seen_ids:
            raise ValueError(f"duplicate Voetbal in België event ID: {event_id}")
        seen_ids.add(event_id)
        kickoff_utc = None
        kickoff_local = row.get("kickoff_local")
        if kickoff_local:
            parsed = datetime.fromisoformat(kickoff_local.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=SOURCE_TIMEZONE)
            kickoff_utc = parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        fixtures.append(
            {
                "source_id": SOURCE_ID,
                "source_event_id": event_id,
                "source_event_url": "https://www.voetbalinbelgie.be" + row["source_event_path"],
                "competition": competition_name,
                "season": season,
                "home_team": row["home_team"],
                "away_team": row["away_team"],
                "kickoff_local": kickoff_local,
                "kickoff_timezone": "Europe/Brussels" if kickoff_local else None,
                "kickoff_utc": kickoff_utc,
                "date_local": row.get("date_from_link"),
                "status": row.get("status", "unknown"),
                "score_home": row.get("score_home"),
                "score_away": row.get("score_away"),
                "source_url": source_url,
            }
        )
    if not fixtures:
        raise ValueError("no valid match rows found on Voetbal in België competition page")
    return fixtures


def collect_schedule(
    output_dir: str | Path,
    *,
    control_path: str | Path | None = None,
    opener: Callable = urlopen,
) -> dict:
    """Collect one Belgian first-team competition into quarantine, never canonical storage."""
    source_control.require_source_operation(
        SOURCE_ID, "quarantine_collection", path=control_path or source_control.CONFIG_PATH
    )
    request = Request(SOURCE_URL, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with opener(request, timeout=TIMEOUT_SECONDS) as response:
        status = getattr(response, "status", response.getcode())
        body = response.read()
        headers = dict(response.headers.items())
    if status != 200:
        raise RuntimeError(f"Voetbal in België schedule request returned HTTP {status}")
    html = body.decode("utf-8-sig", errors="replace")
    fixtures = parse_match_rows(html)
    raw_hash = hashlib.sha256(body).hexdigest()
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    raw_path = output / "voetbalinbelgie_competition_schedule.raw"
    raw_path.write_bytes(body)
    payload = {
        "report_id": "voetbalinbelgie_quarantine_collection",
        "generated_at_utc": now,
        "source_id": SOURCE_ID,
        "source_url": SOURCE_URL,
        "http_status": status,
        "response_headers": headers,
        "raw_file": raw_path.name,
        "raw_sha256": raw_hash,
        "fixture_count": len(fixtures),
        "unique_source_event_ids": len({item["source_event_id"] for item in fixtures}),
        "scheduled_count": sum(item["status"] == "scheduled" for item in fixtures),
        "completed_count": sum(item["status"] == "completed" for item in fixtures),
        "fixtures": fixtures,
        "source_permissions": source_control.source_permission_snapshot(
            SOURCE_ID, path=control_path
        ),
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
        "training_use_authorized": False,
        "storage_boundary": "quarantine_only",
    }
    (output / "fixtures.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {
        "source_id": SOURCE_ID,
        "decision": "QUARANTINE_COLLECTION_CAPTURED",
        "fixture_count": len(fixtures),
        "raw_sha256": raw_hash,
        "output": str(output / "fixtures.json"),
        "source_permissions": source_control.source_permission_snapshot(
            SOURCE_ID, path=control_path
        ),
        "canonical_ingestion": False,
        "prediction_use_authorized": False,
        "training_use_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--control-file", type=Path)
    args = parser.parse_args()
    result = collect_schedule(args.output_dir, control_path=args.control_file)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
