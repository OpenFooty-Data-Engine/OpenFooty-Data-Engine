from __future__ import annotations

import base64
import json

from scripts import publish_circleci_reports as publisher


def _write_reports(root):
    (root / "test-results").mkdir()
    (root / "circleci-monitor").mkdir()
    (root / "test-results" / "junit.xml").write_text("<testsuites />")
    (root / "test-results" / "ruff-report.json").write_text("[]")
    (root / "circleci-monitor" / "circleci-status.json").write_text('{"pipeline_count": 1}')
    (root / "circleci-monitor" / "README.md").write_text("# CircleCI report")


def test_main_publishes_all_available_reports_and_metadata_to_ci_reports(
    monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GH_REPORTS_TOKEN", "test-write-token")
    monkeypatch.setenv("CIRCLE_PROJECT_USERNAME", "jacksonader003-ship-it")
    monkeypatch.setenv("CIRCLE_PROJECT_REPONAME", "OpenFooty-Data-Engine")
    monkeypatch.setenv("CIRCLE_SHA1", "abc123def456")
    monkeypatch.setenv("CIRCLE_BRANCH", "test/circleci-response-contract-20261122")
    monkeypatch.setenv("CIRCLE_WORKFLOW_ID", "workflow-123")
    monkeypatch.setenv("CIRCLE_BUILD_NUM", "99")
    _write_reports(tmp_path)

    calls = []

    def fake_api_request(token, method, path, payload=None):
        assert token == "test-write-token"
        calls.append((method, path, payload))
        if method == "GET" and path.endswith("/git/ref/heads/ci-reports"):
            return {"object": {"sha": "branch-sha"}}
        if method == "GET" and "/contents/" in path:
            return {"sha": "existing-file-sha"}
        return {}

    monkeypatch.setattr(publisher, "api_request", fake_api_request)

    assert publisher.main() == 0

    writes = [call for call in calls if call[0] == "PUT"]
    targets = {call[1].split("/contents/", 1)[1] for call in writes}
    assert targets == {
        "latest/junit.xml",
        "latest/ruff-report.json",
        "circleci-monitor/latest/circleci-status.json",
        "circleci-monitor/latest/README.md",
        "latest/run-metadata.json",
    }
    assert all(call[2]["branch"] == "ci-reports" for call in writes)

    metadata_write = next(
        call for call in writes if call[1].endswith("/contents/latest/run-metadata.json")
    )
    metadata = json.loads(
        base64.b64decode(metadata_write[2]["content"]).decode("utf-8")
    )
    assert metadata["repository"] == "jacksonader003-ship-it/OpenFooty-Data-Engine"
    assert metadata["commit"] == "abc123def456"
    assert metadata["branch"] == "test/circleci-response-contract-20261122"
    assert "latest/run-metadata.json" not in metadata["reports"]


def test_main_fails_when_required_junit_report_is_missing(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GH_REPORTS_TOKEN", "test-write-token")
    monkeypatch.setenv("CIRCLE_PROJECT_USERNAME", "jacksonader003-ship-it")
    monkeypatch.setenv("CIRCLE_PROJECT_REPONAME", "OpenFooty-Data-Engine")
    monkeypatch.setenv("CIRCLE_SHA1", "abc123")
    (tmp_path / "test-results").mkdir()

    assert publisher.main() == 1
