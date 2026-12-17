"""Build a fixture-level queue for unresolved kickoff clocks.

An aggregate count is not actionable. This module turns every unresolved
fixture into a record with its competition, teams, existing evidence, failure
reason and a recovery state. It does not invent or promote a kickoff time.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore

SCHEMA_VERSION = "kickoff-recovery-queue-v1"
MISSING_KICKOFF_CLOCK = "MISSING_KICKOFF_CLOCK"

CONFLICTING_UTC = "CONFLICTING_UTC_EVIDENCE"
DATE_ONLY_UTC = "DATE_ONLY_UTC_EVIDENCE"
DATE_CORRECTION_REQUIRED = "DATE_CORRECTION_REQUIRES_CORROBORATION"
NO_UTC_OBSERVATION = "NO_UTC_OBSERVATION"
DATE_ONLY_EVIDENCE = "DATE_ONLY_EVIDENCE"
LOCAL_TIME_EVIDENCE = "LOCAL_TIME_EVIDENCE"
UNMAPPED_UTC_EVIDENCE = "UNMAPPED_UTC_EVIDENCE"
NOT_IN_BACKFILL = "NOT_IN_BACKFILL"


def _text(value: object) -> str:
    return str(value or "").strip()


def _key(value: object) -> str:
    text = _text(value).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return " ".join(text.split())


def _parse_date(value: object) -> date | None:
    try:
        return date.fromisoformat(_text(value)[:10])
    except ValueError:
        return None


def _read_json(path: str | Path) -> dict[str, Any]:
    file = Path(path)
    if not file.is_file():
        return {}
    try:
        payload = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _observation_index(
    observations: Iterable[Mapping[str, Any]],
) -> dict[tuple[str, str, str], list[Mapping[str, Any]]]:
    index: dict[tuple[str, str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in observations:
        if _text(row.get("dataset")) != "fixtures":
            continue
        parts = _text(row.get("entity_key")).split("|")
        if len(parts) < 4:
            continue
        key = (parts[1][:10], _key(parts[-2]), _key(parts[-1]))
        if key[0] and key[1] and key[2]:
            index[key].append(row)
    return index


def _state_for(
    backfill_reason: str,
    *,
    has_utc: bool,
    has_local: bool,
    has_date: bool,
) -> str:
    if backfill_reason == "skipped_conflicting_utc":
        return CONFLICTING_UTC
    if backfill_reason == "skipped_date_only_utc":
        return DATE_ONLY_UTC
    if backfill_reason == "skipped_date_correction_insufficient_sources":
        return DATE_CORRECTION_REQUIRED
    if has_local:
        return LOCAL_TIME_EVIDENCE
    if has_utc:
        return UNMAPPED_UTC_EVIDENCE
    if has_date:
        return DATE_ONLY_EVIDENCE
    return NO_UTC_OBSERVATION


def build_kickoff_recovery_queue(
    store: CsvStore,
    backfill_report: Mapping[str, Any],
    readiness_report: Mapping[str, Any],
    *,
    observations: Iterable[Mapping[str, Any]] | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    current_date = today or datetime.now(timezone.utc).date()
    fixtures = list(store.read("fixtures"))
    teams = {_text(row.get("team_id")): row for row in store.read("teams")}
    observations = (
        list(observations)
        if observations is not None
        else list(store.read("source_observations"))
    )
    pair_index = _observation_index(observations)

    backfill_skips = {
        _text(row.get("fixture_id")): row
        for row in backfill_report.get("skipped", [])
        if isinstance(row, Mapping) and _text(row.get("fixture_id"))
    }
    readiness_rows = {
        _text(row.get("fixture_id")): row
        for row in readiness_report.get("fixtures", [])
        if isinstance(row, Mapping) and _text(row.get("fixture_id"))
    }
    readiness_missing_ids = {
        fixture_id
        for fixture_id, row in readiness_rows.items()
        if MISSING_KICKOFF_CLOCK
        in {
            _text(row.get("primary_blocker")),
            *(_text(item) for item in row.get("secondary_blockers", []) or []),
        }
    }
    unresolved_ids = readiness_missing_ids | set(backfill_skips)

    upcoming_competitions = {
        _text(row.get("competition_id"))
        for row in fixtures
        if (_parse_date(row.get("kickoff_date")) or date.min) >= current_date
    }

    entries: list[dict[str, Any]] = []
    for fixture in fixtures:
        fixture_id = _text(fixture.get("fixture_id"))
        if fixture_id not in unresolved_ids:
            continue
        home = teams.get(_text(fixture.get("home_team_id")), {})
        away = teams.get(_text(fixture.get("away_team_id")), {})
        home_name = _text(home.get("name"))
        away_name = _text(away.get("name"))
        evidence = pair_index.get(
            (
                _text(fixture.get("kickoff_date"))[:10],
                _key(home_name),
                _key(away_name),
            ),
            [],
        )
        fields = {_text(row.get("field_name")) for row in evidence}
        has_utc = any(
            _text(row.get("field_name")) == "kickoff_utc"
            and _text(row.get("observed_value"))
            for row in evidence
        )
        has_local = any(
            _text(row.get("field_name")) == "kickoff_time_local"
            and _text(row.get("observed_value"))
            for row in evidence
        )
        has_date = any(
            _text(row.get("field_name")) == "kickoff_date"
            and _text(row.get("observed_value"))
            for row in evidence
        )
        skip = backfill_skips.get(fixture_id, {})
        reason = _text(skip.get("reason"))
        state = (
            _state_for(
                reason,
                has_utc=has_utc,
                has_local=has_local,
                has_date=has_date,
            )
            if reason
            else NOT_IN_BACKFILL
        )
        competition_id = _text(fixture.get("competition_id"))
        fixture_date = _parse_date(fixture.get("kickoff_date"))
        priority = (
            "P1"
            if competition_id in upcoming_competitions
            and fixture_date is not None
            and (current_date - fixture_date).days <= 120
            else "P2"
            if competition_id in upcoming_competitions
            else "P3"
        )
        entries.append(
            {
                "fixture_id": fixture_id,
                "competition_id": competition_id,
                "season_id": _text(fixture.get("season_id")),
                "kickoff_date": _text(fixture.get("kickoff_date")),
                "kickoff_time_local": _text(fixture.get("kickoff_time_local")),
                "kickoff_timezone": _text(fixture.get("kickoff_timezone")),
                "status": _text(fixture.get("status")),
                "home_team": home_name,
                "away_team": away_name,
                "backfill_reason": reason,
                "recovery_state": state,
                "readiness_primary_blocker": _text(
                    readiness_rows.get(fixture_id, {}).get("primary_blocker")
                ),
                "readiness_secondary_blockers": sorted(
                    _text(item)
                    for item in readiness_rows.get(fixture_id, {}).get(
                        "secondary_blockers", []
                    )
                    or []
                ),
                "evidence_records": len(evidence),
                "evidence_sources": sorted(
                    {_text(row.get("source_id")) for row in evidence} - {""}
                ),
                "evidence_fields": sorted(fields),
                "has_utc_evidence": has_utc,
                "has_local_time_evidence": has_local,
                "has_date_evidence": has_date,
                "priority": priority,
            }
        )

    entries.sort(
        key=lambda row: (
            row["priority"],
            row["competition_id"],
            row["kickoff_date"],
            row["fixture_id"],
        )
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": {
            "unresolved_fixtures": len(entries),
            "backfill_skips": len(backfill_skips),
            "readiness_primary_missing_clock": sum(
                _text(row.get("primary_blocker")) == MISSING_KICKOFF_CLOCK
                for row in readiness_rows.values()
            ),
            "readiness_any_missing_clock": len(readiness_missing_ids),
            "by_state": dict(sorted(Counter(row["recovery_state"] for row in entries).items())),
            "by_priority": dict(sorted(Counter(row["priority"] for row in entries).items())),
            "by_competition": dict(
                sorted(Counter(row["competition_id"] for row in entries).items())
            ),
            "with_any_evidence": sum(row["evidence_records"] > 0 for row in entries),
            "with_local_time_evidence": sum(
                row["recovery_state"] == LOCAL_TIME_EVIDENCE for row in entries
            ),
            "with_unmapped_utc_evidence": sum(
                row["recovery_state"] == UNMAPPED_UTC_EVIDENCE for row in entries
            ),
        },
        "fixtures": entries,
    }


def write_kickoff_recovery_queue(
    report: Mapping[str, Any], output_dir: str | Path
) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "kickoff_recovery_queue.json"
    path.write_text(
        json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
