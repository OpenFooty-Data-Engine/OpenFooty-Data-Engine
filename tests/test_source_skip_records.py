import json

import pytest

from openfooty.source_skip_records import build_skip_record, write_skip_record


def _config(*, global_enabled=True, source_enabled=True, operations=("qualification",), status="QUARANTINE_ONLY"):
    source = {"enabled": source_enabled, "allowed_operations": list(operations), "status": status}
    return {"global": {"enabled": global_enabled}, "sources": {"sample": source.copy(), "11footy": source.copy()}}


@pytest.mark.parametrize(
    ("config", "reason"),
    [
        (_config(global_enabled=False), "GLOBAL_SWITCH_OFF"),
        (_config(source_enabled=False), "SOURCE_SWITCH_OFF"),
    ],
)
def test_skip_record_captures_real_block_reason_and_zero_requests(config, reason):
    record = build_skip_record("sample", "qualification", config=config)
    assert record["status"] == "SKIPPED_SOURCE_SWITCH_OFF"
    assert record["reason"] == reason
    assert record["provider_requests_attempted"] == 0


def test_skip_record_refuses_to_mark_public_operation_as_blocked():
    with pytest.raises(ValueError, match="refusing to write a false skip record"):
        build_skip_record("sample", "qualification", config=_config(operations=()))


def test_write_skip_record_creates_machine_readable_json(tmp_path):
    config_path = tmp_path / "controls.json"
    config_path.write_text(json.dumps(_config(global_enabled=False)), encoding="utf-8")
    path = write_skip_record("sample", "qualification", tmp_path / "records", config_path=config_path)
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["reason"] == "GLOBAL_SWITCH_OFF"
    assert record["provider_requests_attempted"] == 0


def test_forced_off_skip_reason_records_pull_request_override():
    record = build_skip_record("11footy", "qualification", config=_config(), forced_reason="PULL_REQUEST_FORCED_OFF")
    assert record["reason"] == "PULL_REQUEST_FORCED_OFF"
    assert record["provider_requests_attempted"] == 0


def test_unknown_forced_skip_reason_is_rejected():
    with pytest.raises(ValueError, match="Unsupported forced skip reason"):
        build_skip_record("11footy", "qualification", config=_config(), forced_reason="ARBITRARY")



@pytest.mark.parametrize("status", ["HELD", "REJECTED"])
def test_lifecycle_label_never_creates_a_skip_record(tmp_path, status):
    config = _config(status=status)
    record = build_skip_record("sample", "collection", config=config)
    assert record["reason"] == "SOURCE_SWITCH_OFF" if not config["sources"]["sample"]["enabled"] else record["provider_requests_attempted"] == 0
    if config["sources"]["sample"]["enabled"]:
        with pytest.raises(ValueError, match="refusing to write a false skip record"):
            build_skip_record("sample", "collection", config=config)
