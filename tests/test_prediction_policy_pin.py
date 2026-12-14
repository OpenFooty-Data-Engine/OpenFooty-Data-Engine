"""Cross-repo check that the App pin matches the Engine policy bytes."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfooty.prediction_policy import POLICY_PATH, load_policy, policy_sha256

APP_CONFIG = Path(__file__).resolve().parents[2] / "football-prediction-app" / "config"
APP_POLICY = APP_CONFIG / "prediction_policy.v1.json"
APP_PIN = APP_CONFIG / "prediction_policy.v1.pin.json"


def test_app_pin_matches_engine_policy_when_app_is_present():
    if not APP_PIN.is_file() or not APP_POLICY.is_file():
        pytest.skip("App checkout is not available beside the Engine.")
    pin = json.loads(APP_PIN.read_text(encoding="utf-8"))
    policy = load_policy()
    assert pin["policy_version"] == policy["policy_version"]
    assert pin["sha256"] == policy_sha256()
    assert APP_POLICY.read_bytes() == POLICY_PATH.read_bytes()
