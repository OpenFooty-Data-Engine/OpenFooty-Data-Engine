# PR #207 local verification

- UTC time: 20261119T133559Z
- Tested commit: fc7d222d010fe6fccbefbdf25c7e262d19f0b5bc
- Checked-out branch: detached-HEAD
- Python: Python 3.14.2
- Git: git version 2.56.0

These results were produced locally in GitHub Codespaces. They are not GitHub Actions results.

### pytest
- Command: ........................................................................ [ 38%]
........................................................FFFFFFFF........ [ 76%]
..FFFFFFFF....F...FF.....FFFFFFF............                             [100%]
=================================== FAILURES ===================================
_ test_off_switch_prevents_provider_transport_call[openfooty.openfootapi_probe-openfootapi] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f084f4e50>
module_name = 'openfooty.openfootapi_probe', call = 'openfootapi'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:66: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.openligadb_probe-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi1')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f084f5850>
module_name = 'openfooty.openligadb_probe', call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:70: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.openligadb_contamination_probe-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi2')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f08564320>
module_name = 'openfooty.openligadb_contamination_probe', call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:73: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.openligadb_fifa_penalty_detail_audit-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi3')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0868b7a0>
module_name = 'openfooty.openligadb_fifa_penalty_detail_audit'
call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:73: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.openligadb_match_detail_audit-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi4')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f085c89f0>
module_name = 'openfooty.openligadb_match_detail_audit', call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:73: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.openligadb_stale_status_probe-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi5')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f085c8bb0>
module_name = 'openfooty.openligadb_stale_status_probe', call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:73: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.openligadb_team_id_provenance-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi6')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f084f36c0>
module_name = 'openfooty.openligadb_team_id_provenance', call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:73: Failed
_ test_off_switch_prevents_provider_transport_call[openfooty.adapters.openligadb-openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_off_switch_prevents_provi7')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f08626810>
module_name = 'openfooty.adapters.openligadb', call = 'openligadb'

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
>           with pytest.raises(source_control.SourceControlError) as error:
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:73: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openfootapi_probe] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f084c5cc0>
module_name = 'openfooty.openfootapi_probe'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_probe] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e1')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f085879a0>
module_name = 'openfooty.openligadb_probe'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_contamination_probe] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e2')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0857ab30>
module_name = 'openfooty.openligadb_contamination_probe'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_fifa_penalty_detail_audit] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e3')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0857b310>
module_name = 'openfooty.openligadb_fifa_penalty_detail_audit'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_match_detail_audit] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e4')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0857baf0>
module_name = 'openfooty.openligadb_match_detail_audit'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_stale_status_probe] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e5')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f08578440>
module_name = 'openfooty.openligadb_stale_status_probe'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_team_id_provenance] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e6')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f085787c0>
module_name = 'openfooty.openligadb_team_id_provenance'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
_ test_global_off_blocks_every_existing_provider_transport[openfooty.adapters.openligadb] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_global_off_blocks_every_e7')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f08579b70>
module_name = 'openfooty.adapters.openligadb'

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
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:196: Failed
____ test_openfootapi_disallowed_operation_blocks_before_provider_transport ____

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openfootapi_disallowed_op0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0867ba10>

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
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:275: Failed
_ test_source_workflow_gate_expression_is_valid_and_has_expected_operations[qualify-11footy-release.yml-required_operations2] _

