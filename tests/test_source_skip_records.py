import json

import pytest

from openfooty.source_skip_records import build_skip_record, write_skip_record


def _config(*, global_enabled=True, source_enabled=True, operations=("qualification",)):
    source = {
        "enabled": source_enabled,
        "allowed_operations": list(operations),
    }
    return {
        "global": {"enabled": global_enabled},
        "sources": {
            "sample": source.copy(),
            # The forced workflow override is used by the 11footy PR workflow.
            "11footy": source.copy(),
        },
    }


@pytest.mark.parametrize(
    ("config", "reason"),
    [
        (_config(global_enabled=False), "GLOBAL_SWITCH_OFF"),
        (_config(source_enabled=False), "SOURCE_SWITCH_OFF"),
        (_config(operations=()), "OPERATION_NOT_ALLOWED"),
    ],
)
def test_skip_record_captures_reason_and_zero_requests(config, reason):
    record = build_skip_record(
        "sample",
        "qualification",
        config=config,
        recorded_at_utc="2026-11-20T00:00:00Z",
        environment={"GITHUB_RUN_ID": "123", "GITHUB_SHA": "abc"},
    )

    assert record["status"] == "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_NOT_ALLOWED"
    assert record["reason"] == reason
    assert record["provider_requests_attempted"] == 0
    assert record["recorded_at_utc"] == "2026-11-20T00:00:00Z"
    assert record["workflow_run_id"] == "123"
    assert record["git_sha"] == "abc"


def test_skip_record_refuses_when_operation_is_enabled():
    with pytest.raises(ValueError, match="refusing to write a false skip record"):
        build_skip_record("sample", "qualification", config=_config())


def test_write_skip_record_creates_machine_readable_json(tmp_path):
    config_path = tmp_path / "controls.json"
    config_path.write_text(json.dumps(_config(global_enabled=False)), encoding="utf-8")

    path = write_skip_record(
        "sample",
        "qualification",
        tmp_path / "records",
        config_path=config_path,
        environment={"GITHUB_EVENT_NAME": "workflow_dispatch"},
    )

    record = json.loads(path.read_text(encoding="utf-8"))
    assert path.name == "sample-qualification-skip.json"
    assert record["reason"] == "GLOBAL_SWITCH_OFF"
    assert record["event_name"] == "workflow_dispatch"
    assert record["provider_requests_attempted"] == 0


def test_forced_off_skip_reason_records_pull_request_override():
    record = build_skip_record(
        "11footy",
        "qualification",
        config=_config(),
        forced_reason="PULL_REQUEST_FORCED_OFF",
    )
    assert record["reason"] == "PULL_REQUEST_FORCED_OFF"
    assert record["provider_requests_attempted"] == 0


def test_unknown_forced_skip_reason_is_rejected():
    with pytest.raises(ValueError, match="Unsupported forced skip reason"):
        build_skip_record(
            "11footy",
            "qualification",
            config=_config(),
            forced_reason="ARBITRARY",
        )


def test_skip_record_requires_every_compound_operation():
    config = _config(operations=("quarantine_collection",))
    record = build_skip_record(
        "sample",
        "quarantine_collection",
        config=config,
        required_operations=["quarantine_collection", "reconciliation"],
    )
    assert record["reason"] == "OPERATION_NOT_ALLOWED"
    assert record["operation_allowed"] is False
    assert record["required_operations"] == ["quarantine_collection", "reconciliation"]
