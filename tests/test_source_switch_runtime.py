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
    assert "Collect configured OpenFootball competitions\n        if: steps.openfootball_gate.outputs.enabled == 'true'\n        run:" in workflow
    assert "steps.openligadb_gate.outputs.enabled" not in workflow.split(
        "Collect configured OpenFootball competitions", 1
    )[1].split("Poll and collect OpenLigaDB provider observations", 1)[0]


@pytest.mark.parametrize(
    "module_name",
    [
        "openfooty.openfootapi_probe",
        "openfooty.openligadb_probe",
        "openfooty.openligadb_contamination_probe",
        "openfooty.openligadb_fifa_penalty_detail_audit",
        "openfooty.openligadb_match_detail_audit",
        "openfooty.openligadb_stale_status_probe",
        "openfooty.openligadb_team_id_provenance",
        "openfooty.adapters.openligadb",
    ],
)
def test_global_off_blocks_every_existing_provider_transport(
    tmp_path, monkeypatch, module_name
):
    import importlib

    module = importlib.import_module(module_name)
    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    payload["global"]["enabled"] = False
    for state in payload["sources"].values():
        state["enabled"] = True
    config = tmp_path / "source_controls.json"
    config.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    provider_calls = []

    def transport(*args, **kwargs):
        provider_calls.append((args, kwargs))
        return _Response()

    if module_name == "openfooty.openfootapi_probe":
        monkeypatch.setattr(module.urllib.request, "urlopen", transport)
        def call():
            return module.request_json("/v1/health", tmp_path / "out")
    elif module_name == "openfooty.openligadb_probe":
        monkeypatch.setattr(module, "urlopen", transport)
        def call():
            return module.fetch_json("/getavailableleagues/2026")
    else:
        def call():
            return module.fetch_json("/getavailableleagues/2026", opener=transport)

    with pytest.raises(source_control.SourceControlError) as error:
        call()
    assert error.value.status == "SKIPPED_SOURCE_SWITCH_OFF"
    assert provider_calls == []


def test_global_switch_off_overrides_all_individual_switches(tmp_path):
    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    payload["global"]["enabled"] = False
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    for source_id in payload["sources"]:
        assert source_control.source_is_enabled(source_id, path=path) is False
        assert source_control.operation_is_allowed(source_id, "qualification", path=path) is False
        with pytest.raises(source_control.SourceControlError) as error:
            source_control.require_source_enabled(source_id, path=path)
        assert error.value.status == "SKIPPED_SOURCE_SWITCH_OFF"


def test_global_switch_can_be_reenabled_without_changing_individual_switches(tmp_path):
    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    payload["sources"]["openplay"]["enabled"] = False
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    source_control.set_global_source_enabled(False, path=path)
    source_control.set_global_source_enabled(True, path=path)
    after = source_control.load_source_controls(path)
    assert after["global"]["enabled"] is True
    assert after["sources"]["openplay"]["enabled"] is False
    assert source_control.source_is_enabled("openfootapi", path=path) is True
    assert source_control.source_is_enabled("openplay", path=path) is False


def test_existing_provider_workflows_all_honor_global_switch():
    root = Path(__file__).resolve().parents[1] / ".github" / "workflows"
    names = [
        "qualify-11footy-release.yml",
        "qualify-openfootapi.yml",
        "qualify-openligadb.yml",
        "collect-football-data.yml",
        "audit-fifa-penalty-details.yml",
        "audit-openligadb-contamination.yml",
        "audit-openligadb-match-85382.yml",
        "audit-openligadb-stale-status.yml",
        "audit-openligadb-team-id-provenance.yml",
    ]
    for name in names:
        workflow = (root / name).read_text(encoding="utf-8")
        assert 'config.get("global", {}).get("enabled", True)' in workflow, name


def test_cli_all_sources_switch_is_exposed():
    cli = (Path(__file__).resolve().parents[1] / "src" / "openfooty" / "cli.py").read_text()
    assert 'args.source_id == "all-sources"' in cli
    assert "set_global_source_enabled" in cli


