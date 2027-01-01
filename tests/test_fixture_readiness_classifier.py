"""Unit tests for the fixture-readiness classifier (no database required)."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/operational"))

from fixture_readiness_report import (  # noqa: E402
    BLOCKED,
    READY,
    READY_WITH_APPROVED_LIMITATIONS,
    classify,
)


def _base(fixture_id="f1", home="h1", away="a1"):
    now = datetime.now(timezone.utc)
    return {
        "fixture_id": fixture_id,
        "competition_name": "Test League",
        "season_key": "2026",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_utc": now,
        "schedule_status": "scheduled",
        "has_exact_kickoff": True,
        "core_input_status": "core_inputs_present",
        "home_tactical_profile_present": True,
        "away_tactical_profile_present": True,
        "home_last10_result_matches": 10,
        "home_last10_stat_matches": 4,
        "away_last10_result_matches": 10,
        "away_last10_stat_matches": 4,
        "recent_results": {"h1": 12, "a1": 11},
        "availability": {"h1": 3, "a1": 2},
        "conflicts": {},
        "sos_store_materialized": True,
    }


def test_fully_ready_fixture_is_ready():
    out = classify(_base())
    assert out["status"] == READY
    assert out["blocked_reason"] == ""


def test_missing_player_availability_is_approved_limitation():
    base = _base()
    base["availability"] = {"h1": 3}
    out = classify(base)
    assert out["status"] == READY_WITH_APPROVED_LIMITATIONS
    assert "player availability" in out["approved_limitations"]
    assert out["blocked_reason"] == ""


def test_unmaterialized_sos_store_is_approved_limitation():
    base = _base()
    base["sos_store_materialized"] = False
    out = classify(base)
    assert out["status"] == READY_WITH_APPROVED_LIMITATIONS
    assert "strength-of-schedule" in out["approved_limitations"]


def test_insufficient_history_blocks():
    base = _base()
    base["recent_results"] = {"h1": 12, "a1": 4}
    base["core_input_status"] = "insufficient_recent_history"
    out = classify(base)
    assert out["status"] == BLOCKED
    assert "recent accepted results" in out["blocked_reason"]


def test_missing_tactical_profile_blocks():
    base = _base()
    base["away_tactical_profile_present"] = False
    base["core_input_status"] = "missing_tactical_profile"
    out = classify(base)
    assert out["status"] == BLOCKED
    assert "tactical profile" in out["blocked_reason"]


def test_unresolved_conflicts_blocks():
    base = _base()
    base["conflicts"] = {"f1": 2}
    out = classify(base)
    assert out["status"] == BLOCKED
    assert "conflict" in out["blocked_reason"]


def test_no_exact_kickoff_blocks():
    base = _base()
    base["kickoff_utc"] = None
    base["has_exact_kickoff"] = False
    base["core_input_status"] = "missing_exact_kickoff"
    out = classify(base)
    assert out["status"] == BLOCKED
    assert "kickoff" in out["blocked_reason"]


def test_non_scheduled_status_blocks():
    base = _base()
    base["schedule_status"] = "postponed"
    out = classify(base)
    assert out["status"] == BLOCKED
    assert "postponed" in out["blocked_reason"]