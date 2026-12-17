from pathlib import Path

import pytest

from openfooty.adapters.openfootball_text import OpenFootballTextAdapter
from openfooty.adapters.openfootball_text_git import OpenFootballTextGitSource


def _parse(text):
    return OpenFootballTextAdapter().parse_season(
        text,
        competition_id="test-league",
        competition_name="Test League",
        country="Testland",
        season_id="test-league:2026-27",
        season_start_year=2026,
        source_url="https://raw.githubusercontent.com/openfootball/europe/master/test/2026-27_test.txt",
        retrieved_at_utc="2026-11-18T10:00:00Z",
    )


def test_parses_completed_and_unknown_fixtures_without_imputing_scores():
    parsed = _parse(
        "= Test League 2026/27\n"
        "▪ Matchday 1\n"
        "  Fri Aug 21 2026\n"
        "    20:45  Home FC  v Away FC  2-1 (1-0)\n"
        "  Sat Aug 22\n"
        "    15:00  Third FC v Fourth FC\n"
    )

    assert len(parsed["fixtures"]) == 2
    assert parsed["fixtures"][0]["status"] == "completed"
    assert parsed["fixtures"][1]["status"] == "unknown"
    assert len(parsed["results"]) == 1
    assert parsed["results"][0]["home_score"] == "2"
    assert parsed["results"][0]["half_time_away_score"] == "0"
    assert parsed["fixtures"][0]["source_record_id"] == ""
    assert len(parsed["fixtures"][0]["record_hash"]) == 64
    assert parsed["fixtures"][1]["kickoff_date"] == "2026-08-22"
    assert parsed["fixtures"][1]["kickoff_time_local"] == "15:00"
    assert parsed["fixtures"][0]["source_record_id"] == ""
    assert len(parsed["fixtures"][0]["record_hash"]) == 64
    assert parsed["results"][0]["source_record_id"] == ""
    assert parsed["results"][0]["record_hash"] == parsed["fixtures"][0]["record_hash"]


def test_parses_score_between_home_and_away_team_names():
    parsed = _parse(
        "▪ 1st Phase - 1\n"
        "  Fri Jul 31 2026\n"
        "    20:00   Dundee United  1-1 (1-0)  Rangers\n"
        "  Sat Aug 1\n"
        "    15:00   Falkirk  0-2 (0-1)  St. Mirren\n"
        "    17:30   Aberdeen  2-1 (0-1)  Heart of Midlothian\n"
    )
    assert len(parsed["fixtures"]) == 3
    assert len(parsed["results"]) == 3
    assert parsed["fixtures"][0]["home_team_id"] in {
        row["team_id"] for row in parsed["teams"] if row["name"] == "Dundee United"
    }
    assert parsed["results"][0]["home_score"] == "1"
    assert parsed["results"][0]["away_score"] == "1"
    assert parsed["results"][0]["half_time_home_score"] == "1"
    assert parsed["results"][0]["half_time_away_score"] == "0"



def test_parses_explicit_utc_offset_without_treating_it_as_a_team_name():
    parsed = _parse(
        "▪ Matchday 1\n"
        "  Sat Aug 22 2026\n"
        "    18:00 UTC-6 Home FC v Away FC\n"
    )
    fixture = parsed["fixtures"][0]
    assert fixture["kickoff_time_local"] == "18:00"
    assert fixture["kickoff_timezone"] == "UTC-6"
    assert parsed["teams"][0]["source_record_id"] == ""
    assert all(len(team["record_hash"]) == 64 for team in parsed["teams"])

def test_infers_year_rollover_when_source_omits_year():
    parsed = _parse(
        "▪ Matchday 1\n"
        "  Fri Dec 25 2026\n"
        "    12:00  Winter FC v Holiday FC\n"
        "  Sat Jan 2\n"
        "    12:00  New Year FC v January FC\n"
    )
    assert [row["kickoff_date"] for row in parsed["fixtures"]] == [
        "2026-12-25", "2027-01-02"
    ]


