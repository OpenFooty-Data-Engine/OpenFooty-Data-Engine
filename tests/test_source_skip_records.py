import json

import pytest

from openfooty.source_skip_records import build_skip_record, write_skip_record


def _config(*, global_enabled=True, source_enabled=True, status="QUARANTINE_ONLY"):
    source = {"enabled": source_enabled, "status": status}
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
    with pytest.raises(ValueError, match="refusing to write a false skip record"):
        build_skip_record("sample", "collection", config=config)


def test_policy_restriction_is_not_reported_as_a_plain_switch_skip():
    config = _config(
        source_enabled=False,
        status="RESTRICTED_PENDING_WRITTEN_PROVIDER_PERMISSION",
    )
    record = build_skip_record("sample", "collection", config=config)
    assert record["status"] == "SKIPPED_PROVIDER_POLICY_RESTRICTED"
    assert record["policy_restricted"] is True
    assert record["provider_requests_attempted"] == 0
