from __future__ import annotations

import hashlib

from openfooty.reep_v0_identity import (
    build_candidate_report,
    git_blob_sha1,
    normalize_name,
)


def test_normalize_name_handles_accents_ampersands_and_club_suffixes():
    assert normalize_name("AFC Bournemouth") == "bournemouth"
    assert normalize_name("Brighton & Hove Albion FC") == "brighton and hove albion"
    assert normalize_name("Atlético de Madrid CF") == "atletico de madrid"


def test_git_blob_sha1_matches_git_object_format(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_bytes(b"hello")
    expected = hashlib.sha1(b"blob 5\0hello").hexdigest()
    assert git_blob_sha1(path) == expected


def test_build_candidate_report_emits_exact_alias_and_fuzzy_evidence_without_accepting_links():
    teams = [
        {"key_wikidata": "Q1", "name": "Arsenal", "country": "England", "founded": "1886", "stadium": "Emirates", "key_sportmonks": "8", "key_api_football": "42"},
        {"key_wikidata": "Q2", "name": "Brighton and Hove Albion", "country": "England", "founded": "1901", "stadium": "Amex", "key_fbref": "brighton"},
        {"key_wikidata": "Q3", "name": "Manchester United", "country": "England", "founded": "1878", "stadium": "Old Trafford", "key_clubelo": "manchester-united"},
        {"key_wikidata": "Q4", "name": "Real Madrid", "country": "Spain", "founded": "1902", "stadium": "Bernabeu", "key_espn": "86"},
    ]
    names = [
        {"key_wikidata": "Q1", "name": "Arsenal", "alias": "Arsenal Football Club"},
        {"key_wikidata": "Q3", "name": "Manchester United", "alias": "Man Utd"},
    ]
    competitions = [{"reep_id": "RPL", "name": "Premier League", "country": "England", "key_opta": "8"}]
    seasons = [{"reep_id": "RS1", "name": "2026-27", "competition_reep_id": "RPL"}]
    candidates = {
        "source_artifact_sha256": "abc123",
        "rows": [
            {"canonical_team_id": "c1", "legacy_team_id": "l1", "candidate_name": "Arsenal FC", "official_list_name": "Arsenal", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27"},
            {"canonical_team_id": "c2", "legacy_team_id": "l2", "candidate_name": "Man Utd", "official_list_name": "Manchester United", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27"},
            {"canonical_team_id": "c3", "legacy_team_id": "l3", "candidate_name": "Brighton & Hove Albion", "official_list_name": "Brighton and Hove Albion", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27"},
            {"canonical_team_id": "c4", "legacy_team_id": "l4", "candidate_name": "Real Madrid", "official_list_name": "Real Madrid", "competition_id": "es-laliga", "season_id": "es-laliga:2026-27"},
            {"canonical_team_id": "c5", "legacy_team_id": "l5", "candidate_name": "Unknown FC", "official_list_name": "Unknown", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27"},
        ],
    }
    report = build_candidate_report(teams, names, competitions, seasons, candidates, {"meta": {}, "files": {}})
    rows = report["rows"]
    assert rows[0]["candidate_match_status"] == "EXACT_OR_ALIAS_NAME_COUNTRY_CANDIDATE"
    assert rows[0]["candidate_matches"][0]["provider_ids"]["key_sportmonks"] == "8"
    assert rows[1]["candidate_matches"][0]["wikidata_qid"] == "Q3"
    assert rows[2]["candidate_matches"][0]["team_name"] == "Brighton and Hove Albion"
    assert rows[3]["candidate_matches"][0]["country_match"] == "EXACT"
    assert rows[4]["candidate_match_status"] in {"FUZZY_SUGGESTIONS_ONLY", "NO_REEP_V0_MATCH"}
    assert all(not row["provider_link_creation_allowed"] for row in rows)
    assert all(not row["alias_acceptance_allowed"] for row in rows)
    assert all(row["identity_decision"] == "not_reviewed" for row in rows)
    assert report["candidate_source_artifact_sha256"] == "abc123"
    assert report["summary"]["candidate_rows"] == 5
    assert report["summary"]["provider_links_created"] == 0
    assert report["competition_crosswalk_candidates"]["eng-pl"]["candidate_matches"][0]["reep_v0_competition_id"] == "RPL"
    assert report["season_crosswalk_candidates"]["eng-pl:2026-27"]["candidate_matches"][0]["reep_v0_season_id"] == "RS1"


def test_team_aliases_join_by_reep_id_when_wikidata_qid_is_blank():
    teams = [
        {"reep_id": "reep_t1", "key_wikidata": "", "name": "FC Barcelona", "country": "Spain", "key_espn": "83"},
    ]
    names = [
        {"reep_id": "reep_t1", "key_wikidata": "", "name": "FC Barcelona", "alias": "Barcelona Football Club"},
    ]
    candidates = {
        "source_artifact_sha256": "abc123",
        "rows": [
            {"canonical_team_id": "c1", "legacy_team_id": "l1", "candidate_name": "Barcelona Football Club", "official_list_name": "Barcelona Football Club", "competition_id": "es-laliga", "season_id": "es-laliga:2026-27"},
        ],
    }
    report = build_candidate_report(teams, names, [], [], candidates, {"meta": {}, "files": {}})
    row = report["rows"][0]
    assert row["candidate_match_status"] == "EXACT_OR_ALIAS_NAME_COUNTRY_CANDIDATE"
    assert row["candidate_matches"][0]["match_methods"][0]["method"] == "exact_alias"
    assert row["candidate_matches"][0]["provider_ids"]["key_espn"] == "83"


def test_provider_id_export_covers_all_team_csv_namespaces():
    teams = [
        {
            "reep_id": "reep_t1",
            "key_wikidata": "Q1",
            "name": "Barcelona",
            "country": "Spain",
            "key_thesportsdb": "133604",
            "key_understat": "barcelona",
            "key_opta_numeric": "17",
            "key_capology": "barcelona",
        },
    ]
    candidates = {
        "source_artifact_sha256": "abc123",
        "rows": [
            {"canonical_team_id": "c1", "legacy_team_id": "l1", "candidate_name": "Barcelona", "official_list_name": "Barcelona", "competition_id": "es-laliga", "season_id": "es-laliga:2026-27"},
        ],
    }
    report = build_candidate_report(teams, [], [], [], candidates, {"meta": {}, "files": {}})
    provider_ids = report["rows"][0]["candidate_matches"][0]["provider_ids"]
    assert provider_ids == {
        "key_thesportsdb": "133604",
        "key_understat": "barcelona",
        "key_opta_numeric": "17",
        "key_capology": "barcelona",
    }
    assert report["rows"][0]["candidate_matches"][0]["wikidata_qid"] == "Q1"


def test_season_crosswalk_does_not_search_globally_without_competition_scope():
    from openfooty.reep_v0_identity import _season_crosswalk

    candidates = {"rows": [{"season_id": "eng-pl:2026-27"}]}
    competition_matches = {"eng-pl": {"candidate_matches": []}}
    seasons = [
        {"reep_id": "unrelated-season", "name": "2026–27", "competition_reep_id": "some-other-competition"},
        {"reep_id": "unscoped-season", "name": "2026–27", "competition_reep_id": ""},
    ]
    result = _season_crosswalk(seasons, candidates, competition_matches)["eng-pl:2026-27"]
    assert result["candidate_matches"] == []
    assert result["competition_scope_status"] == "UNRESOLVED_NO_COMPETITION_CANDIDATE"
    assert result["status"] == "COMPETITION_SCOPE_UNRESOLVED"


def test_season_crosswalk_matches_only_the_resolved_competition():
    from openfooty.reep_v0_identity import _season_crosswalk

    candidates = {"rows": [{"season_id": "eng-pl:2026-27"}]}
    competition_matches = {
        "eng-pl": {"candidate_matches": [{"reep_v0_competition_id": "reep-premier-league"}]},
    }
    seasons = [
        {"reep_id": "right-season", "name": "2026–27", "competition_reep_id": "reep-premier-league"},
        {"reep_id": "wrong-season", "name": "2026–27", "competition_reep_id": "reep-la-liga"},
    ]
    result = _season_crosswalk(seasons, candidates, competition_matches)["eng-pl:2026-27"]
    assert [row["reep_v0_season_id"] for row in result["candidate_matches"]] == ["right-season"]
    assert result["competition_scope_status"] == "RESOLVED"
    assert result["status"] == "CANDIDATE_MATCH_REVIEW"
