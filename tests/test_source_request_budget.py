import json
from datetime import datetime, timezone

import pytest

from openfooty.source_request_budget import reserve_weekly_budget


def test_weekly_budget_reserves_two_runs_then_blocks_third(tmp_path):
    path = tmp_path / "budget.json"
    now = datetime(2026, 11, 23, 5, 17, tzinfo=timezone.utc)
    first = reserve_weekly_budget(
        path, source_id="open-matchday", iso_week="2026-W48", now=now
    )
    second = reserve_weekly_budget(
        path, source_id="open-matchday", iso_week="2026-W48", now=now
    )
    third = reserve_weekly_budget(
        path, source_id="open-matchday", iso_week="2026-W48", now=now
    )
    assert first["allowed"] is True and first["runs_reserved"] == 1
    assert second["allowed"] is True and second["runs_reserved"] == 2
    assert third["allowed"] is False
    assert third["decision"] == "WEEKLY_SOURCE_BUDGET_EXHAUSTED"
    assert json.loads(path.read_text(encoding="utf-8"))["runs_reserved"] == 2


def test_weekly_budget_resets_for_new_iso_week(tmp_path):
    path = tmp_path / "budget.json"
    now = datetime(2026, 11, 23, 5, 17, tzinfo=timezone.utc)
    reserve_weekly_budget(path, source_id="open-matchday", iso_week="2026-W48", now=now)
    next_week = reserve_weekly_budget(
        path,
        source_id="open-matchday",
        iso_week="2026-W49",
        now=datetime(2026, 11, 30, 5, 17, tzinfo=timezone.utc),
    )
    assert next_week["allowed"] is True
    assert next_week["runs_reserved"] == 1


def test_budget_rejects_naive_clock(tmp_path):
    with pytest.raises(ValueError, match="now must be timezone-aware"):
        reserve_weekly_budget(
            tmp_path / "budget.json",
            source_id="open-matchday",
            iso_week="2026-W48",
            now=datetime(2026, 11, 23, 5, 17),
        )
