from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def _workflow(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def test_open_matchday_snapshot_baseline_requires_successful_diff():
    workflow_path = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/collect-open-matchday-quarantine.yml"
    )
    text = workflow_path.read_text(encoding="utf-8")
    assert "id: diff" in text
    assert text.count("steps.diff.outcome == 'success'") == 2


def test_openfootapi_probe_is_manual_only_per_run_gated_and_does_not_retain_raw_artifacts() -> None:
    text = _workflow("qualify-openfootapi.yml")
    assert "config/source_controls.json" in text
    assert '"openfootapi"' in text
    assert "workflow_dispatch:" in text
    assert "schedule:" not in text
    assert "pull_request:" not in text
    assert "inputs.confirm_18_plus" in text
    assert "OPENFOOTAPI_PR_ATTESTATION" not in text
    assert "vars.OPENFOOTAPI_18_PLUS_CONFIRMED" not in text
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text
    assert text.index("Enforce OpenFootAPI manual switch and per-run age eligibility") < text.index("Run bounded read-only public-demo target fixture probe")
    assert "Upload raw responses and qualification report" not in text
    assert "data/qualification/openfootapi/" not in text.split("uses: actions/upload-artifact@v4")[-1]
    assert "Publish aggregate-only run summary" in text


def test_openligadb_probe_is_gated_before_network_probe() -> None:
    text = _workflow("qualify-openligadb.yml")
    assert '"openligadb"' in text
    assert "schedule:" not in text
    assert "push:" not in text
    assert "pull_request:" not in text
    assert "workflow_dispatch:" in text
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text
    assert text.index("Enforce OpenLigaDB manual switch") < text.index("Run read-only provider qualification probe")


def test_daily_collection_runs_at_0140_eat_via_utc_cron() -> None:
    text = _workflow("collect-football-data.yml")
    assert "# Daily collection at 01:40 East Africa Time (22:40 UTC previous day)." in text
    assert '    - cron: "40 22 * * *"' in text
    assert "  workflow_dispatch:" in text


def test_all_scheduled_collection_and_quarantine_jobs_use_configured_eat_times() -> None:
    daily_at_0140 = (
        "collect-football-data.yml",
        "collect-sportsevents24-saudi-quarantine.yml",
        "layer4-spl-fantasy-mirror-quarantine.yml",
    )
    for filename in daily_at_0140:
        assert 'cron: "40 22 * * *"' in _workflow(filename), filename

    espn = _workflow("layer4-espn-fixture-quarantine.yml")
    assert 'cron: "30 20 * * 0"' in espn

    football_txt = _workflow("football_txt_qualification.yml")
    assert 'cron: "40 22 * * 0"' in football_txt
    matchday = _workflow("collect-open-matchday-quarantine.yml")
    assert 'cron: "40 22 * * 0"' in matchday
    assert 'cron: "40 22 * * 3"' in matchday

    sunday_probe = _workflow("qualify-openligadb.yml")
    assert "schedule:" not in sunday_probe
    assert "workflow_dispatch:" in sunday_probe
    wyscout = _workflow("wyscout-figshare-metadata-audit.yml")
    assert 'cron: "40 22 * * 0"' in wyscout


def test_daily_collection_keeps_openfootball_independent_and_gates_openligadb() -> None:
    text = _workflow("collect-football-data.yml")
    assert "Collect configured OpenFootball competitions\n        if: steps.openfootball_gate.outputs.enabled == 'true'\n        run:" in text
    assert "Poll and collect OpenLigaDB provider observations\n        # Run independently even if OpenFootball retrieval or promotion failed earlier.\n        if: always() && steps.openligadb_gate.outputs.enabled == 'true'" in text
    assert "allowed_operations" not in text
    assert 'and "reconciliation" in state.get("allowed_operations", [])' not in text
    assert "Process collected OpenLigaDB observations" not in text
    assert "openfooty audit-openligadb" not in text
    assert "--source-id openligadb --operation quarantine_collection" in text


def test_all_openligadb_live_audit_workflows_are_gated() -> None:
    cases = {
        "audit-openligadb-contamination.yml": "Run read-only single-match provenance comparison",
        "audit-openligadb-match-85382.yml": "Run read-only repeated endpoint audit",
        "audit-openligadb-stale-status.yml": "Re-fetch the ten provider-native match IDs",
        "audit-openligadb-team-id-provenance.yml": "Run read-only cross-competition roster audit",
    }
    for filename, network_step in cases.items():
        text = _workflow(filename)
        assert '"openligadb"' in text, filename
        assert "if: steps.source_gate.outputs.enabled == 'true'" in text, filename
        assert text.index("Enforce OpenLigaDB manual switch") < text.index(network_step), filename


