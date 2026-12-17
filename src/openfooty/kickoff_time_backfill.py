"""Derive local kickoff clocks from provider UTC observations.

Canonical fixtures store a local clock plus an IANA timezone. Some providers
publish only a UTC instant. This module converts a UTC observation to the
fixture's registered timezone and fills the local clock only when the mapping
is unique, the date agrees and the local clock is unambiguous across DST.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .completion_queue import (
    DEFAULT_TEAM_ALIAS_PATH,
    _load_team_aliases,
    _map_external_observations,
)
from .csv_store import CsvStore
from .observation_contract import name_key

BACKFILL_VERSION = "kickoff-time-backfill-v1"

_LEDGER_FIELDS = {
    "home_team",
    "away_team",
    "kickoff_date",
    "kickoff_utc",
    "kickoff_time_local",
    "competition_id",
}


def _clean(value: object) -> str:
    return str(value or "").strip()


def _utc(value: object) -> datetime | None:
    text = _clean(value)
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def observations_from_ledger(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Pivot long-form ledger rows into one wide record per source entity."""
    grouped: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    metadata: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        if _clean(row.get("dataset")) != "fixtures":
            continue
        source_id = _clean(row.get("source_id"))
        entity_key = _clean(row.get("entity_key"))
        field_name = _clean(row.get("field_name"))
        if not (source_id and entity_key and field_name in _LEDGER_FIELDS):
            continue
        key = (source_id, entity_key)
        grouped[key][field_name].add(_clean(row.get("observed_value")))
        meta = metadata.setdefault(key, {})
        for name in ("source_url", "retrieved_at_utc"):
            value = _clean(row.get(name))
            if value and name not in meta:
                meta[name] = value
    records = []
    for key, fields in grouped.items():
        wide = {
            name: (next(iter(values)) if len(values) == 1 else "")
            for name, values in fields.items()
        }
        wide["source_id"] = key[0]
        wide["entity_key"] = key[1]
        wide.update(metadata[key])
        records.append(wide)
    return records


def _skip(report: dict[str, Any], fixture: Mapping[str, str], reason: str) -> None:
    report["skipped"].append(
        {
            "fixture_id": _clean(fixture.get("fixture_id")),
            "competition_id": _clean(fixture.get("competition_id")),
            "kickoff_date": _clean(fixture.get("kickoff_date")),
            "kickoff_timezone": _clean(fixture.get("kickoff_timezone")),
            "reason": reason,
        }
    )
    report["summary"][reason] = report["summary"].get(reason, 0) + 1


def _safe_to_correct_date(fixture: Mapping[str, str]) -> bool:
    if _clean(fixture.get("home_score")) or _clean(fixture.get("away_score")):
        return False
    return name_key(fixture.get("status")) in {
        "",
        "scheduled",
        "unknown",
        "not started",
        "notstarted",
        "ns",
    }


