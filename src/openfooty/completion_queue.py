"""Deterministic field-level queue of incomplete or conflicting football records.

The queue is an offline inventory. It never writes canonical fixtures/results and
it never invents a value: a missing timezone stays missing, an absent result
stays absent, and a status is never inferred from the calendar.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore

QUEUE_VERSION = "completion-queue-v1"

CURRENT_SEASON_ALIASES = {"2026-27", "2026/27", "2026", "2627"}

FIXTURE_FIELDS = (
    "kickoff_utc",
    "kickoff_time_local",
    "kickoff_timezone",
    "venue",
    "round",
    "status",
)
RESULT_FIELDS = (
    "home_score",
    "away_score",
    "half_time_home_score",
    "half_time_away_score",
    "result_status",
)

# A missing field is not automatically inferable. These reasons travel with the
# queue item so the evidence validator can ABSTAIN instead of guessing.
HARD_ABSTENTIONS = {
    ("fixtures", "kickoff_timezone"): "TIMEZONE_NOT_INFERABLE_FROM_LOCAL_TIME",
    ("fixtures", "status"): "STATUS_NOT_INFERABLE_FROM_DATE",
    ("results", "result_status"): "RESULT_STATUS_NOT_INFERABLE_FROM_DATE",
}

UNVERIFIED_REASON = "PRESENT_WITHOUT_SOURCE_URL"


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _is_current(value: object, aliases: set[str]) -> bool:
    text = str(value or "").strip()
    return text in aliases or any(
        text.endswith(separator + alias)
        for alias in aliases
        for separator in (":", "/", "_")
    )


def _clean(value: object) -> str:
    return str(value or "").strip()


def _current_season_ids(seasons: Iterable[Mapping[str, str]], aliases: set[str]) -> set[str]:
    ids = set()
    for row in seasons:
        # Only the explicitly requested season (and its aliases) is scanned.
        # A stale is_current flag must not override the caller's season.
        if _is_current(row.get("season_name"), aliases) or _is_current(
            row.get("season_id"), aliases
        ):
            season_id = _clean(row.get("season_id"))
            if season_id:
                ids.add(season_id)
    return ids


def _item(
    dataset: str,
    entity_key: str,
    field_name: str,
    state: str,
    *,
    current_value: str = "",
    competition_id: str = "",
    season_id: str = "",
    source_id: str = "",
    observed_values: tuple[str, ...] = (),
    abstain_reason: str = "",
) -> dict[str, Any]:
    identity = {
        "dataset": dataset,
        "entity_key": entity_key,
        "field_name": field_name,
        "state": state,
    }
    return {
        "item_id": canonical_sha256(identity),
        **identity,
        "current_value": current_value,
        "competition_id": competition_id,
        "season_id": season_id,
        "source_id": source_id,
        "observed_values": list(observed_values),
        "abstain_reason": abstain_reason,
    }


def _conflict_items(
    observations: Iterable[Mapping[str, str]],
    *,
    season_ids: set[str],
    stale_fixture_ids: set[str],
    fixtures_by_id: Mapping[str, Mapping[str, str]],
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"values": set(), "sources": set(), "competitions": set(), "seasons": set()}
    )
    for row in observations:
        dataset = _clean(row.get("dataset"))
        field_name = _clean(row.get("field_name"))
        if dataset == "fixtures":
            relevant = FIXTURE_FIELDS
        elif dataset == "results":
            relevant = RESULT_FIELDS
        else:
            continue
        if field_name not in relevant:
            continue
        value = _clean(row.get("observed_value"))
        if not value:
            continue
        entity_key = _clean(row.get("entity_key"))
        if not entity_key:
            continue
        season = _clean(row.get("season_id"))
        if season:
            if season_ids and season not in season_ids:
                continue
        elif entity_key in stale_fixture_ids:
            # A known fixture outside the requested season is stale evidence.
            continue
        fixture = fixtures_by_id.get(entity_key, {})
        group = grouped[(dataset, entity_key, field_name)]
        group["values"].add(value)
        source = _clean(row.get("source_id"))
        if source:
            group["sources"].add(source)
        competition = _clean(row.get("competition_id") or fixture.get("competition_id"))
        if competition:
            group["competitions"].add(competition)
        season_value = season or _clean(fixture.get("season_id"))
        if season_value:
            group["seasons"].add(season_value)

    items = []
    for (dataset, entity_key, field_name), group in sorted(grouped.items()):
        if len(group["values"]) < 2:
            continue
        items.append(_item(
            dataset,
            entity_key,
            field_name,
            "CONFLICTING",
            competition_id=",".join(sorted(group["competitions"])),
            season_id=",".join(sorted(group["seasons"])),
            source_id=",".join(sorted(group["sources"])),
            observed_values=tuple(sorted(group["values"])),
        ))
    return items


def build_completion_queue(
    store: CsvStore,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build a deterministic queue of missing, conflicting or unverified fields.

    Only the current season and its canonical fixture/result rows are scanned.
    Shared observations are inspected for contradictory values, but they are not
    joined to canonical rows without an approved identity mapping. That keeps the
    queue honest: an observation conflict is reported under its own entity key.
    """
    aliases = {current_season}
    if current_season in CURRENT_SEASON_ALIASES:
        aliases |= set(CURRENT_SEASON_ALIASES)
    seasons = store.read("seasons")
    season_ids = _current_season_ids(seasons, aliases)

    all_fixtures = store.read("fixtures")
    all_fixtures_by_id = {
        _clean(row.get("fixture_id")): row
        for row in all_fixtures
        if _clean(row.get("fixture_id"))
    }
    fixtures = [
        row for row in all_fixtures
        if _clean(row.get("season_id")) in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    fixtures_by_id = {
        _clean(row.get("fixture_id")): row
        for row in fixtures
        if _clean(row.get("fixture_id"))
    }
    fixture_ids = set(fixtures_by_id)
    stale_fixture_ids = set(all_fixtures_by_id) - fixture_ids
    results = [
        row for row in store.read("results")
        if _clean(row.get("fixture_id")) in fixture_ids
    ]

    conflict_items = _conflict_items(
        store.read("source_observations"),
        season_ids=season_ids,
        stale_fixture_ids=stale_fixture_ids,
        fixtures_by_id=fixtures_by_id,
    )
    # A conflicting field is reported once, as CONFLICTING. It is not also
    # queued as missing or unverified under the same entity key.
    conflicting = {
        (item["dataset"], item["entity_key"], item["field_name"])
        for item in conflict_items
    }

    items: list[dict[str, Any]] = []
    for dataset, rows, fields in (
        ("fixtures", fixtures, FIXTURE_FIELDS),
        ("results", results, RESULT_FIELDS),
    ):
        for row in rows:
            entity_key = (
                _clean(row.get("fixture_id")) if dataset == "fixtures"
                else _clean(row.get("fixture_id"))
            )
            if not entity_key:
                continue
            linked = fixtures_by_id.get(entity_key, {})
            competition_id = _clean(row.get("competition_id") or linked.get("competition_id"))
            season_id = _clean(row.get("season_id") or linked.get("season_id"))
            for field_name in fields:
                if (dataset, entity_key, field_name) in conflicting:
                    continue
                value = _clean(row.get(field_name))
                if not value:
                    items.append(_item(
                        dataset,
                        entity_key,
                        field_name,
                        "MISSING",
                        competition_id=competition_id,
                        season_id=season_id,
                        abstain_reason=HARD_ABSTENTIONS.get((dataset, field_name), ""),
                    ))
                elif not _clean(row.get("source_url")):
                    items.append(_item(
                        dataset,
                        entity_key,
                        field_name,
                        "UNVERIFIED",
                        current_value=value,
                        competition_id=competition_id,
                        season_id=season_id,
                        abstain_reason=UNVERIFIED_REASON,
                    ))

    items.extend(conflict_items)

    # Deduplicate exact repeats while keeping deterministic ordering.
    unique: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for item in items:
        key = (item["dataset"], item["entity_key"], item["field_name"], item["state"])
        unique.setdefault(key, item)
    ordered = [unique[key] for key in sorted(unique)]

    state_counts = Counter(item["state"] for item in ordered)
    dataset_counts = Counter(item["dataset"] for item in ordered)
    field_counts = Counter(f"{item['dataset']}.{item['field_name']}" for item in ordered)
    generated = (generated_at_utc or datetime.now(timezone.utc).isoformat()).replace("+00:00", "Z")
    queue_sha256 = canonical_sha256({
        "queue_version": QUEUE_VERSION,
        "current_season": current_season,
        "items": ordered,
    })
    return {
        "queue_version": QUEUE_VERSION,
        "generated_at_utc": generated,
        "current_season": current_season,
        "summary": {
            "total_items": len(ordered),
            "by_state": dict(sorted(state_counts.items())),
            "by_dataset": dict(sorted(dataset_counts.items())),
            "by_field": dict(sorted(field_counts.items())),
            "current_season_fixtures": len(fixtures),
            "current_season_results": len(results),
            "note": (
                "MISSING means the canonical field is empty in this snapshot. "
                "UNVERIFIED means a value is present without a row-level source_url. "
                "Neither state asserts that any provider offers a replacement value, "
                "and no value is inferred."
            ),
        },
        "items": ordered,
        "queue_sha256": queue_sha256,
    }


def write_completion_queue(queue: Mapping[str, Any], output_dir: str | Path) -> Path:
    """Write an idempotent, content-addressed queue file; never overwrite a different queue."""
    digest = str(queue.get("queue_sha256") or "")
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ValueError("Completion queue is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_queue_{digest[:16]}.json"
    payload = json.dumps(queue, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing.get("queue_sha256") != digest:
            raise FileExistsError(f"Refusing to overwrite a different completion queue: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path
