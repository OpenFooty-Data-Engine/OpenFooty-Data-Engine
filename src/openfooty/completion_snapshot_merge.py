"""Fill empty canonical fixture fields from an evidence-gated completion snapshot.

The daily collection rebuilds canonical rows from source observations. A
completion run may have promoted a field from independent evidence that the
source observations do not carry. This merge copies only empty fields, and only
when the snapshot has a current verified field-provenance record for the exact
value. Existing canonical values are never overwritten.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .csv_store import CsvStore
from .field_provenance import (
    VERIFIED,
    field_value_hash,
    record_promotion_provenance,
)

MERGEABLE_FIXTURE_FIELDS = (
    "kickoff_time_local",
    "kickoff_timezone",
    "status",
    "venue",
    "round",
)


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _verified_provenance(
    rows: list[Mapping[str, str]],
) -> dict[tuple[str, str], Mapping[str, str]]:
    current: dict[tuple[str, str], Mapping[str, str]] = {}
    for row in rows:
        if _clean(row.get("provenance_status")) != VERIFIED or _clean(row.get("valid_to_utc")):
            continue
        key = (_clean(row.get("fixture_id")), _clean(row.get("field_name")))
        current[key] = row
    return current


def merge_completion_snapshot(
    data_dir: str | Path,
    snapshot_dir: str | Path,
    *,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Copy empty canonical fields that a completion run backed with verified evidence."""
    store = CsvStore(data_dir)
    snapshot = CsvStore(snapshot_dir)
    fixtures = [dict(row) for row in store.read("fixtures")]
    seed_fixtures = {
        _clean(row.get("fixture_id")): row for row in snapshot.read("fixtures")
    }
    provenance = _verified_provenance(snapshot.read("fixture_field_provenance"))
    ledger = [dict(row) for row in store.read("fixture_field_provenance")]
    canonical_provenance = _verified_provenance(ledger)

    filled: list[dict[str, str]] = []
    corrected: list[dict[str, str]] = []
    skipped_without_provenance: list[dict[str, str]] = []
    skipped_provenance_protected: list[dict[str, str]] = []
    changed_fixtures: set[str] = set()

    for fixture in fixtures:
        fixture_id = _clean(fixture.get("fixture_id"))
        seed = seed_fixtures.get(fixture_id)
        if not fixture_id or seed is None:
            continue
        for field_name in MERGEABLE_FIXTURE_FIELDS:
            canonical_value = _clean(fixture.get(field_name))
            value = _clean(seed.get(field_name))
            if not value or value == canonical_value:
                continue
            evidence = provenance.get((fixture_id, field_name))
            if (
                evidence is None
                or _clean(evidence.get("field_value_hash")) != field_value_hash(value)
            ):
                skipped_without_provenance.append(
                    {"fixture_id": fixture_id, "field_name": field_name}
                )
                continue
            if canonical_value and (fixture_id, field_name) in canonical_provenance:
                skipped_provenance_protected.append(
                    {"fixture_id": fixture_id, "field_name": field_name}
                )
                continue
            if canonical_value:
                corrected.append(
                    {
                        "fixture_id": fixture_id,
                        "field_name": field_name,
                        "previous_value": canonical_value,
                        "value": value,
                    }
                )
            fixture[field_name] = value
            if (
                _clean(fixture.get("status"))
                and (fixture_id, "status") not in canonical_provenance
                and (fixture_id, "status") not in provenance
            ):
                ledger = record_promotion_provenance(
                    ledger,
                    fixture_id=fixture_id,
                    field_name="status",
                    value=_clean(fixture.get("status")),
                    source_id=_clean(fixture.get("source_id")),
                    source_url=_clean(fixture.get("source_url")),
                    source_record_id=_clean(fixture.get("source_record_id")),
                    evidence_observation_id="",
                    promotion_id=f"row-level:{_clean(fixture.get('source_id'))}",
                    authority_class="LEGACY",
                    verified_at_utc=_clean(fixture.get("retrieved_at_utc")),
                )
                canonical_provenance[(fixture_id, "status")] = ledger[-1]
            ledger = record_promotion_provenance(
                ledger,
                fixture_id=fixture_id,
                field_name=field_name,
                value=value,
                source_id=_clean(evidence.get("source_id")),
                source_url=_clean(evidence.get("source_url")),
                source_record_id=_clean(evidence.get("source_record_id")),
                evidence_observation_id=_clean(evidence.get("evidence_observation_id")),
                promotion_id=_clean(evidence.get("promotion_id")),
                authority_class=_clean(evidence.get("authority_class")),
                verified_at_utc=_clean(evidence.get("verified_at_utc")),
            )
            changed_fixtures.add(fixture_id)
            filled.append(
                {
                    "fixture_id": fixture_id,
                    "field_name": field_name,
                    "value": value,
                    "source_id": _clean(evidence.get("source_id")),
                    "promotion_id": _clean(evidence.get("promotion_id")),
                }
            )

    if filled:
        store.write_many_atomic(
            {
                "fixtures": fixtures,
                "fixture_field_provenance": ledger,
            }
        )

    report = {
        "status": "COMPLETED",
        "summary": {
            "fixtures": len(fixtures),
            "fixtures_changed": len(changed_fixtures),
            "fields_filled": len(filled),
            "fields_corrected": len(corrected),
            "skipped_without_provenance": len(skipped_without_provenance),
            "skipped_provenance_protected": len(skipped_provenance_protected),
            "by_field": {
                field: sum(1 for row in filled if row["field_name"] == field)
                for field in MERGEABLE_FIXTURE_FIELDS
            },
        },
        "filled": filled,
        "corrected": corrected,
        "skipped_without_provenance": skipped_without_provenance,
        "skipped_provenance_protected": skipped_provenance_protected,
    }
    output = Path(output_dir or data_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "completion_snapshot_merge.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


__all__ = ["MERGEABLE_FIXTURE_FIELDS", "merge_completion_snapshot"]
