from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_both_read_only_response_workflows_validate_and_identify_source_snapshot():
    for filename, response_name in (
        ("prediction-fixture-catalogue.yml", "fixture_catalogue_response.json"),
        ("prediction-fixture-request.yml", "prediction_data_response.json"),
    ):
        workflow = (
            ROOT / ".github" / "workflows" / filename
        ).read_text(encoding="utf-8")
        assert "validate_canonical_fixture_snapshot(\"snapshot/processed\")" in workflow
        assert "SNAPSHOT_ARTIFACT_ID:" in workflow
        assert "SNAPSHOT_ARTIFACT_DIGEST:" in workflow
        assert "SNAPSHOT_HEAD_SHA:" in workflow
        assert f"openfooty.snapshot_provenance --response {response_name}" in workflow


def test_selected_fixture_workflow_fails_closed_when_canonical_validation_fails():
    workflow = (
        ROOT / ".github" / "workflows" / "prediction-fixture-request.yml"
    ).read_text(encoding="utf-8")
    assert 'CANONICAL_VALID: ${{ steps.canonical_validation.outputs.valid }}' in workflow
    assert '|| "${CANONICAL_VALID,,}" != "true"' in workflow
