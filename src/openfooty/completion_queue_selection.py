"""Select a bounded completion batch without exhausting one field first."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Mapping


def select_queue_items(
    items: Iterable[Mapping[str, Any]],
    *,
    limit: int,
    max_per_field: int = 0,
    max_per_competition: int = 0,
    offset: int = 0,
) -> list[Mapping[str, Any]]:
    """Keep queue priority order while capping how many items one field consumes.

    ``offset`` rotates the starting point so a provider quota that stops a batch
    early does not starve later queue regions across runs. A competition cap
    spreads a field across competitions instead of spending the whole field
    budget on the first competition in queue order.
    """
    if limit < 1:
        raise ValueError("limit must be positive")
    if offset < 0:
        raise ValueError("offset must be non-negative")
    ordered = list(items)
    if ordered and offset:
        start = offset % len(ordered)
        ordered = ordered[start:] + ordered[:start]
    if max_per_field < 1:
        return ordered[:limit]

    buckets: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    field_order: list[str] = []
    competition_counts: dict[tuple[str, str], int] = defaultdict(int)
    for item in ordered:
        field_name = str(item.get("field_name") or "")
        if field_name not in buckets:
            field_order.append(field_name)
        if len(buckets[field_name]) >= max_per_field:
            continue
        if max_per_competition:
            competition = str(item.get("competition_id") or "")
            key = (field_name, competition)
            if competition_counts[key] >= max_per_competition:
                continue
            competition_counts[key] += 1
        buckets[field_name].append(item)

    selected: list[Mapping[str, Any]] = []
    for field_name in field_order:
        selected.extend(buckets[field_name])
        if len(selected) >= limit:
            break
    return selected[:limit]
