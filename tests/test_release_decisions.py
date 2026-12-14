"""Tests for the hash-pinned release decision register and gates."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from openfooty.release_decisions import (
    RELEASE_GATES,
    ReleaseDecisionError,
    ReleaseGateClosed,
    assert_gate_open,
    canonical_sha256,
    gate_state,
    gate_summary,
    load_release_decisions,
)

ROOT = Path(__file__).resolve().parents[1]


def _pinned_copy(policy, tmp_path):
    body = {key: value for key, value in policy.items() if key != "policy_sha256"}
    path = tmp_path / "decisions.json"
    pin = tmp_path / "decisions.pin.json"
    path.write_text(json.dumps(policy), encoding="utf-8")
    pin.write_text(json.dumps({"sha256": canonical_sha256(body)}), encoding="utf-8")
    return load_release_decisions(path, pin_path=pin)


def test_default_register_loads_and_every_gate_is_closed():
    policy = load_release_decisions()
    assert policy["policy_version"] == "openfooty-release-decisions-v1"
    states = gate_summary(policy)
    assert set(states) == set(RELEASE_GATES)
    assert all(state["open"] is False for state in states.values())


def test_missing_pin_fails_closed():
    with pytest.raises(ReleaseDecisionError, match="pin is missing"):
        load_release_decisions(pin_path=ROOT / "config" / "does-not-exist.pin.json")


def test_tampered_record_does_not_match_the_pin(tmp_path):
    policy = json.loads((ROOT / "config" / "release_decisions.v1.json").read_text(encoding="utf-8"))
    policy["target_competition"]["status"] = "APPROVED"
    path = tmp_path / "decisions.json"
    path.write_text(json.dumps(policy), encoding="utf-8")
    with pytest.raises(ReleaseDecisionError, match="does not match its pin"):
        load_release_decisions(path, pin_path=ROOT / "config" / "release_decisions.v1.pin.json")


def test_a_pending_decision_cannot_open_its_gate(tmp_path):
    policy = json.loads((ROOT / "config" / "release_decisions.v1.json").read_text(encoding="utf-8"))
    policy["release_gates"]["production_crosswalk_activation"]["enabled"] = True
    policy["release_gates"]["production_crosswalk_activation"]["reason"] = "test"
    loaded = _pinned_copy(policy, tmp_path)
    state = gate_state(loaded, "production_crosswalk_activation")
    assert state == {
        "gate": "production_crosswalk_activation",
        "open": False,
        "reason": "decision_not_approved",
    }
    with pytest.raises(ReleaseGateClosed, match="decision_not_approved"):
        assert_gate_open(loaded, "production_crosswalk_activation")


def test_scheduled_live_needs_g1c_and_an_approved_threshold_record(tmp_path):
    policy = json.loads((ROOT / "config" / "release_decisions.v1.json").read_text(encoding="utf-8"))
    policy["gemini_live"]["g1c_status"] = "APPROVED"
    policy["gemini_live"]["scheduled_live_enabled"] = True
    policy["gemini_live"]["activation"]["approved_threshold_record"] = None
    policy["release_gates"]["scheduled_live_completion"]["enabled"] = True
    loaded = _pinned_copy(policy, tmp_path)
    assert gate_state(loaded, "scheduled_live_completion")["reason"] == "approved_threshold_record_missing"

    policy["gemini_live"]["activation"]["approved_threshold_record"] = "thresholds-v1"
    policy["gemini_live"]["activation"]["kpi_report"] = {"report": "kpi-v1"}
    loaded = _pinned_copy(policy, tmp_path)
    assert gate_state(loaded, "scheduled_live_completion")["open"] is True


def test_unknown_gate_is_rejected():
    with pytest.raises(ReleaseDecisionError, match="unknown release gate"):
        gate_state(load_release_decisions(), "made_up_gate")
