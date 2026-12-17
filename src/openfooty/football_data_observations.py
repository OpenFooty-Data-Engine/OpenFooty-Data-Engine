"""Extract provider-neutral observations from football-data.org raw artifacts.

The free-tier qualification workflow stores raw ``football_data_matches_*.raw``
payloads. This module converts those payloads into the shared observation
contract so the canonical collector can reconcile them without another API
request.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from .free_tier_provider_qualification import normalize_fixture

COMPETITION_MAP = {
    "Premier League": "eng-pl",
    "Championship": "eng-championship",
    "Bundesliga": "de-bundesliga",
    "Ligue 1": "fr-ligue-1",
    "La Liga": "es-laliga",
    "Primera Division": "es-laliga",
    "Serie A": "it-serie-a",
    "Eredivisie": "nl-eredivisie",
    "Primeira Liga": "pt-primeira-liga",
}


def _retrieved_at(artifact_dir: Path) -> str:
    report_path = artifact_dir / "qualification_report.json"
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    return str(report.get("generated_at_utc") or "").strip()


def _source_url(filters: dict[str, Any]) -> str:
    query = urlencode(sorted((str(key), str(value)) for key, value in filters.items() if value))
    return "https://api.football-data.org/v4/matches" + (f"?{query}" if query else "")


def extract_football_data_observations(
    artifact_dir: str | Path,
) -> list[dict[str, Any]]:
    """Return one contract-shaped record per mapped football-data.org match."""
    directory = Path(artifact_dir)
    retrieved_at = _retrieved_at(directory)
    records: list[dict[str, Any]] = []
    for raw_path in sorted(directory.rglob("football_data_matches_*.raw")):
        try:
            payload = json.loads(raw_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        filters = payload.get("filters") if isinstance(payload.get("filters"), dict) else {}
        source_url = _source_url(filters)
        retrieved = retrieved_at or datetime.fromtimestamp(
            raw_path.stat().st_mtime, tz=timezone.utc
        ).isoformat(timespec="seconds").replace("+00:00", "Z")
        for row in payload.get("matches") or []:
            if not isinstance(row, dict):
                continue
            normalized = normalize_fixture("football_data", row)
            competition_id = COMPETITION_MAP.get(normalized.get("competition_name") or "")
            if not (
                competition_id
                and normalized.get("identity_valid")
                and normalized.get("time_valid")
                and normalized.get("kickoff_utc")
            ):
                continue
            records.append(
                {
                    "provider": "football-data-org",
                    "provider_event_id": normalized["provider_event_id"],
                    "competition_id": competition_id,
                    "season_id": f"{competition_id}:2026-27",
                    "home_team": {
                        "name": normalized["home_team"],
                        "id": normalized["home_team_id"],
                    },
                    "away_team": {
                        "name": normalized["away_team"],
                        "id": normalized["away_team_id"],
                    },
                    "kickoff_utc": normalized["kickoff_utc"],
                    "kickoff_date": str(normalized["kickoff_utc"])[:10],
                    "venue": str(row.get("venue") or "").strip(),
                    "source_url": source_url,
                    "retrieved_at_utc": retrieved,
                }
            )
    return records


def write_football_data_observations(
    artifact_dir: str | Path,
    output_path: str | Path,
) -> tuple[Path, int]:
    records = extract_football_data_observations(artifact_dir)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(records, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path, len(records)