def test_11footy_release_workflow_checks_switch_before_download() -> None:
    text = _workflow("qualify-11footy-release.yml")
    assert '"11footy"' in text
    assert text.index("Read 11footy manual source switch") < text.index("Download original release assets")
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text


def test_fifa_penalty_audit_is_gated_by_openligadb_switch() -> None:
    text = _workflow("audit-fifa-penalty-details.yml")
    assert '"openligadb"' in text
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text
    assert text.index("Enforce OpenLigaDB manual switch") < text.index(
        "Retrieve source-native result types and four penalty match details"
    )



def test_11footy_release_download_and_metadata_use_runtime_gate_helpers() -> None:
    text = _workflow("qualify-11footy-release.yml")
    assert "python -m openfooty.elevenfooty_release download" in text
    assert "python -m openfooty.elevenfooty_release metadata" in text
    assert "curl --fail" not in text
    assert "urllib.request.urlopen" not in text


def test_candidate_source_workflow_checks_both_switches_before_probe() -> None:
    text = _workflow("qualify-candidate-source.yml")
    assert "global" in text
    assert "source.get(\"enabled\")" in text
    assert "qualification" in text
    assert text.index("Enforce global, provider and manual quota switches") < text.index(
        "Run bounded read-only qualification probe"
    )
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text


def test_candidate_live_smoke_workflow_is_switch_gated_and_bounded() -> None:
    text = _workflow("candidate-source-live-smoke.yml")
    assert "statsbomb" in text and "openplay" in text
    assert "open-matchday" in text and "worldcup26" in text
    assert "global" in text and "source.get(\"enabled\")" in text
    assert text.index("Enforce global and individual source switches") < text.index(
        "Probe bounded live metadata and data samples"
    )
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text


def test_incomplete_qualification_can_be_recorded_without_promoting_data() -> None:
    cli = (ROOT / "src" / "openfooty" / "cli.py").read_text(encoding="utf-8")
    assert '"--allow-incomplete"' in cli
    assert "qualification remains incomplete" in cli
    assert "no data was promoted" in cli

def test_11footy_workflow_pull_request_path_is_forced_off_and_dispatch_defaults_off() -> None:
    text = _workflow("qualify-11footy-release.yml")
    assert "pull_request:" in text
    assert 'RUN_MODE: ${{ inputs.run_mode || \'off\' }}' in text
    assert 'default: "off"' in text
    assert 'os.environ["EVENT_NAME"] != "pull_request"' in text
    assert 'os.environ["RUN_MODE"] == "on"' in text
    assert "provider_requests_sent=0" in text
    assert "  push:" in text
    assert "branches: [feature/11footy-epl-parser]" in text


def test_p0_workflows_support_configurable_self_hosted_runner_without_fork_exposure() -> None:
    tests = _workflow("tests.yml")
    release = _workflow("qualify-11footy-release.yml")
    for workflow in (tests, release):
        assert "OPENFOOTY_RUNNER_LABELS" in workflow
        assert "fromJSON(" in workflow
        assert "github.event.pull_request.head.repo.full_name != github.repository" in workflow
    assert "EVENT_NAME: ${{ github.event_name }}" in tests
    assert "REF_NAME: ${{ github.ref }}" in tests
    assert 'if: always()' in tests
    assert 'EVENT_NAME" != "push"' in tests
    assert "11footy qualification mode:" in release
    assert "provider_requests_sent=0" in release


def test_live_smoke_records_known_unavailable_sources_as_incomplete_without_blocking_matrix() -> None:
    text = _workflow("candidate-source-live-smoke.yml")
    assert 'if [ "$SOURCE_ID" = "openplay" ] || [ "$SOURCE_ID" = "worldcup26" ]; then' in text
    assert 'openfooty qualify-candidate-source "$SOURCE_ID" --output-dir "data/qualification/$SOURCE_ID" --allow-incomplete' in text


def test_candidate_live_smoke_is_not_duplicated_in_main_tests_workflow() -> None:
    tests = _workflow("tests.yml")
    live = _workflow("candidate-source-live-smoke.yml")
    assert "candidate-source-smoke:" not in tests
    assert 'if [ "$SOURCE_ID" = "openplay" ] || [ "$SOURCE_ID" = "worldcup26" ]; then' in live
    assert 'openfooty qualify-candidate-source "$SOURCE_ID" --output-dir "data/qualification/$SOURCE_ID" --allow-incomplete' in live


