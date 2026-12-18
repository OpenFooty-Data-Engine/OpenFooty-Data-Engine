"""Select a bounded completion batch without exhausting one field first."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Mapping


def select_queue_items(
    items: Iterable[Mapping[str, Any]],
    *,
    limit: int,
    max_per_field: int = 0,
) -> list[Mapping[str, Any]]:
    """Keep queue priority order while capping how many items one field consumes."""
    if limit < 1:
        raise ValueError("limit must be positive")
    ordered = list(items)
    if max_per_field < 1:
        return ordered[:limit]

    buckets: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    field_order: list[str] = []
    for item in ordered:
        field_name = str(item.get("field_name") or "")
        if field_name not in buckets:
            field_order.append(field_name)
        if len(buckets[field_name]) < max_per_field:
            buckets[field_name].append(item)

    selected: list[Mapping[str, Any]] = []
    for field_name in field_order:
        selected.extend(buckets[field_name])
        if len(selected) >= limit:
            break
    return selected[:limit]
