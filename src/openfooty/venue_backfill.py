"""Fill missing canonical venues from unique grounded official observations."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .completion_queue import (
    DEFAULT_TEAM_ALIAS_PATH,
    _load_team_aliases,
    _map_external_observations,
)
from .csv_store import CsvStore
from .field_provenance import PROVISIONAL, VERIFIED
from .kickoff_time_backfill import (
    _clean,
    _primary_evidence,
    _record_backfill_provenance,
)
from .observation_contract import observations_from_ledger

VENUE_BACKFILL_VERSION = "venue-backfill-v1"
_PLACEHOLDER_VALUES = {"", "-", "n/a", "na", "none", "tbd", "tba", "unknown"}


def _is_grounded(entry: Mapping[str, Any]) -> bool:
    return bool(
        _clean(entry.get("source_id"))
        and _clean(entry.get("source_url"))
        and _clean(entry.get("retrieved_at_utc"))
    )


def backfill_official_venues(
    store: CsvStore,
    *,
    observations: Iterable[Mapping[str, Any]] | None = None,
    aliases_path: str | Path | None = None,
    dry_run: bool = False,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Fill an empty venue only when official sources agree on one value."""
    fixtures = list(store.read("fixtures"))
    provenance = [dict(row) for row in store.read("fixture_field_provenance")]
    active_provenance = {
        (_clean(row.get("fixture_id")), _clean(row.get("field_name"))): row
        for row in provenance
        if _clean(row.get("provenance_status")) in {VERIFIED, PROVISIONAL}
        and not _clean(row.get("valid_to_utc"))
    }
    provenance_changed = False
    ledger_rows = (
        list(observations)
        if observations is not None
        else list(store.read("source_observations"))
    )
    wide = observations_from_ledger(ledger_rows)
    aliases = _load_team_aliases(aliases_path or DEFAULT_TEAM_ALIAS_PATH)
    mapped, _, mapping_stats = _map_external_observations(
        store,
        fixtures,
        wide,
        aliases=aliases,
        max_date_shift_days=0,
    )

    by_fixture: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in mapped:
        if _clean(row.get("field_name")) != "venue":
            continue
        value = _clean(row.get("observed_value"))
        if value.casefold() in _PLACEHOLDER_VALUES:
            continue
        by_fixture[_clean(row.get("entity_key"))].append(row)

    report: dict[str, Any] = {
        "backfill_version": VENUE_BACKFILL_VERSION,
        "generated_at_utc": (
            generated_at_utc or datetime.now(timezone.utc).isoformat(timespec="seconds")
        ).replace("+00:00", "Z"),
        "dry_run": dry_run,
        "mapping": mapping_stats,
        "summary": {
            "fixtures": len(fixtures),
            "missing_venue": 0,
            "filled": 0,
            "skipped_no_observation": 0,
            "skipped_conflicting_venue": 0,
            "skipped_no_official_source": 0,
            "skipped_missing_evidence": 0,
            "provenance_rows_written": 0,
        },
        "filled": [],
    }

    for fixture in fixtures:
        if _clean(fixture.get("venue")):
            continue
        report["summary"]["missing_venue"] += 1
        fixture_id = _clean(fixture.get("fixture_id"))
        entries = by_fixture.get(fixture_id, [])
        values = {_clean(entry.get("observed_value")) for entry in entries}
        if not values:
            report["summary"]["skipped_no_observation"] += 1
            continue
        if len(values) > 1:
            report["summary"]["skipped_conflicting_venue"] += 1
            continue
        value = next(iter(values))
        official = [
            entry
            for entry in entries
            if _clean(entry.get("source_id")).endswith("-official")
            and _is_grounded(entry)
        ]
        if not official:
            report["summary"]["skipped_no_official_source"] += 1
            continue
        evidence = _primary_evidence(official)
        if evidence is None:
            report["summary"]["skipped_missing_evidence"] += 1
            continue

        fixture["venue"] = value
        fixture["record_hash"] = ""
        before = len(provenance)
        provenance, changed = _record_backfill_provenance(
            provenance,
            active_provenance,
            fixture_id=fixture_id,
            field_name="venue",
            value=value,
            supporting=official,
            promotion_prefix="venue-backfill",
        )
        provenance_changed = provenance_changed or changed
        report["summary"]["provenance_rows_written"] += max(0, len(provenance) - before)
        report["summary"]["filled"] += 1
        report["filled"].append({
            "fixture_id": fixture_id,
            "competition_id": _clean(fixture.get("competition_id")),
            "venue": value,
            "sources": sorted({_clean(entry.get("source_id")) for entry in official}),
            "source_url": _clean(evidence.get("source_url")),
            "retrieved_at_utc": max(
                (_clean(entry.get("retrieved_at_utc")) for entry in official),
                default="",
            ),
            "provenance_source_id": _clean(evidence.get("source_id")),
            "provenance_observation_id": _clean(
                evidence.get("evidence_observation_id")
            ),
        })

    if report["summary"]["filled"] and not dry_run:
        datasets: dict[str, Any] = {"fixtures": fixtures}
        if provenance_changed:
            datasets["fixture_field_provenance"] = provenance
        store.write_many_atomic(datasets)
    report["summary"]["skipped"] = sum(
        count for key, count in report["summary"].items() if key.startswith("skipped_")
    )
    return report


def write_venue_backfill_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "venue_backfill_report.json"
    path.write_text(
        json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