workflow_name = 'qualify-11footy-release.yml'
required_operations = ('qualification',)

    @pytest.mark.parametrize(
        ("workflow_name", "required_operations"),
        [
            ("qualify-openfootapi.yml", ("qualification",)),
            ("qualify-openligadb.yml", ("qualification",)),
            ("qualify-11footy-release.yml", ("qualification",)),
            ("collect-football-data.yml", ("quarantine_collection", "reconciliation")),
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
        assert len(gate_lines) == 1, workflow_name
        expression = gate_lines[0].split("enabled = ", 1)[1]
>       ast.parse(expression, mode="eval")

tests/test_source_switch_runtime.py:322: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

source = 'bool(', filename = '<unknown>', mode = 'eval', type_comments = False
feature_version = -1, optimize = -1

    def parse(source, filename='<unknown>', mode='exec', *,
              type_comments=False, feature_version=None, optimize=-1):
        """
        Parse the source into an AST node.
        Equivalent to compile(source, filename, mode, PyCF_ONLY_AST).
        Pass type_comments=True to get back type comments where the syntax allows.
        """
        flags = PyCF_ONLY_AST
        if optimize > 0:
            flags |= PyCF_OPTIMIZED_AST
        if type_comments:
            flags |= PyCF_TYPE_COMMENTS
        if feature_version is None:
            feature_version = -1
        elif isinstance(feature_version, tuple):
            major, minor = feature_version  # Should be a 2-tuple.
            if major != 3:
                raise ValueError(f"Unsupported major version: {major}")
            feature_version = minor
        # Else it should be an int giving the minor version for 3.x.
>       return compile(source, filename, mode, flags,
                       _feature_version=feature_version, optimize=optimize)
E         File "<unknown>", line 1
E           bool(
E               ^
E       SyntaxError: '(' was never closed

/usr/local/python/3.14.2/lib/python3.14/ast.py:46: SyntaxError
_ test_source_workflow_gate_expression_is_valid_and_has_expected_operations[collect-football-data.yml-required_operations3] _

workflow_name = 'collect-football-data.yml'
required_operations = ('quarantine_collection', 'reconciliation')

    @pytest.mark.parametrize(
        ("workflow_name", "required_operations"),
        [
            ("qualify-openfootapi.yml", ("qualification",)),
            ("qualify-openligadb.yml", ("qualification",)),
            ("qualify-11footy-release.yml", ("qualification",)),
            ("collect-football-data.yml", ("quarantine_collection", "reconciliation")),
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
        assert len(gate_lines) == 1, workflow_name
        expression = gate_lines[0].split("enabled = ", 1)[1]
        ast.parse(expression, mode="eval")
        for operation in required_operations:
>           assert (
                f'"{operation}" in state.get("allowed_operations", [])' in expression
                or f'"{operation}" in state["allowed_operations"]' in expression
                or (
                    operation == "quarantine_collection"
                    and '("quarantine_collection", "reconciliation")' in expression
                )
            ), (workflow_name, operation)
E           AssertionError: ('collect-football-data.yml', 'reconciliation')
E           assert ('"reconciliation" in state.get("allowed_operations", [])' in 'bool(config.get("global", {}).get("enabled", True) and state.get("enabled") and all(operation in state.get("allowed_operations", []) for operation in ("quarantine_collection", "reconciliation")))' or '"reconciliation" in state["allowed_operations"]' in 'bool(config.get("global", {}).get("enabled", True) and state.get("enabled") and all(operation in state.get("allowed_operations", []) for operation in ("quarantine_collection", "reconciliation")))' or ('reconciliation' == 'quarantine_collection'
E             
E             - quarantine_collection
E             + reconciliation))

tests/test_source_switch_runtime.py:324: AssertionError
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_probe-qualification] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f08f14210>
module_name = 'openfooty.openligadb_probe', required_operation = 'qualification'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.adapters.openligadb-quarantine_collection] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate1')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f083d3540>
module_name = 'openfooty.adapters.openligadb'
required_operation = 'quarantine_collection'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_contamination_probe-reconciliation] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate2')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f083d3c40>
module_name = 'openfooty.openligadb_contamination_probe'
required_operation = 'reconciliation'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_fifa_penalty_detail_audit-reconciliation] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate3')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f083d3f50>
module_name = 'openfooty.openligadb_fifa_penalty_detail_audit'
required_operation = 'reconciliation'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_match_detail_audit-reconciliation] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate4')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0847ecf0>
module_name = 'openfooty.openligadb_match_detail_audit'
required_operation = 'reconciliation'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_stale_status_probe-reconciliation] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate5')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0847f460>
module_name = 'openfooty.openligadb_stale_status_probe'
required_operation = 'reconciliation'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
_ test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_team_id_provenance-reconciliation] _

