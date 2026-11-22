from __future__ import annotations

from urllib.parse import urlparse, parse_qs

from scripts import circleci_api_monitor as monitor


def test_paginated_follows_next_page_token(monkeypatch):
    calls = []

    def fake_get_json(url, token):
        calls.append(url)
        if len(calls) == 1:
            return {"items": [{"id": "first"}], "next_page_token": "next-page"}
        return {"items": [{"id": "second"}]}

    monkeypatch.setattr(monitor, "get_json", fake_get_json)

    items = monitor.paginated(
        "https://circleci.example/api?branch=main", "read-token", "items"
    )

    assert [item["id"] for item in items] == ["first", "second"]
    assert parse_qs(urlparse(calls[1]).query) == {
        "branch": ["main"],
        "page-token": ["next-page"],
    }


def test_failed_step_collection_uses_project_slug_and_returns_only_failed_steps(
    monkeypatch,
):
    calls = []

    def fake_get_json(url, token, *, v1=False):
        calls.append((url, token, v1))
        return {
            "steps": [
                {
                    "actions": [
                        {"name": "install", "status": "success", "exit_code": 0},
                        {"name": "pytest", "status": "failed", "exit_code": 1},
                    ]
                }
            ]
        }

    monkeypatch.setattr(monitor, "get_json", fake_get_json)

    result = monitor.collect_failed_step_names(
        ["gh", "CyGhJa002", "OpenFooty-Data-Engine"], 123, "read-token"
    )

    assert result == [
        {"step": "pytest", "status": "failed", "exit_code": 1}
    ]
    assert calls == [
        (
            "https://circleci.com/api/v1.1/project/gh/CyGhJa002/OpenFooty-Data-Engine/123",
            "read-token",
            True,
        )
    ]


def test_failed_step_collection_is_nonfatal_when_legacy_endpoint_fails(monkeypatch):
    def fail_get_json(url, token, *, v1=False):
        raise RuntimeError("legacy endpoint unavailable")

    monkeypatch.setattr(monitor, "get_json", fail_get_json)

    assert monitor.collect_failed_step_names(
        ["gh", "CyGhJa002", "OpenFooty-Data-Engine"], 123, "read-token"
    ) == []


def test_failed_step_collection_skips_invalid_project_or_missing_job(monkeypatch):
    def unexpected_call(*args, **kwargs):
        raise AssertionError("API should not be called for invalid identifiers")

    monkeypatch.setattr(monitor, "get_json", unexpected_call)

    assert monitor.collect_failed_step_names(["gh", "org"], 123, "read-token") == []
    assert monitor.collect_failed_step_names(
        ["gh", "org", "repo"], None, "read-token"
    ) == []


def test_default_project_slug_uses_current_circleci_repository(monkeypatch):
    monkeypatch.delenv("CIRCLECI_PROJECT_SLUG", raising=False)
    monkeypatch.setenv("CIRCLE_PROJECT_USERNAME", "jacksonader003-ship-it")
    monkeypatch.setenv("CIRCLE_PROJECT_REPONAME", "OpenFooty-Data-Engine")

    assert monitor.project_slug() == "gh/jacksonader003-ship-it/OpenFooty-Data-Engine"


def test_explicit_circleci_project_slug_overrides_repository_metadata(monkeypatch):
    monkeypatch.setenv("CIRCLECI_PROJECT_SLUG", "gh/custom-owner/custom-repo")
    monkeypatch.setenv("CIRCLE_PROJECT_USERNAME", "jacksonader003-ship-it")
    monkeypatch.setenv("CIRCLE_PROJECT_REPONAME", "OpenFooty-Data-Engine")

    assert monitor.project_slug() == "gh/custom-owner/custom-repo"

def test_main_writes_current_repository_pipeline_and_job_statuses(
    monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CIRCLECI_API_TOKEN", "test-read-token")
    monkeypatch.setenv("CIRCLE_PROJECT_USERNAME", "jacksonader003-ship-it")
    monkeypatch.setenv("CIRCLE_PROJECT_REPONAME", "OpenFooty-Data-Engine")
    monkeypatch.setenv("CIRCLE_BRANCH", "test/circleci-response-contract-20261122")
    monkeypatch.delenv("CIRCLECI_PROJECT_SLUG", raising=False)
    monkeypatch.delenv("CIRCLECI_BRANCH", raising=False)

    def fake_get_json(url, token):
        assert token == "test-read-token"
        if "/project/gh/" in url and url.endswith("/pipeline?branch=test%2Fcircleci-response-contract-20261122"):
            return {
                "items": [{
                    "id": "pipeline-1",
                    "number": 42,
                    "state": "created",
                    "created_at": "2026-11-22T12:00:00Z",
                    "vcs": {"revision": "abc123", "branch": "test/circleci-response-contract-20261122"},
                }]
            }
        if "/pipeline/pipeline-1/workflow" in url:
            return {
                "items": [{
                    "id": "workflow-1",
                    "name": "build-and-test",
                    "status": "success",
                    "created_at": "2026-11-22T12:00:01Z",
                    "stopped_at": "2026-11-22T12:01:00Z",
                }]
            }
        if "/workflow/workflow-1/job" in url:
            return {
                "items": [{
                    "id": "job-1",
                    "name": "test",
                    "job_number": 99,
                    "status": "success",
                    "type": "build",
                    "web_url": "https://app.circleci.com/jobs/99",
                }]
            }
        raise AssertionError(f"Unexpected CircleCI API URL: {url}")

    monkeypatch.setattr(monitor, "get_json", fake_get_json)

    assert monitor.main() == 0
    report = __import__("json").loads(
        (tmp_path / "circleci-monitor" / "circleci-status.json").read_text()
    )
    assert report["project_slug"] == "gh/jacksonader003-ship-it/OpenFooty-Data-Engine"
    assert report["branch_filter"] == "test/circleci-response-contract-20261122"
    assert report["pipeline_count"] == 1
    assert report["pipelines"][0]["workflows"][0]["jobs"][0]["status"] == "success"
    assert "Pipeline #42" in (
        tmp_path / "circleci-monitor" / "README.md"
    ).read_text()


def test_main_refuses_to_claim_monitor_success_without_api_token(
    monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CIRCLECI_API_TOKEN", raising=False)

    assert monitor.main() == 2
    assert not (tmp_path / "circleci-monitor" / "circleci-status.json").exists()
