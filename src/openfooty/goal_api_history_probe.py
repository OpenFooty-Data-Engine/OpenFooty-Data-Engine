from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from .goal_api_fixture_collection import GoalClient, REQUEST_GAP_SECONDS


def probe_goal_api_history(
    api_key: str,
    output: Path,
    home_team_id: str,
    away_team_id: str,
    opener: Callable[..., Any] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    gap: float = REQUEST_GAP_SECONDS,
) -> dict[str, Any]:
    """Retain a bounded, read-only sample of GOAL API team history endpoints."""
    client = GoalClient(
        api_key,
        output,
        cap=4,
        opener=opener,
        sleep=sleep,
        gap=gap,
    )
    paths = (
        f"/teams/{home_team_id}/results",
        f"/teams/{away_team_id}/results",
        f"/teams/{home_team_id}/statistics",
        f"/teams/{away_team_id}/statistics",
    )

    results: list[dict[str, Any]] = []
    for path in paths:
        if client.stopped:
            break
        response = client.get_json(path)
        if response is None:
            break

        data = response.get("data")
        if isinstance(data, list):
            data_type = "list"
            data_count: int | None = len(data)
            data_keys: list[str] = []
        elif isinstance(data, dict):
            data_type = "dict"
            data_count = None
            data_keys = sorted(str(key) for key in data)
        else:
            data_type = type(data).__name__
            data_count = None
            data_keys = []

        results.append(
            {
                "path": path,
                "response_keys": sorted(str(key) for key in response),
                "data_type": data_type,
                "data_count": data_count,
                "data_keys": data_keys,
            }
        )

    return {
        "results": results,
        "requests": client.requests,
        "manifest": client.manifest,
        "stopped": client.stopped,
        "stop_reason": client.stop_reason,
    }