def test_openfootball_collection_checks_global_and_individual_switch_before_network() -> None:
    text = _workflow("collect-football-data.yml")
    assert 'state = config["sources"]["openfootball"]' in text
    assert "allowed_operations" not in text
    assert "config.get(\"global\", {}).get(\"enabled\", True)" in text
    assert text.index("Enforce OpenFootball source switch") < text.index(
        "Collect configured OpenFootball competitions"
    )
    assert "if: steps.openfootball_gate.outputs.enabled == 'true'" in text


def test_openfootball_cli_collection_commands_enforce_runtime_source_switch() -> None:
    cli = (ROOT / "src" / "openfooty" / "cli.py").read_text(encoding="utf-8")
    assert 'require_source_operation("openfootball", "collection")' in cli
    assert 'require_source_operation("openfootball", "quarantine_collection")' not in cli


def test_openfootball_source_is_registered_in_both_controls_and_capability_matrix() -> None:
    import json

    controls = json.loads((ROOT / "config" / "source_controls.json").read_text())
    matrix = json.loads((ROOT / "docs" / "source_capability_matrix.v2.json").read_text())
    assert controls["sources"]["openfootball"]["enabled"] is True
    assert "allowed_operations" not in controls["sources"]["openfootball"]
    row = next(item for item in matrix["sources"] if item["source_id"] == "openfootball")
    assert "allowed_operations" not in row["control"] and "allowed_operations" not in controls["sources"]["openfootball"]



def test_manual_switch_workflow_exposes_every_configured_source() -> None:
    import json

    controls = json.loads(
        (ROOT / "config" / "source_controls.json").read_text(encoding="utf-8")
    )
    text = _workflow("manual-source-switch.yml")
    options = text.split("        options:", 1)[1].split("      state:", 1)[0]
    for source_id in controls["sources"]:
        assert f"- {source_id}" in options, source_id



def test_global_master_switch_description_is_explicit() -> None:
    workflow = _workflow("manual-source-switch.yml")
    assert "source or the global network-retrieval switch" in workflow


def test_manual_switch_workflow_exposes_openfootball_source() -> None:
    text = _workflow("manual-source-switch.yml")
    assert "          - openfootball" in text
    assert "          - all-sources" in text


def test_manual_switch_workflow_keeps_capability_matrix_in_sync() -> None:
    text = _workflow("manual-source-switch.yml")
    assert "Sync source capability matrix control snapshot" in text
    assert 'state = controls["sources"][row["source_id"]]' in text
    assert "git add config/source_controls.json docs/source_capability_matrix.v2.json" in text


def test_disabled_provider_workflows_write_machine_readable_skip_records() -> None:
    cases = {
        "qualify-candidate-source.yml": "--source-id \"$SOURCE_ID\" --operation qualification",
        "qualify-openligadb.yml": "--source-id openligadb --operation qualification",
        "qualify-openfootapi.yml": "data/source-switch-skips/openfootapi-qualification.json",
        "qualify-11footy-release.yml": "--source-id 11footy --operation qualification",
        "collect-football-data.yml": "--source-id openfootball --operation collection",
    }
    for filename, command in cases.items():
        text = _workflow(filename)
        if filename == "qualify-openfootapi.yml":
            assert command in text, filename
            assert "SKIPPED_18_PLUS_ELIGIBILITY_NOT_CONFIRMED" in text
        else:
            assert "openfooty.source_skip_records" in text, filename
            assert command in text, filename
        assert "provider_requests_attempted" not in text or "source-switch-skips" in text


def test_daily_collection_uploads_machine_readable_skip_records_for_both_sources() -> None:
    text = _workflow("collect-football-data.yml")
    assert "--source-id openfootball --operation collection" in text
    assert "--source-id openligadb --operation quarantine_collection" in text
    assert "Upload machine-readable source-switch skip records" in text
    assert "data/source-switch-skips/*.json" in text


def test_individual_qualification_workflows_upload_skip_records_when_disabled() -> None:
    for filename, artifact in (
        ("qualify-openligadb.yml", "openligadb-switch-skip-"),
        ("qualify-openfootapi.yml", "openfootapi-switch-skip-"),
        ("qualify-11footy-release.yml", "11footy-switch-skip-"),
    ):
        text = _workflow(filename)
        assert artifact in text, filename
        assert "if: always() && steps.source_gate.outputs.enabled != 'true'" in text, filename


