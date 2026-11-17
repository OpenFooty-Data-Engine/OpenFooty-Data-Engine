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
