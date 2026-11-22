import pytest

from openfooty.adapters.openfootball_git import OpenFootballGitSource


def test_validate_openfootball_season_path():
    path = OpenFootballGitSource.validate_relative_path("2026-27/en.1.json")
    assert path.as_posix() == "2026-27/en.1.json"


@pytest.mark.parametrize("path", [
    "../secret.json",
    "/absolute/file.json",
    "2026-27/../../secret.json",
    "2026-27/en.1.csv",
])
def test_reject_unsafe_or_unsupported_source_paths(path):
    with pytest.raises(ValueError):
        OpenFootballGitSource.validate_relative_path(path)


def test_source_url_is_a_public_repository_file_link():
    assert OpenFootballGitSource.source_url("2026-27/en.1.json") == (
        "https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json"
    )


def test_git_retrieval_retries_transient_failure_with_bounded_backoff(monkeypatch, tmp_path):
    import subprocess

    calls = []
    delays = []

    def fake_run(command, **kwargs):
        calls.append(command)
        if len(calls) == 1:
            raise subprocess.CalledProcessError(1, command, stderr="temporary network failure")
        return None

    monkeypatch.setattr("openfooty.adapters.openfootball_git.subprocess.run", fake_run)
    source = OpenFootballGitSource(tmp_path, sleeper=delays.append)

    source._run_git(["fetch", "origin", "master"])

    assert len(calls) == 2
    assert delays == [1]


def test_git_retrieval_stops_after_configured_attempts(monkeypatch, tmp_path):
    import subprocess

    calls = []
    delays = []

    def fake_run(command, **kwargs):
        calls.append(command)
        raise subprocess.CalledProcessError(1, command, stderr="network unavailable")

    monkeypatch.setattr("openfooty.adapters.openfootball_git.subprocess.run", fake_run)
    source = OpenFootballGitSource(tmp_path, max_attempts=3, sleeper=delays.append)

    from openfooty.adapters.openfootball_git import SourceFetchError

    with pytest.raises(SourceFetchError, match="after 3 attempts"):
        source._run_git(["clone", "https://example.invalid/repo.git"])

    assert len(calls) == 3
    assert delays == [1, 2]


def test_git_retry_configuration_rejects_zero_attempts(tmp_path):
    with pytest.raises(ValueError, match="at least 1"):
        OpenFootballGitSource(tmp_path, max_attempts=0)