def test_all_openligadb_audit_switch_off_paths_write_skip_records() -> None:
    workflows = (
        "audit-openligadb-contamination.yml",
        "audit-openligadb-match-85382.yml",
        "audit-openligadb-stale-status.yml",
        "audit-openligadb-team-id-provenance.yml",
        "audit-fifa-penalty-details.yml",
    )
    for filename in workflows:
        text = _workflow(filename)
        assert "--source-id openligadb --operation reconciliation" in text, filename
        assert "Upload machine-readable switch skip record" in text, filename
        assert "data/source-switch-skips/*.json" in text, filename


def test_candidate_live_smoke_uploads_machine_readable_skip_record() -> None:
    text = _workflow("candidate-source-live-smoke.yml")
    assert "openfooty.source_skip_records" in text
    assert "Upload machine-readable switch skip record" in text
    assert "data/source-switch-skips/*.json" in text


def test_skip_record_helper_is_shared_by_source_workflows() -> None:
    helper = (ROOT / "src" / "openfooty" / "source_skip_records.py").read_text(encoding="utf-8")
    assert '"provider_requests_attempted": 0' in helper
    assert "GLOBAL_SWITCH_OFF" in helper
    assert "SOURCE_SWITCH_OFF" in helper
    assert "SOURCE_STATUS_HELD" not in helper
    assert "refusing to write a false skip record" in helper


def test_openligadb_quarantine_collector_does_not_run_on_pull_request_updates() -> None:
    text = _workflow("collect-openligadb.yml")
    assert "schedule:" not in text
    assert "workflow_dispatch:" in text
    assert "pull_request:" not in text
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text
    assert text.index("Check OpenLigaDB source switch before any request") < text.index("Collect 2026/27 competitions into quarantine")
    assert "Record retired source skip" in text
    collector = (ROOT / "src" / "openfooty" / "openligadb.py").read_text(encoding="utf-8")
    assert "require_source_operation" in collector
    assert 'SOURCE_ID = "openligadb"' in collector
    assert 'source_control.require_source_operation(SOURCE_ID, "quarantine_collection"' in collector


def test_voetbalinbelgie_collection_is_disabled_until_publisher_permission() -> None:
    import json

    text = _workflow("collect-voetbalinbelgie.yml")
    assert "schedule:" not in text
    assert "workflow_dispatch:" in text
    assert "pull_request:" not in text
    collector = (ROOT / "src" / "openfooty" / "voetbalinbelgie.py").read_text(encoding="utf-8")
    assert "source_control.require_source_operation(" in collector
    assert 'SOURCE_ID, "quarantine_collection"' in collector

    controls = json.loads((ROOT / "config" / "source_controls.json").read_text())
    source = controls["sources"]["voetbalinbelgie"]
    assert source["enabled"] is False
    assert source["status"] == "ASSESSMENT_REQUIRED"
    assert "allowed_operations" not in source
    assert "dedicated API key" in source["notes"]


def test_sportsapipro_freshness_workflow_is_manual_only_and_switch_gated() -> None:
    text = _workflow("sportsapipro-freshness.yml")
    assert "schedule:" not in text
    assert "workflow_dispatch:" in text
    assert 'config["sources"]["sportsapipro"]' in text
    assert "allowed_operations" not in text
    assert text.index("Enforce global and SportsAPI Pro source switches") < text.index(
        "Capture full current schedule snapshot"
    )
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text
    assert "source_skip_records --source-id sportsapipro --operation qualification" in text
    assert "sportsapipro-freshness-${{ github.run_id }}" in text


def test_sportsapipro_match_detail_probe_is_manual_only_and_switch_gated() -> None:
    text = _workflow("sportsapipro-match-detail-probe.yml")
    assert "schedule:" not in text
    assert "workflow_dispatch:" in text
    assert 'cron: "30 11 * * *"' not in text
    assert "require_source_operation(\"sportsapipro\", \"qualification\")" in text
    assert "if: steps.source_gate.outputs.enabled == 'true'" in text
    assert "--max-requests 40" in text
    assert "actions: read" in text
    assert "sportsapipro-stratified-fixture-sample-" in text
    assert "sportsapipro-match-detail-probe-" in text