def test_openfootapi_disallowed_operation_blocks_before_provider_transport(tmp_path, monkeypatch):
    import importlib

    module = importlib.import_module("openfooty.openfootapi_probe")
    config = _config(tmp_path, disabled="__none__")
    payload = json.loads(config.read_text(encoding="utf-8"))
    payload["sources"]["openfootapi"]["allowed_operations"] = []
    config.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    provider_calls = []

    def transport(*args, **kwargs):
        provider_calls.append((args, kwargs))
        return _Response()

    monkeypatch.setattr(module.urllib.request, "urlopen", transport)
    with pytest.raises(source_control.SourceControlError) as error:
        module.request_json("/v1/health", tmp_path / "out")

    assert "not allowed" in str(error.value)
    assert provider_calls == []


def test_openfootapi_workflow_gate_checks_qualification_operation_only():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github" / "workflows" / "qualify-openfootapi.yml"
    ).read_text(encoding="utf-8")
    assert '"qualification" in state.get("allowed_operations", [])' in workflow
    assert '"reconciliation" in state.get("allowed_operations", [])' not in workflow


@pytest.mark.parametrize(
    ("workflow_name", "required_operations"),
    [
        ("qualify-openfootapi.yml", ("qualification",)),
        ("qualify-openligadb.yml", ("qualification",)),
        ("qualify-11footy-release.yml", ("qualification",)),
        ("collect-football-data.yml", ("collection", "reconciliation")),
        ("audit-fifa-penalty-details.yml", ("reconciliation",)),
        ("audit-openligadb-contamination.yml", ("reconciliation",)),
        ("audit-openligadb-match-85382.yml", ("reconciliation",)),
        ("audit-openligadb-stale-status.yml", ("reconciliation",)),
        ("audit-openligadb-team-id-provenance.yml", ("reconciliation",)),
    ],
)
def test_source_workflow_gate_expression_is_valid_and_has_expected_operations(
    workflow_name, required_operations
):
    import ast

    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github" / "workflows" / workflow_name
    ).read_text(encoding="utf-8")
    assert ")nd " not in workflow
    gate_lines = [
        line.strip()
        for line in workflow.splitlines()
        if "enabled = bool(" in line
    ]
    expected_gate_count = 2 if workflow_name == "collect-football-data.yml" else 1
    assert len(gate_lines) == expected_gate_count, workflow_name
    expressions = [line.split("enabled = ", 1)[1] for line in gate_lines]
    for expression in expressions:
        ast.parse(expression, mode="eval")
    for operation in required_operations:
        assert any(
            f'"{operation}" in expression'
            or (
                operation == "collection"
                and '("collection", "reconciliation")' in expression
            )
            for expression in expressions
        ), (workflow_name, operation)
@pytest.mark.parametrize(
    ("module_name", "required_operation"),
    [
        ("openfooty.openligadb_probe", "qualification"),
        ("openfooty.adapters.openligadb", "quarantine_collection"),
        ("openfooty.openligadb_contamination_probe", "reconciliation"),
        ("openfooty.openligadb_fifa_penalty_detail_audit", "reconciliation"),
        ("openfooty.openligadb_match_detail_audit", "reconciliation"),
        ("openfooty.openligadb_stale_status_probe", "reconciliation"),
        ("openfooty.openligadb_team_id_provenance", "reconciliation"),
    ],
)
def test_openligadb_operation_gate_blocks_before_provider_transport(
    tmp_path, monkeypatch, module_name, required_operation
):
    import importlib

    module = importlib.import_module(module_name)
    config = _config(tmp_path, disabled="__none__")
    payload = json.loads(config.read_text(encoding="utf-8"))
    allowed_operations = payload["sources"]["openligadb"]["allowed_operations"]
    if required_operation in allowed_operations:
        allowed_operations.remove(required_operation)
    config.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    provider_calls = []

    def transport(*args, **kwargs):
        provider_calls.append((args, kwargs))
        return _Response()

    if module_name == "openfooty.openligadb_probe":
        monkeypatch.setattr(module, "urlopen", transport)

        def call():
            return module.fetch_json("/getavailableleagues/2026")
    else:

        def call():
            return module.fetch_json("/getavailableleagues/2026", opener=transport)

    with pytest.raises(source_control.SourceControlError) as error:
        call()

    assert "not allowed" in str(error.value)
    assert provider_calls == []


