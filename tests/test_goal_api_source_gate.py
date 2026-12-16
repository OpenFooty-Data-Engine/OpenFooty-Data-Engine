from __future__ import annotations

import json

from openfooty import source_control
from openfooty.goal_api_fixture_collection import collect


def test_goal_collection_refuses_when_registry_disables_source(tmp_path, monkeypatch):
    config = tmp_path / "source_controls.json"
    config.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "goal-api": {
                "enabled": False,
                "status": "QUARANTINE_ONLY",
                "rights_status": "RIGHTS_HOLD_QUARANTINE_TECHNICAL_ONLY",
                "approved_use_scope": "Quarantine-only technical evaluation.",
                "activity_permissions": {
                    "discovery": True,
                    "technical_evaluation": True,
                    "quarantine_retention": True,
                    "collection_retention": True,
                    "canonical_ingestion": False,
                    "analytics": False,
                    "training": False,
                    "evaluation": False,
                    "prediction": False,
                    "redistribution": False,
                    "commercial_use": False,
                },
                "model_readiness": {"training": False, "prediction": False},
            },
        },
    }), encoding="utf-8")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    targets = tmp_path / "targets.toml"
    targets.write_text(
        '[[competitions]]\ncompetition_id = "eng-pl"\nname = "Premier League"\n'
        'region = "England"\nseason_id = "2026-27"\n',
        encoding="utf-8",
    )

    report = collect(
        "test-key",
        tmp_path / "out",
        start_date=None,
        days=1,
        request_cap=1,
        targets_path=targets,
        opener=lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("no network")),
    )

    assert report["status"] == "SKIPPED_SOURCE_SWITCH_OFF"
    assert report["requests_attempted"] == 0
