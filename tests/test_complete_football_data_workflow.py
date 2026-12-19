from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "complete-football-data.yml"


def test_completion_workflow_selects_a_preferred_model_and_bounds_items():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "GEMINI_MODEL: ${{ vars.GEMINI_MODEL || 'gemini-3.5-flash-lite' }}" in text
    assert "COMPLETION_MAX_ITEMS: ${{ github.event.inputs.max_items || '600' }}" in text
    assert "COMPLETION_MAX_REQUESTS: ${{ github.event.inputs.max_requests || '1200' }}" in text
    assert "COMPLETION_MAX_TOKENS: ${{ github.event.inputs.max_tokens || '2000000' }}" in text
    assert 'default: "600"' in text
    assert "COMPLETION_MAX_PER_FIELD: ${{ github.event.inputs.max_per_field || '100' }}" in text
    assert 'default: "100"' in text


def test_completion_workflow_records_and_fails_on_provider_wide_errors():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "completion_worker_errors.json" in text
    assert "Provider-wide investigation failure" in text
    assert 'result["summary"]["processed"] == len(errors)' in text
    assert 'result["summary"]["accepted"] == 0' in text


def test_completion_workflow_discovers_evidence_then_uses_ungrounded_models():
    text = WORKFLOW.read_text(encoding="utf-8")
    discovery = text.index("Discover independent evidence for queued fields")
    probe = text.index("Probe ungrounded Gemini access")
    worker = text.index("Investigate queued fields from supplied evidence")
    assert discovery < probe < worker
    assert "completion_ungrounded_probe.json" in text
    assert "grounding=False" in text
    assert "grounding=True" not in text
    assert "build_grounded_investigator" not in text
    assert "require_supplied_evidence=True" in text
    assert "steps.evidence.outputs.path" in text


def test_completion_workflow_ingests_retained_espn_quarantine_fixtures():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "download layer4-espn-fixture-quarantine.yml espn-layer4-fixtures- quarantine-inputs/espn" in text
    assert "ingest espn espn" in text
    assert "--observation-dir espn=quarantine-inputs/espn" in text


def test_completion_workflow_ingests_highlightly_and_football_data_org_quarantine():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "download collect-highlightly-match-data.yml highlightly-match-data- quarantine-inputs/highlightly" in text
    assert "download free-tier-provider-qualification.yml free-tier-provider-qualification- quarantine-inputs/free-tier" in text
    assert "python -m openfooty.highlightly_ingestion" in text
    assert "--observation-dir highlightly=quarantine-inputs/highlightly/fixtures.json" in text
    assert "--observation-dir football-data-org=quarantine-inputs/football-data-org" in text
    assert "extract-football-data-observations" in text
    assert "openfooty completeness-report" in text
    assert "openfooty prediction-readiness" in text


def test_completion_workflow_ingests_football_data_co_uk_result_observations():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert (
        "download crosscheck-football-data-co-uk.yml football-data-co-uk-crosscheck- "
        "quarantine-inputs/football-data-co-uk" in text
    )
    assert "quarantine-inputs/football-data-co-uk/observations" in text
    assert "--source-id football-data-co-uk" in text


def test_completion_workflow_passes_gemini_configuration_to_probe_and_worker():
    text = WORKFLOW.read_text(encoding="utf-8")
    probe = text[text.index("Probe ungrounded Gemini access"):text.index("Investigate queued fields")]
    worker = text[text.index("Investigate queued fields"):text.index("Upload completion artifacts")]
    for section in (probe, worker):
        assert "GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}" in section
        assert "GEMINI_FREE_MODELS:" in section
        assert "GEMINI_MODEL:" in section


def test_completion_workflow_promotes_all_approved_provider_artifacts():
    text = WORKFLOW.read_text(encoding="utf-8")
    for provider in ("api-ninjas", "goal-api", "sportsapipro", "fpl"):
        assert f"download " in text
        assert f"promote {provider} {provider}" in text
    assert "python -m openfooty.quarantine_provider_ingestion" in text


def test_completion_workflow_refuses_silent_success():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "Enforce completion readiness" in text
    assert "refusing a silent successful run" in text
    assert 'config.get("status") != "READY"' in text