@pytest.mark.parametrize(("global_enabled", "source_enabled"), [(False, True), (True, False)])
def test_openfootball_cli_off_blocks_before_git_transport(
    tmp_path, monkeypatch, capsys, global_enabled, source_enabled
):
    import sys
    from openfooty import cli

    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    payload["global"]["enabled"] = global_enabled
    payload["sources"]["openfootball"]["enabled"] = source_enabled
    config = tmp_path / "source_controls.json"
    config.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    monkeypatch.setattr(cli, "_load_catalogue", lambda: pytest.fail("catalogue must not be fetched"))
    monkeypatch.setattr(
        sys, "argv",
        ["openfooty", "collect-openfootball", "--cache-dir", str(tmp_path / "cache"),
         "--data-dir", str(tmp_path / "data")]
    )

    with pytest.raises(SystemExit) as error:
        cli.main()

    assert error.value.code == 2
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "SKIPPED_SOURCE_SWITCH_OFF"
    assert report["provider_requests_attempted"] == 0


def test_openfootball_cli_on_reaches_mocked_git_source(tmp_path, monkeypatch):
    import sys
    from openfooty import cli
    from openfooty.adapters.openfootball_git import OpenFootballGitSource

    payload = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "source_controls.json").read_text()
    )
    payload["global"]["enabled"] = True
    payload["sources"]["openfootball"]["enabled"] = True
    config = tmp_path / "source_controls.json"
    config.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(source_control, "CONFIG_PATH", config)
    monkeypatch.setattr(cli, "_load_catalogue", lambda: {
        "ref": "test",
        "competitions": [{
            "path": "2026-27/example.json", "competition_id": "example",
            "season_id": "example:2026-27", "country": "Example", "name": "Example"
        }]
    })
    calls = []
    monkeypatch.setattr(
        OpenFootballGitSource, "fetch_raw_file",
        lambda self, path, ref="master": (
            calls.append((path, ref)) or b'{"name":"Example","matches":[]}'
        )
    )
    monkeypatch.setattr(OpenFootballGitSource, "source_url", staticmethod(lambda path, ref="master": "https://example.invalid/current.json"))
    monkeypatch.setattr(OpenFootballGitSource, "retrieved_at_utc", staticmethod(lambda: "2026-11-20T00:00:00Z"))
    monkeypatch.setattr(cli, "_derive_performance", lambda *args, **kwargs: None)
    monkeypatch.setattr(cli, "_write_audit", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        sys, "argv",
        ["openfooty", "collect-openfootball", "--cache-dir", str(tmp_path / "cache"),
         "--data-dir", str(tmp_path / "data")]
    )

    cli.main()
    assert calls == [("2026-27/example.json", "test")]\n    staged = list((tmp_path / "data" / "observations").glob("*.json"))\n    assert len(staged) == 1\n    envelope = json.loads(staged[0].read_text(encoding="utf-8"))\n    assert envelope["canonical_ingestion"] is False\n    assert envelope["registry_source_id"] == "openfootball"


def test_openligadb_cli_uses_general_collection_operation():
    cli = (
        Path(__file__).resolve().parents[1] / "src" / "openfooty" / "cli.py"
    ).read_text(encoding="utf-8")
    section = cli.split('elif args.command == "collect-openligadb":', 1)[1].split(
        'elif args.command == "audit-openligadb":', 1
    )[0]
    assert 'operation_is_allowed("openligadb", "collection")' in section
    assert '"operation": "collection"' in section
    assert "quarantine_collection" not in section
