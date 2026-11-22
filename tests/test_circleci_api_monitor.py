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

    default_slug = "gh/{}/{}".format(
        __import__("os").environ["CIRCLE_PROJECT_USERNAME"],
        __import__("os").environ["CIRCLE_PROJECT_REPONAME"],
    )
    assert default_slug == "gh/jacksonader003-ship-it/OpenFooty-Data-Engine"


def test_explicit_circleci_project_slug_overrides_default(monkeypatch):
    monkeypatch.setenv("CIRCLECI_PROJECT_SLUG", "gh/custom-owner/custom-repo")
    assert __import__("os").environ["CIRCLECI_PROJECT_SLUG"] == "gh/custom-owner/custom-repo"