def test_sportsapipro_status_does_not_veto_public_source_uses() -> None:
    import json

    controls = json.loads((ROOT / "config" / "source_controls.json").read_text())
    matrix = json.loads((ROOT / "docs" / "source_capability_matrix.v2.json").read_text())
    source = controls["sources"]["sportsapipro"]
    row = next(item for item in matrix["sources"] if item["source_id"] == "sportsapipro")
    assert source["enabled"] is True
    assert source["status"] == "QUARANTINE_ONLY"
    assert source["activity_permissions"]["quarantine_retention"] is True
    assert source["activity_permissions"]["training"] is True
    assert source["activity_permissions"]["prediction"] is True
    assert source["activity_permissions"]["redistribution"] is False
    assert source["activity_permissions"]["commercial_use"] is False
    assert row["control"]["enabled"] is True
    assert row["control"]["status"] == "QUARANTINE_ONLY"
    assert row["control"]["activity_permissions"] == source["activity_permissions"]
    assert row["control"]["rights_status"] == source["rights_status"]


def test_manual_sportsapipro_qualification_requires_explicit_quota_override() -> None:
    text = _workflow("qualify-candidate-source.yml")
    assert "allow_quota_override" in text
    assert "MANUAL_DISPATCH_DEFAULT_OFF" in text
    assert "ALLOW_QUOTA_OVERRIDE" in text
    assert "--forced-reason MANUAL_DISPATCH_DEFAULT_OFF" in text


def test_offline_identity_and_audit_changes_do_not_launch_live_source_jobs() -> None:
    import re

    text = _workflow("tests.yml")
    match = re.search(r"if grep -Eq '([^']+)' changed-files\.txt; then", text)
    assert match, "Live source-change gate must use an explicit source-path allowlist"
    allowlist = re.compile(match.group(1))

    # Provider implementation and season/catalogue configuration changes may run bounded live checks.
    # Source-switch state changes are offline-only so turning a provider OFF never starts another probe.
    assert allowlist.search("src/openfooty/candidate_source_probes.py")
    assert allowlist.search("src/openfooty/openligadb_probe.py")
    assert allowlist.search("src/openfooty/adapters/openligadb.py")
    assert allowlist.search("config/openfootball_competitions.toml")

    # Offline-only changes must never consume provider quota on a main-branch push.
    for path in (
        "src/openfooty/identity_resolution.py",
        "src/openfooty/fixture_verification.py",
        "src/openfooty/replicated_stratified_sample.py",
        "src/openfooty/public_evidence_sample_filter.py",
        "tests/test_identity_resolution.py",
        "docs/layer9.md",
        "config/source_controls.json",
    ):
        assert not allowlist.search(path), path


def test_collection_diagnostics_publish_append_only_to_dedicated_branch():
    workflow = _workflow("collect-football-data.yml")
    assert "permissions:\n  contents: write" in workflow
    assert "id: run_report" in workflow
    assert "id: run_report_publication" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "steps.run_report.outcome == 'success'" in workflow
    assert "diagnostics-reports" in workflow
    assert "git push origin diagnostics-reports" in workflow
    assert "[skip ci]" in workflow
    assert "test ! -e \"$report_dir/run_$report_id.json\"" in workflow
    assert "test ! -e \"$report_dir/run_$report_id.md\"" in workflow
    assert "retention-days: 90" in workflow

def test_espn_snapshot_restore_discovers_attempt_suffixed_artifact_name():
    workflow = _workflow("layer4-espn-fixture-quarantine.yml")
    assert "actions/runs/$PREVIOUS_RUN_ID/artifacts?per_page=100" in workflow
    assert "startswith(\"espn-layer4-fixtures-\")" in workflow
    assert "sort_by(.created_at)" in workflow
    assert 'gh run download "$PREVIOUS_RUN_ID" --name "$PREVIOUS_ARTIFACT_NAME"' in workflow
    assert 'gh run download "$PREVIOUS_RUN_ID" --name "espn-layer4-fixtures-$PREVIOUS_RUN_ID"' not in workflow


def test_live_provider_workflows_do_not_call_sources_from_pull_request_ci():
    for filename in (
        "qualify-openligadb.yml",
        "audit-openligadb-stale-status.yml",
        "football_txt_qualification.yml",
        "11footy-archive-qualification.yml",
    ):
        workflow = _workflow(filename)
        assert "if: github.event_name != 'pull_request'" in workflow, filename


def test_11footy_signature_workflow_uses_publisher_pinned_key_without_claiming_identity():
    workflow = _workflow("qualify-11footy-release.yml")
    assert "config/vesta/dataset-signers" in workflow
    assert "ec2ef14b0d74258d786266e26231bbcbca6d5efb" in workflow
    assert "VALID_AGAINST_PUBLISHER_DECLARED_KEY_UNTRUSTED_IDENTITY" in workflow
    assert "identity is not independently authenticated" in workflow
    assert "FOOTY_11FOOTY_SIGNER_PUBLIC_KEY" in workflow


