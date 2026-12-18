"""Derive local kickoff clocks from provider UTC observations.

Canonical fixtures store a local clock plus an IANA timezone. Some providers
publish only a UTC instant. This module converts a UTC observation to the
fixture's registered timezone and fills the local clock only when the mapping
is unique, the date agrees and the local clock is unambiguous across DST.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .completion_queue import (
    DEFAULT_TEAM_ALIAS_PATH,
    _load_team_aliases,
    _map_external_observations,
)
from .csv_store import CsvStore
from .field_provenance import (
    AUTHORITY_COMPLETION_EVIDENCE,
    AUTHORITY_LEGACY,
    AUTHORITY_OFFICIAL,
    AUTHORITY_QUALIFIED_PROVIDER,
    PROVISIONAL,
    SUPERSEDED,
    VERIFIED,
    field_value_hash,
    promotion_provenance_row,
)
from .observation_contract import name_key, observations_from_ledger

BACKFILL_VERSION = "kickoff-time-backfill-v1"
_DATE_ONLY_UTC_SOURCES = {"football-data-org"}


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


def _single_provider_date_source(source_id: str) -> bool:
    return source_id == "football-data-org" or source_id.endswith("-official")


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


def _primary_evidence(supporting: list[Mapping[str, str]]) -> Mapping[str, str] | None:
    grounded = [
        entry
        for entry in supporting
        if _clean(entry.get("source_id"))
        and _clean(entry.get("source_url"))
        and _clean(entry.get("retrieved_at_utc"))
    ]
    if not grounded:
        return None
    return min(
        grounded,
        key=lambda entry: (
            0 if _clean(entry.get("source_id")).endswith("-official") else 1,
            _clean(entry.get("source_id")),
            _clean(entry.get("source_url")),
        ),
    )


def _authority_rank(value: object) -> int:
    return {
        AUTHORITY_OFFICIAL: 3,
        AUTHORITY_QUALIFIED_PROVIDER: 2,
        AUTHORITY_COMPLETION_EVIDENCE: 1,
        AUTHORITY_LEGACY: 0,
    }.get(_clean(value), 0)


def _record_backfill_provenance(
    ledger: list[dict[str, str]],
    active: dict[tuple[str, str], dict[str, str]],
    *,
    fixture_id: str,
    field_name: str,
    value: str,
    supporting: list[Mapping[str, str]],
    promotion_prefix: str = "kickoff-backfill",
) -> tuple[list[dict[str, str]], bool]:
    evidence = _primary_evidence(supporting)
    if evidence is None:
        return ledger, False
    source_id = _clean(evidence.get("source_id"))
    source_record_id = _clean(evidence.get("source_record_id"))
    authority_class = (
        AUTHORITY_OFFICIAL
        if source_id.endswith("-official")
        else AUTHORITY_QUALIFIED_PROVIDER
    )
    promotion_id = f"{promotion_prefix}:" + hashlib.sha256(
        f"{fixture_id}|{field_name}|{value}|{source_id}|{source_record_id}".encode("utf-8")
    ).hexdigest()[:16]
    current = active.get((fixture_id, field_name))
    if current is not None and _clean(current.get("field_value_hash")) == field_value_hash(value):
        if _clean(current.get("promotion_id")) == promotion_id:
            return ledger, False
        if _clean(current.get("source_id")) == source_id:
            return ledger, False
        if _authority_rank(current.get("authority_class")) >= _authority_rank(authority_class):
            return ledger, False
    verified_at = max(
        (_clean(entry.get("retrieved_at_utc")) for entry in supporting), default=""
    )
    new_row = promotion_provenance_row(
        fixture_id=fixture_id,
        field_name=field_name,
        value=value,
        source_id=source_id,
        source_url=_clean(evidence.get("source_url")),
        source_record_id=source_record_id,
        evidence_observation_id=_clean(evidence.get("evidence_observation_id")),
        promotion_id=promotion_id,
        authority_class=authority_class,
        verified_at_utc=verified_at,
    )
    if current is not None:
        current["provenance_status"] = SUPERSEDED
        current["valid_to_utc"] = new_row["valid_from_utc"]
        current["record_hash"] = ""
    ledger.append(new_row)
    active[(fixture_id, field_name)] = new_row
    return ledger, True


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
    provenance = [dict(row) for row in store.read("fixture_field_provenance")]
    active_provenance = {
        (_clean(row.get("fixture_id")), _clean(row.get("field_name"))): row
        for row in provenance
        if _clean(row.get("provenance_status")) in {VERIFIED, PROVISIONAL}
        and not _clean(row.get("valid_to_utc"))
    }
    provenance_changed = False
    filled_fixture_ids: set[str] = set()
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
            "skipped_date_only_utc": 0,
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
            "local_corrected": 0,
            "provenance_rows_written": 0,
            "provenance_backfilled_existing": 0,
            "provenance_skipped_existing_no_match": 0,
            "provenance_skipped_existing_conflict": 0,
            "provenance_skipped_missing_evidence": 0,
        },
        "filled": [],
        "date_corrections": [],
        "skipped": [],
    }

    for fixture in fixtures:
        previous_local = _clean(fixture.get("kickoff_time_local"))
        has_local = bool(previous_local)
        if not has_local:
            report["summary"]["missing_local"] += 1
        timezone_name = _clean(fixture.get("kickoff_timezone"))
        if not timezone_name:
            if not has_local:
                _skip(report, fixture, "skipped_missing_timezone")
            continue
        try:
            zone = ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError):
            if not has_local:
                _skip(report, fixture, "skipped_invalid_timezone")
            continue
        fixture_date = _clean(fixture.get("kickoff_date"))[:10]
        try:
            date.fromisoformat(fixture_date)
        except ValueError:
            if not has_local:
                _skip(report, fixture, "skipped_date_mismatch")
            continue

        entries = by_fixture.get(_clean(fixture.get("fixture_id")), [])
        parsed: dict[datetime, list[dict[str, str]]] = defaultdict(list)
        date_only = False
        for entry in entries:
            instant = _utc(entry.get("observed_value"))
            if instant is None:
                continue
            if (
                _clean(entry.get("source_id")) in _DATE_ONLY_UTC_SOURCES
                and instant.time() == time(0, 0)
            ):
                date_only = True
                continue
            parsed[instant].append(entry)
        if not parsed:
            if not has_local:
                _skip(
                    report,
                    fixture,
                    "skipped_date_only_utc" if date_only else "skipped_no_utc",
                )
            continue
        if len(parsed) > 1:
            if not has_local:
                _skip(report, fixture, "skipped_conflicting_utc")
            continue

        instant, supporting = next(iter(parsed.items()))
        local = instant.astimezone(zone)
        corrected_from = ""
        basis = ""
        date_corrected_here = False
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
                and all(_single_provider_date_source(source) for source in sources)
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
            date_corrected_here = True
            corrected_from = fixture_date
            fixture_date = local.date().isoformat()
            fixture["kickoff_date"] = fixture_date
            fixture["record_hash"] = ""
            if _primary_evidence(supporting) is None:
                report["summary"]["provenance_skipped_missing_evidence"] += 1
            else:
                before = len(provenance)
                provenance, changed = _record_backfill_provenance(
                    provenance,
                    active_provenance,
                    fixture_id=_clean(fixture.get("fixture_id")),
                    field_name="kickoff_date",
                    value=fixture_date,
                    supporting=supporting,
                )
                provenance_changed = provenance_changed or changed
                report["summary"]["provenance_rows_written"] += max(
                    0, len(provenance) - before
                )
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
        if has_local and not date_corrected_here:
            continue
        if has_local:
            value = local.strftime("%H:%M")
            if value == previous_local:
                continue
            existing_provenance = active_provenance.get(
                (_clean(fixture.get("fixture_id")), "kickoff_time_local")
            )
            if (
                existing_provenance
                and _clean(existing_provenance.get("provenance_status")) == VERIFIED
            ):
                existing_rank = _authority_rank(
                    existing_provenance.get("authority_class")
                )
                new_rank = _authority_rank(
                    AUTHORITY_OFFICIAL
                    if any(_single_provider_date_source(source) for source in sources)
                    else AUTHORITY_QUALIFIED_PROVIDER
                )
                if existing_rank >= new_rank:
                    continue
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
        filled_fixture_ids.add(_clean(fixture.get("fixture_id")))
        fixture["kickoff_time_local"] = value
        fixture["record_hash"] = ""
        evidence = _primary_evidence(supporting)
        if evidence is None:
            report["summary"]["provenance_skipped_missing_evidence"] += 1
        else:
            before = len(provenance)
            provenance, changed = _record_backfill_provenance(
                provenance,
                active_provenance,
                fixture_id=_clean(fixture.get("fixture_id")),
                field_name="kickoff_time_local",
                value=value,
                supporting=supporting,
            )
            provenance_changed = provenance_changed or changed
            report["summary"]["provenance_rows_written"] += max(
                0, len(provenance) - before
            )
        fixture_id = _clean(fixture.get("fixture_id"))
        if (
            fixture_date == local.date().isoformat()
            and (fixture_id, "kickoff_date") not in active_provenance
        ):
            before = len(provenance)
            provenance, changed = _record_backfill_provenance(
                provenance,
                active_provenance,
                fixture_id=fixture_id,
                field_name="kickoff_date",
                value=fixture_date,
                supporting=supporting,
            )
            provenance_changed = provenance_changed or changed
            report["summary"]["provenance_rows_written"] += max(
                0, len(provenance) - before
            )
        if previous_local and value != previous_local:
            report["summary"]["local_corrected"] += 1
        report["summary"]["filled"] += 1
        report["filled"].append(
            {
                "fixture_id": _clean(fixture.get("fixture_id")),
                "competition_id": _clean(fixture.get("competition_id")),
                "kickoff_date": fixture_date,
                "kickoff_utc": instant.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "kickoff_time_local": value,
                "previous_kickoff_time_local": previous_local,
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
                "provenance_source_id": _clean((evidence or {}).get("source_id")),
                "provenance_observation_id": _clean(
                    (evidence or {}).get("evidence_observation_id")
                ),
            }
        )

    # Existing clocks may predate provenance recording. Attach lineage only
    # when one grounded UTC instant reproduces the stored local clock.
    for fixture in fixtures:
        local_value = _clean(fixture.get("kickoff_time_local"))
        if not local_value:
            continue
        fixture_id = _clean(fixture.get("fixture_id"))
        if fixture_id in filled_fixture_ids:
            continue
        if (fixture_id, "kickoff_time_local") in active_provenance:
            continue
        zone_name = _clean(fixture.get("kickoff_timezone"))
        try:
            zone = ZoneInfo(zone_name)
        except (ZoneInfoNotFoundError, ValueError):
            report["summary"]["provenance_skipped_existing_no_match"] += 1
            continue
        entries = by_fixture.get(fixture_id, [])
        parsed: dict[datetime, list[dict[str, str]]] = defaultdict(list)
        for entry in entries:
            instant = _utc(entry.get("observed_value"))
            if instant is None:
                continue
            if (
                _clean(entry.get("source_id")) in _DATE_ONLY_UTC_SOURCES
                and instant.time() == time(0, 0)
            ):
                continue
            parsed[instant].append(entry)
        if not parsed:
            report["summary"]["provenance_skipped_existing_no_match"] += 1
            continue
        if len(parsed) > 1:
            report["summary"]["provenance_skipped_existing_conflict"] += 1
            continue
        instant, supporting = next(iter(parsed.items()))
        local = instant.astimezone(zone)
        if local.strftime("%H:%M") != local_value:
            report["summary"]["provenance_skipped_existing_conflict"] += 1
            continue
        if _primary_evidence(supporting) is None:
            report["summary"]["provenance_skipped_missing_evidence"] += 1
            continue
        before = len(provenance)
        provenance, changed = _record_backfill_provenance(
            provenance,
            active_provenance,
            fixture_id=fixture_id,
            field_name="kickoff_time_local",
            value=local_value,
            supporting=supporting,
        )
        if changed:
            provenance_changed = True
            report["summary"]["provenance_backfilled_existing"] += 1
        report["summary"]["provenance_rows_written"] += max(0, len(provenance) - before)
        if (
            _clean(fixture.get("kickoff_date")) == local.date().isoformat()
            and (fixture_id, "kickoff_date") not in active_provenance
        ):
            before = len(provenance)
            provenance, changed = _record_backfill_provenance(
                provenance,
                active_provenance,
                fixture_id=fixture_id,
                field_name="kickoff_date",
                value=_clean(fixture.get("kickoff_date")),
                supporting=supporting,
            )
            if changed:
                provenance_changed = True
            report["summary"]["provenance_rows_written"] += max(
                0, len(provenance) - before
            )

    if (
        report["summary"]["filled"]
        or report["summary"]["date_corrected"]
        or report["summary"]["provenance_backfilled_existing"]
    ) and not dry_run:
        datasets: dict[str, Any] = {"fixtures": fixtures}
        if provenance_changed:
            datasets["fixture_field_provenance"] = provenance
        store.write_many_atomic(datasets)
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
