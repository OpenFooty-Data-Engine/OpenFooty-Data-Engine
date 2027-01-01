"""Data-quality monitoring over readiness diagnostics.

Consumes fixture-level readiness assessments (the same three-class labels the
app/engine produce) and tracks the READY / BLOCKED / limited fractions plus
missing-input rates per component over time windows. Alarm thresholds are
pre-registered. Read-only: it only reports.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

DEFAULT_MAX_BLOCKED_FRACTION = 0.20
DEFAULT_MIN_FIXTURES_PER_WINDOW = 5


def coverage_trend(
    assessments: Sequence[Mapping[str, Any]],
    *,
    window_days: int = 7,
    max_blocked_fraction: float = DEFAULT_MAX_BLOCKED_FRACTION,
    min_fixtures: int = DEFAULT_MIN_FIXTURES_PER_WINDOW,
) -> dict[str, Any]:
    """Aggregate three-class readiness coverage over chronological windows."""
    if isinstance(window_days, bool) or not isinstance(window_days, int) or window_days < 1:
        raise ValueError("window_days must be an integer >= 1")
    buckets: dict[tuple[int, int], list[Mapping[str, Any]]] = defaultdict(list)

    def _window(key: int) -> tuple[int, int]:
        # Windows are anchored UTC-aligned so runs are reproducible.
        anchor = key - (key % (window_days * 86400))
        return anchor, anchor + window_days * 86400

    for assessment in assessments:
        try:
            parsed = datetime.fromisoformat(
                str(assessment.get("window_start_utc") or "").replace("Z", "+00:00")
            ).astimezone(timezone.utc)
        except ValueError:
            continue
        epoch = int(parsed.timestamp())
        buckets[_window(epoch)].append(assessment)

    windows: list[dict[str, Any]] = []
    blocked_alerts: list[dict[str, Any]] = []
    for key in sorted(buckets):
        anchor = key[0]
        rows = buckets[key]
        total = len(rows)
        ready = sum(1 for row in rows if row.get("classification") == "READY")
        blocked = sum(1 for row in rows if row.get("classification") == "BLOCKED")
        limited = sum(
            1 for row in rows if row.get("classification") == "READY_WITH_APPROVED_LIMITATIONS"
        )
        missing_inputs: Counter[str] = Counter()
        for row in rows:
            for missing in row.get("missing_inputs") or []:
                missing_inputs[str(missing)] += 1
        blocked_fraction = blocked / total if total else None
        alerted = (
            blocked_fraction is not None
            and total >= min_fixtures
            and blocked_fraction > max_blocked_fraction
        )
        if alerted:
            blocked_alerts.append(
                {
                    "window_start_utc": datetime.fromtimestamp(anchor, tz=timezone.utc)
                    .isoformat(timespec="seconds")
                    .replace("+00:00", "Z"),
                    "blocked_fraction": blocked_fraction,
                }
            )
        windows.append(
            {
                "window_start_utc": datetime.fromtimestamp(anchor, tz=timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z"),
                "fixtures": total,
                "ready": ready,
                "ready_with_approved_limitations": limited,
                "blocked": blocked,
                "blocked_fraction": blocked_fraction,
                "missing_input_counts": dict(sorted(missing_inputs.items())),
                "sample_insufficient": total < min_fixtures,
                "alerted_high_blocked_fraction": alerted,
            }
        )

    return {
        "method": "tabular_chronological_windows",
        "window_days": window_days,
        "max_blocked_fraction": max_blocked_fraction,
        "min_fixtures_per_window": min_fixtures,
        "windows": windows,
        "alerts": blocked_alerts,
        "action": "none",
    }