def test_11footy_qualification_runs_offline_archive_parser_after_retrieval():
    workflow = _workflow("qualify-11footy-release.yml")
    assert "openfooty.elevenfooty_archive" in workflow
    assert "src/openfooty/elevenfooty_archive.py" in workflow

def test_11footy_push_qualification_is_scoped_to_parser_feature_branch():
    workflow = _workflow("qualify-11footy-release.yml")
    assert "branches: [feature/11footy-epl-parser]" in workflow
    assert "github.event_name == 'push' && 'on' || 'off'" in workflow
    assert 'os.environ["EVENT_NAME"] != "pull_request"' in workflow

def test_11footy_workflow_writes_machine_readable_signature_evidence():
    workflow = _workflow("qualify-11footy-release.yml")
    assert "signature_verification.json" in workflow
    assert "signer_identity_independently_authenticated" in workflow
    assert "VALID_AGAINST_PUBLISHER_DECLARED_KEY_UNTRUSTED_IDENTITY" in workflow


def test_football_txt_collector_uses_its_own_source_permission_gate():
    cli = (ROOT / "src" / "openfooty" / "cli.py").read_text(encoding="utf-8")
    start = cli.index('elif args.command == "collect-openfootball-text":')
    end = cli.index('elif args.command == "derive-performance":', start)
    block = cli[start:end]
    assert 'require_source_operation("openfootball_football_txt", "quarantine_collection")' in block
    assert 'require_source_operation("openfootball", "quarantine_collection")' not in block
    assert 'source_permission_snapshot("openfootball_football_txt")' in block
    workflow = _workflow("football_txt_qualification.yml")
    assert "collect-openfootball-text" in workflow
    switch = _workflow("manual-source-switch.yml")
    assert "- openfootball_football_txt" in switch


def test_11footy_offline_scope_audit_is_manual_only_and_uses_retained_artifact():
    text = _workflow("11footy-offline-scope-audit.yml")
    assert "workflow_dispatch:" in text
    assert "pull_request:" not in text
    assert "schedule:" not in text
    assert "push:" not in text
    assert "gh run download" in text
    assert "python -m openfooty.elevenfooty_archive" in text
    assert "Provider network requests: **0**" in text
    assert "retention-days: 90" in text
    assert "curl --fail" not in text


def test_optional_ci_jobs_report_successful_noops_instead_of_skipped_checks():
    text = _workflow("tests.yml")
    assert "offline-fixture-summary:\n    if: always()" in text
    assert "source-change-gate:\n" in text
    assert "source-change-gate:\n    if:" not in text
    assert "source-smoke:\n    if: always()" in text
    assert "football-txt-candidate-smoke:\n    name: Live Football.TXT candidate smoke test\n    if: always()" in text
    assert "no provider requests were made" in text
    assert "needs.source-change-gate.outputs.sources_changed == 'true'" in text
    assert "github.head_ref == 'feature/issue-111-football-txt-adapter'" in text


def test_goal_api_disabled_registry_writes_zero_request_skip_artifact():
    text = _workflow("goal-api-multicomp-fixture-capture.yml")
    gate = text.index("Enforce GOAL API source registration")
    collect = text.index("Collect GOAL API target fixtures into quarantine")
    assert gate < collect
    assert 'config.get("sources", {}).get("goal-api")' in text
    assert 'source.get("enabled") is True' in text
    assert "SKIPPED_SOURCE_NOT_REGISTERED_OR_DISABLED" in text
    assert '"provider_requests_attempted": 0' in text
    assert 'report_dir / "report.json"' in text
    assert 'report_dir / "report.md"' in text
    assert "if-no-files-found: warn" in text


def test_api_ninjas_disabled_registry_skip_is_included_in_uploaded_diagnostics():
    text = _workflow("api-ninjas-daily-fixture-snapshot.yml")
    assert "Enforce explicit API Ninjas quarantine switch" in text
    assert "Enforce authoritative source registry" in text
    assert "if: steps.source_gate.outputs.enabled == 'true' && steps.registry_gate.outputs.enabled == 'true'" in text
    assert '"provider_requests_attempted": 0' in text
    upload = text.split("name: Upload daily fixture snapshot and diagnostics", 1)[1]
    assert "path: diagnostics/" in upload
