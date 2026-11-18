import json
from pathlib import Path

import pytest

from openfooty import source_control


def _config(tmp_path: Path, *, disabled: str) -> Path:
    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    for source_id, state in payload["sources"].items():
        state["enabled"] = source_id != disabled
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class _Response:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, body=b"[]"):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


@pytest.mark.parametrize(
    ("module_name", "call"),
    [
        ("openfooty.openfootapi_probe", "openfootapi"),
        ("openfooty.openligadb_probe", "openligadb"),
        ("openfooty.openligadb_contamination_probe", "openligadb"),
        ("openfooty.openligadb_fifa_penalty_detail_audit", "openligadb"),
        ("openfooty.openligadb_match_detail_audit", "openligadb"),
        ("openfooty.openligadb_stale_status_probe", "openligadb"),
        ("openfooty.openligadb_team_id_provenance", "openligadb"),
        ("openfooty.adapters.openligadb", "openligadb"),
    ],
)
def test_off_switch_prevents_provider_transport_call(
    tmp_path, monkeypatch, module_name, call
):
    import importlib

    module = importlib.import_module(module_name)
    config = _config(tmp_path, disabled=call)
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    provider_calls = []

    def transport(*args, **kwargs):
        provider_calls.append((args, kwargs))
        return _Response()

    if module_name == "openfooty.openfootapi_probe":
        monkeypatch.setattr(module.urllib.request, "urlopen", transport)
        with pytest.raises(source_control.SourceControlError) as error:
            module.request_json("/v1/health", tmp_path / "out")
    elif module_name == "openfooty.openligadb_probe":
        monkeypatch.setattr(module, "urlopen", transport)
        with pytest.raises(source_control.SourceControlError) as error:
            module.fetch_json("/getavailableleagues/2026")
    else:
        with pytest.raises(source_control.SourceControlError) as error:
            module.fetch_json("/getavailableleagues/2026", opener=transport)

    assert error.value.status == "SKIPPED_SOURCE_SWITCH_OFF"
    assert "SKIPPED_SOURCE_SWITCH_OFF" in str(error.value)
    assert provider_calls == []


@pytest.mark.parametrize(
    ("module_name", "call"),
    [
        ("openfooty.openfootapi_probe", "openfootapi"),
        ("openfooty.openligadb_probe", "openligadb"),
        ("openfooty.openligadb_contamination_probe", "openligadb"),
        ("openfooty.openligadb_fifa_penalty_detail_audit", "openligadb"),
        ("openfooty.openligadb_match_detail_audit", "openligadb"),
        ("openfooty.openligadb_stale_status_probe", "openligadb"),
        ("openfooty.openligadb_team_id_provenance", "openligadb"),
        ("openfooty.adapters.openligadb", "openligadb"),
    ],
)
def test_on_switch_reaches_mocked_provider_transport(
    tmp_path, monkeypatch, module_name, call
):
    import importlib

    module = importlib.import_module(module_name)
    config = _config(tmp_path, disabled="__none__")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    provider_calls = []

    def transport(*args, **kwargs):
        provider_calls.append((args, kwargs))
        return _Response(b'{"data": []}' if call == "openfootapi" else b"[]")

    if module_name == "openfooty.openfootapi_probe":
        monkeypatch.setattr(module.urllib.request, "urlopen", transport)
        result = module.request_json("/v1/health", tmp_path / "out")
    elif module_name == "openfooty.openligadb_probe":
        monkeypatch.setattr(module, "urlopen", transport)
        result = module.fetch_json("/getavailableleagues/2026")
    else:
        result = module.fetch_json("/getavailableleagues/2026", opener=transport)

    assert provider_calls, "ON must reach the mocked provider transport"
    assert result is not None


def test_switches_are_independent_for_all_eight_sources(tmp_path):
    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    original = {source_id: state["enabled"] for source_id, state in payload["sources"].items()}
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    source_control.set_source_enabled("openfootapi", False, path=path)
    after = source_control.load_source_controls(path)["sources"]

    assert after["openfootapi"]["enabled"] is False
    for source_id, enabled in original.items():
        if source_id != "openfootapi":
            assert after[source_id]["enabled"] is enabled


def test_openfootball_collection_is_not_conditioned_on_openligadb_switch():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github" / "workflows" / "collect-football-data.yml"
    ).read_text(encoding="utf-8")
    openfootball_step = workflow.index("Collect configured OpenFootball competitions")
    openligadb_gate = workflow.index("Enforce OpenLigaDB collection manual switch")
    assert openfootball_step > openligadb_gate
    assert "Collect configured OpenFootball competitions\n        run:" in workflow
    assert "Collect configured OpenFootball competitions\n        if:" not in workflow