tmp_path = PosixPath('/tmp/pytest-of-codespace/pytest-2/test_openligadb_operation_gate6')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7e0f0847fd20>
module_name = 'openfooty.openligadb_team_id_provenance'
required_operation = 'reconciliation'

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
        payload["sources"]["openligadb"]["allowed_operations"].remove(required_operation)
        config.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(source_control, "CONFIG_PATH", config)
        provider_calls = []
    
        def transport(*args, **kwargs):
            provider_calls.append((args, kwargs))
            return _Response()
    
        if module_name == "openfooty.openligadb_probe":
            monkeypatch.setattr(module, "urlopen", transport)
            call = lambda: module.fetch_json("/getavailableleagues/2026")
        else:
            call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    
>       with pytest.raises(source_control.SourceControlError) as error:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE SourceControlError

tests/test_source_switch_runtime.py:367: Failed
=========================== short test summary info ============================
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openfootapi_probe-openfootapi]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openligadb_probe-openligadb]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openligadb_contamination_probe-openligadb]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openligadb_fifa_penalty_detail_audit-openligadb]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openligadb_match_detail_audit-openligadb]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openligadb_stale_status_probe-openligadb]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.openligadb_team_id_provenance-openligadb]
FAILED tests/test_source_switch_runtime.py::test_off_switch_prevents_provider_transport_call[openfooty.adapters.openligadb-openligadb]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openfootapi_probe]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_probe]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_contamination_probe]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_fifa_penalty_detail_audit]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_match_detail_audit]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_stale_status_probe]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.openligadb_team_id_provenance]
FAILED tests/test_source_switch_runtime.py::test_global_off_blocks_every_existing_provider_transport[openfooty.adapters.openligadb]
FAILED tests/test_source_switch_runtime.py::test_openfootapi_disallowed_operation_blocks_before_provider_transport
FAILED tests/test_source_switch_runtime.py::test_source_workflow_gate_expression_is_valid_and_has_expected_operations[qualify-11footy-release.yml-required_operations2]
FAILED tests/test_source_switch_runtime.py::test_source_workflow_gate_expression_is_valid_and_has_expected_operations[collect-football-data.yml-required_operations3]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_probe-qualification]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.adapters.openligadb-quarantine_collection]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_contamination_probe-reconciliation]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_fifa_penalty_detail_audit-reconciliation]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_match_detail_audit-reconciliation]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_stale_status_probe-reconciliation]
FAILED tests/test_source_switch_runtime.py::test_openligadb_operation_gate_blocks_before_provider_transport[openfooty.openligadb_team_id_provenance-reconciliation]
26 failed, 162 passed in 1.63s
- Exit code: 1

### ruff
- Command: E731 Do not assign a `lambda` expression, use a `def`
   --> tests/test_source_switch_runtime.py:363:9
    |
361 |     if module_name == "openfooty.openligadb_probe":
362 |         monkeypatch.setattr(module, "urlopen", transport)
363 |         call = lambda: module.fetch_json("/getavailableleagues/2026")
    |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
364 |     else:
365 |         call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    |
help: Rewrite `call` as a `def`
    |
362 |         monkeypatch.setattr(module, "urlopen", transport)
    -         call = lambda: module.fetch_json("/getavailableleagues/2026")
363 +         def call():
364 +             return module.fetch_json("/getavailableleagues/2026")
365 |     else:
    |
note: This is an unsafe fix and may change runtime behavior

E731 Do not assign a `lambda` expression, use a `def`
   --> tests/test_source_switch_runtime.py:365:9
    |
363 |         call = lambda: module.fetch_json("/getavailableleagues/2026")
364 |     else:
365 |         call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
    |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
366 |
367 |     with pytest.raises(source_control.SourceControlError) as error:
    |
help: Rewrite `call` as a `def`
    |
364 |     else:
    -         call = lambda: module.fetch_json("/getavailableleagues/2026", opener=transport)
365 +         def call():
366 +             return module.fetch_json("/getavailableleagues/2026", opener=transport)
367 |
    |
note: This is an unsafe fix and may change runtime behavior

Found 2 errors.
2 unsafe fixes available with `--fix --unsafe-fixes`.
- Exit code: 1

## Overall result
- **FAIL** — at least one check failed; inspect the matching log.

Full logs are in this directory.