def test_parses_score_without_half_time_score_and_keeps_provenance():
    parsed = _parse(
        "▪ Final\n"
        "  Sun May 2 2027\n"
        "    18:00  Home FC v Away FC  1-0 @ City Stadium\n"
    )
    fixture = parsed["fixtures"][0]
    result = parsed["results"][0]
    assert fixture["venue"] == "City Stadium"
    assert result["home_score"] == "1"
    assert result["half_time_home_score"] == ""
    assert fixture["source_id"] == "openfootball_football_txt"
    assert fixture["source_record_id"] == ""
    assert len(fixture["record_hash"]) == 64
    assert fixture["source_url"].startswith("https://raw.githubusercontent.com/openfootball/")


def test_rejects_empty_or_unparseable_content():
    with pytest.raises(ValueError):
        _parse("   ")
    with pytest.raises(ValueError):
        _parse("No fixture rows here")


@pytest.mark.parametrize("repository", [
    "attacker/world",
    "openfootball/../secrets",
    "openfootball/world.git/../../private",
])
def test_repository_allowlist_rejects_other_paths(repository):
    with pytest.raises(ValueError):
        OpenFootballTextGitSource.validate_repository(repository)


@pytest.mark.parametrize("path", [
    "../secret.txt",
    "/absolute/file.txt",
    "season/../../secret.txt",
    "season/matches.json",
])
def test_source_path_validation_rejects_unsafe_or_wrong_format(path):
    with pytest.raises(ValueError):
        OpenFootballTextGitSource.validate_path(path)


def test_source_url_is_raw_file_url():
    assert OpenFootballTextGitSource.source_url(
        "openfootball/europe", "france/2026-27_fr1.txt"
    ) == (
        "https://raw.githubusercontent.com/openfootball/europe/master/"
        "france/2026-27_fr1.txt"
    )


def test_candidate_catalogue_contains_only_cc0_quarantined_entries():
    from openfooty.football_txt_catalogue import load_text_competitions

    config = Path(__file__).resolve().parents[1] / "config" / "openfootball_text_candidates.toml"
    catalogue = load_text_competitions(config)
    assert catalogue["source_family_id"] == "openfootball"
    assert len(catalogue["competitions"]) == 5
    assert {item["licence"] for item in catalogue["competitions"]} == {"CC0-1.0"}
    assert {item["status"] for item in catalogue["competitions"]} == {"candidate"}


def test_file_freshness_uses_full_git_history_for_path_specific_commit(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    checkout = cache / "openfootball-europe"
    (checkout / ".git").mkdir(parents=True)
    source = OpenFootballTextGitSource(cache)
    calls = []
    responses = iter([
        "true",
        "",
        "2026-09-21T10:36:00+00:00",
    ])

    def fake_git(arguments):
        calls.append(arguments)
        return next(responses)

    monkeypatch.setattr(source, "_git", fake_git)
    modified = source.file_last_commit_at(
        "openfootball/europe", "france/2026-27_fr1.txt", ref="master"
    )
    assert modified == "2026-09-21T10:36:00+00:00"
    assert any("--unshallow" in call for call in calls)
    assert calls[-1][-2:] == ["--", "france/2026-27_fr1.txt"]


def test_catalogue_retains_non_cc0_licence_as_provenance_under_adp08(tmp_path):
    from openfooty.football_txt_catalogue import load_text_competitions

    config = tmp_path / "catalogue.toml"
    config.write_text(
        "\n".join(
            [
                'source_family_id = "openfootball"',
                'source_id = "openfootball_football_txt"',
                'ref = "master"',
                "freshness_max_age_days = 7",
                "[[competitions]]",
                'competition_id = "example-league"',
                'name = "Example League"',
                'country = "Example"',
                'season_id = "example-league:2026-27"',
                "season_start_year = 2026",
                'repository = "openfootball/europe"',
                'path = "example/2026-27_example.txt"',
                'licence = "CC-BY-4.0"',
                'status = "candidate"',
                "expected_match_count = 12",
            ]
        ),
        encoding="utf-8",
    )
    catalogue = load_text_competitions(config)
    assert catalogue["competitions"][0]["licence"] == "CC-BY-4.0"
