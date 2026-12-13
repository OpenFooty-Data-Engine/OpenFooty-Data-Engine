from pathlib import Path


def test_goal_capture_artifact_path_uses_github_expression_not_shell_variable():
    workflow = Path(".github/workflows/goal-api-multicomp-fixture-capture.yml").read_text()
    artifact_step = workflow.split("      - name: Upload raw responses, hashes and reports", 1)[1]

    assert "path: data/goal_api_trials/multi_competition/${{ github.run_id }}/" in artifact_step
    assert "path: data/goal_api_trials/multi_competition/$GITHUB_RUN_ID/" not in artifact_step
    assert "if-no-files-found: error" in artifact_step


def test_goal_capture_collection_and_artifact_share_the_same_run_directory():
    workflow = Path(".github/workflows/goal-api-multicomp-fixture-capture.yml").read_text()

    assert '--output-dir "data/goal_api_trials/multi_competition/$GITHUB_RUN_ID"' in workflow
    assert 'REPORT="data/goal_api_trials/multi_competition/$GITHUB_RUN_ID/report.md"' in workflow
    assert "path: data/goal_api_trials/multi_competition/${{ github.run_id }}/" in workflow