def backfill_kickoff_times(
    store: CsvStore,
    *,
    observations: Iterable[Mapping[str, Any]] | None = None,
    aliases_path: str | Path | None = None,
    dry_run: bool = False,
    adjudicate_date_conflicts: bool = False,
    allow_single_provider_date_correction: bool = False,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Fill missing ``kickoff_time_local`` values from unique UTC observations."""
    fixtures = list(store.read("fixtures"))
    ledger_rows = (
        list(observations) if observations is not None else list(store.read("source_observations"))
    )
    wide = observations_from_ledger(ledger_rows)
    aliases = _load_team_aliases(aliases_path or DEFAULT_TEAM_ALIAS_PATH)
    mapped, _, mapping_stats = _map_external_observations(
        store,
        fixtures,
        wide,
        aliases=aliases,
        max_date_shift_days=4 if adjudicate_date_conflicts else 1,
    )

    by_fixture: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in mapped:
        if _clean(row.get("field_name")) == "kickoff_utc":
            by_fixture[_clean(row.get("entity_key"))].append(row)

    report: dict[str, Any] = {
        "backfill_version": BACKFILL_VERSION,
        "generated_at_utc": (
            generated_at_utc or datetime.now(timezone.utc).isoformat(timespec="seconds")
        ).replace("+00:00", "Z"),
        "dry_run": dry_run,
        "mapping": mapping_stats,
        "summary": {
            "fixtures": len(fixtures),
            "missing_local": 0,
            "filled": 0,
            "skipped_no_utc": 0,
            "skipped_conflicting_utc": 0,
            "skipped_missing_timezone": 0,
            "skipped_invalid_timezone": 0,
            "skipped_invalid_utc": 0,
            "skipped_date_mismatch": 0,
            "skipped_ambiguous_local_time": 0,
            "skipped_date_correction_unsafe": 0,
            "skipped_date_correction_insufficient_sources": 0,
            "date_corrected": 0,
            "date_corrected_by_two_sources": 0,
            "date_corrected_by_single_provider": 0,
        },
        "filled": [],
        "date_corrections": [],
        "skipped": [],
    }

    for fixture in fixtures:
        if _clean(fixture.get("kickoff_time_local")):
            continue
        report["summary"]["missing_local"] += 1
        timezone_name = _clean(fixture.get("kickoff_timezone"))
        if not timezone_name:
            _skip(report, fixture, "skipped_missing_timezone")
            continue
        try:
            zone = ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError):
            _skip(report, fixture, "skipped_invalid_timezone")
            continue
        fixture_date = _clean(fixture.get("kickoff_date"))[:10]
        try:
            date.fromisoformat(fixture_date)
        except ValueError:
            _skip(report, fixture, "skipped_date_mismatch")
            continue

        entries = by_fixture.get(_clean(fixture.get("fixture_id")), [])
        parsed: dict[datetime, list[dict[str, str]]] = defaultdict(list)
        for entry in entries:
            instant = _utc(entry.get("observed_value"))
            if instant is None:
                continue
            parsed[instant].append(entry)
        if not parsed:
            _skip(report, fixture, "skipped_no_utc")
            continue
        if len(parsed) > 1:
            _skip(report, fixture, "skipped_conflicting_utc")
            continue

        instant, supporting = next(iter(parsed.items()))
        local = instant.astimezone(zone)
        corrected_from = ""
        basis = ""
        if local.date().isoformat() != fixture_date:
            sources = {_clean(entry.get("source_id")) for entry in supporting} - {""}
            grounded = all(
                _clean(entry.get("source_url")) and _clean(entry.get("retrieved_at_utc"))
                for entry in supporting
            )
            try:
                day_shift = abs((local.date() - date.fromisoformat(fixture_date)).days)
            except ValueError:
                day_shift = 0
            two_sources = len(sources) >= 2 and grounded
            single_provider = (
                allow_single_provider_date_correction
                and len(sources) == 1
                and sources <= {"football-data-org"}
                and grounded
                and 1 <= day_shift <= 4
            )
            if not adjudicate_date_conflicts or not (two_sources or single_provider):
                reason = (
                    "skipped_date_correction_insufficient_sources"
                    if adjudicate_date_conflicts
                    else "skipped_date_mismatch"
                )
                _skip(report, fixture, reason)
                continue
            if not _safe_to_correct_date(fixture):
                _skip(report, fixture, "skipped_date_correction_unsafe")
                continue
            basis = "two_sources" if two_sources else "single_provider"
            corrected_from = fixture_date
            fixture_date = local.date().isoformat()
            fixture["kickoff_date"] = fixture_date
            fixture["record_hash"] = ""
            report["summary"]["date_corrected"] += 1
            report["summary"][f"date_corrected_by_{basis}"] += 1
            report["date_corrections"].append(
                {
                    "fixture_id": _clean(fixture.get("fixture_id")),
                    "competition_id": _clean(fixture.get("competition_id")),
                    "previous_kickoff_date": corrected_from,
                    "kickoff_date": fixture_date,
                    "kickoff_utc": instant.isoformat(timespec="seconds").replace("+00:00", "Z"),
                    "basis": basis,
                    "sources": sorted(sources),
                }
            )
        fold_zero = local.replace(tzinfo=zone, fold=0)
        fold_one = local.replace(tzinfo=zone, fold=1)
        if fold_zero.utcoffset() != fold_one.utcoffset():
            _skip(report, fixture, "skipped_ambiguous_local_time")
            continue
        if fold_zero.astimezone(timezone.utc) != instant:
            _skip(report, fixture, "skipped_invalid_utc")
            continue

        if local.second or local.microsecond:
            _skip(report, fixture, "skipped_invalid_utc")
            continue
        value = local.strftime("%H:%M")
        fixture["kickoff_time_local"] = value
        fixture["record_hash"] = ""
        report["summary"]["filled"] += 1
        report["filled"].append(
            {
                "fixture_id": _clean(fixture.get("fixture_id")),
                "competition_id": _clean(fixture.get("competition_id")),
                "kickoff_date": fixture_date,
                "kickoff_utc": instant.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "kickoff_time_local": value,
                "kickoff_timezone": timezone_name,
                "sources": sorted({_clean(entry.get("source_id")) for entry in supporting} - {""}),
                "source_urls": sorted(
                    {_clean(entry.get("source_url")) for entry in supporting} - {""}
                ),
                "retrieved_at_utc": max(
                    (_clean(entry.get("retrieved_at_utc")) for entry in supporting),
                    default="",
                ),
                "date_corrected": bool(corrected_from),
                "date_correction_basis": basis if corrected_from else "",
                "previous_kickoff_date": corrected_from,
            }
        )

    if report["summary"]["filled"] and not dry_run:
        store.write_many_atomic({"fixtures": fixtures})
    report["summary"]["skipped"] = sum(
        count for key, count in report["summary"].items() if key.startswith("skipped_")
    )
    return report


def write_backfill_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "kickoff_time_backfill_report.json"
    path.write_text(
        json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
