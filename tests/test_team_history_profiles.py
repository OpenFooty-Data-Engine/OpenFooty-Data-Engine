from __future__ import annotations

from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION
from openfooty.team_history_profiles import build_team_history_profile

NOW = "2026-11-29T18:00:00Z"
HOME = "10000000-0000-4000-8000-000000000001"
AWAY = "10000000-0000-4000-8000-000000000002"
SOURCE = "history-test"
COMP = "eng-pl"
SEASON = "eng-pl:2026-27"


def registry(*, away_status="approved"):
    def team(team_id, name):
        return {
            "canonical_team_id": team_id, "canonical_name": name,
            "identity_status": "evidence_reviewed", "created_at_utc": NOW,
            "created_by": "test", "identity_evidence_refs": ["team:evidence"],
            "reviewed_at_utc": NOW, "reviewer_id": "reviewer",
            "country_alpha2": "GB", "association_scope": "England",
            "gender": "men", "age_group": "senior", "team_scope": "first_team",
            "canonical_club_id": None,
        }

    def link(link_id, source_team, canonical_id, status="approved"):
        return {
            "link_id": link_id, "source_id": SOURCE,
            "source_team_id": source_team, "source_competition_id": COMP,
            "source_season_id": SEASON, "canonical_team_id": canonical_id,
            "observed_team_name": source_team, "link_status": status,
            "decision_basis": "test evidence", "evidence_refs": ["link:evidence"],
            "created_at_utc": NOW, "created_by": "test",
            "reviewer_id": None if status == "candidate" else "reviewer",
            "decided_at_utc": None if status == "candidate" else NOW,
        }

    return {
        "registry_version": IDENTITY_REGISTRY_VERSION, "generated_at_utc": NOW,
        "canonical_teams": [team(HOME, "Home FC"), team(AWAY, "Away FC")],
        "source_links": [
            link("30000000-0000-4000-8000-000000000001", "home", HOME),
            link("30000000-0000-4000-8000-000000000002", "away", AWAY, away_status),
        ],
        "alias_evidence": [], "team_competition_memberships": [], "identity_events": [],
    }


def provenance():
    return {
        "source_id": SOURCE, "source_url": "https://example.org/data",
        "retrieved_at_utc": NOW, "parser_version": "test-1",
        "source_record_id": "test-record", "record_hash": "a" * 64,
    }


def rows(count=10):
    fixtures, results = [], []
    for index in range(count):
        fixtures.append({
            **provenance(), "fixture_id": f"past-{index}",
            "competition_id": COMP, "season_id": SEASON,
            "home_team_id": "home" if index % 2 == 0 else "away",
            "away_team_id": "away" if index % 2 == 0 else "home",
            "kickoff_date": f"2026-11-{index + 1:02d}",
            "kickoff_time_local": "15:00", "kickoff_timezone": "Europe/London",
            "status": "finished",
        })
        results.append({
            **provenance(), "fixture_id": f"past-{index}",
            "home_score": "2", "away_score": "1", "result_status": "final",
        })
    return fixtures, results


def build(fixtures, results, *, identity=None, stats=None):
    return build_team_history_profile(
        canonical_team_id=HOME, team_name="Home FC", source_id=SOURCE,
        competition_id=COMP, season_id=SEASON,
        selected_kickoff_utc="2026-11-30T15:00:00Z",
        fixtures=fixtures, results=results, statistics=stats or [],
        teams=[{"team_id": "home", "name": "Home FC"}, {"team_id": "away", "name": "Away FC"}],
        team_registry=identity or registry(),
    )


def test_profile_contains_ten_verified_completed_matches_oldest_to_newest():
    fixtures, results = rows()
    profile, diagnostics, invalid = build(fixtures, results)

    assert len(profile["recent_matches"]) == 10
    assert profile["profile_version"] == "openfooty-canonical-team-history-profile-v1"
    assert profile["history_match_count"] == 10
    assert profile["history_complete"] is True
    assert profile["recent_matches"][0]["source_fixture_id"] == "past-0"
    assert profile["recent_matches"][-1]["source_fixture_id"] == "past-9"
    assert {row["canonical_opponent_id"] for row in profile["recent_matches"]} == {AWAY}
    assert {row["venue"] for row in profile["recent_matches"]} == {"home", "away"}
    assert profile["recent_matches"][0]["goals_for"] == 2
    assert profile["recent_matches"][0]["goals_against"] == 1
    assert diagnostics == []
    assert invalid == []


def test_unapproved_opponent_identity_excludes_history():
    fixtures, results = rows()
    profile, diagnostics, _ = build(fixtures, results, identity=registry(away_status="candidate"))

    assert profile["recent_matches"] == []
    assert profile["history_match_count"] == 0
    assert profile["history_complete"] is False
    assert "history_opponent_identity_unresolved_or_ambiguous" in diagnostics
    assert "history_fewer_than_10_verified_completed_matches" in diagnostics


def test_future_and_wrong_scope_fixtures_are_excluded():
    fixtures, results = rows()
    future = {**fixtures[0], "fixture_id": "future", "kickoff_date": "2026-12-01"}
    wrong_scope = {**fixtures[1], "fixture_id": "other-season", "season_id": "other"}
    fixtures.extend([future, wrong_scope])
    results.extend([
        {**results[0], "fixture_id": "future"},
        {**results[1], "fixture_id": "other-season"},
    ])

    profile, _, _ = build(fixtures, results)
    assert len(profile["recent_matches"]) == 10
    assert all(row["source_fixture_id"] not in {"future", "other-season"} for row in profile["recent_matches"])


def test_missing_result_provenance_does_not_enter_profile():
    fixtures, results = rows()
    results[0] = {**results[0], "retrieved_at_utc": ""}

    profile, diagnostics, _ = build(fixtures, results)
    assert len(profile["recent_matches"]) == 9
    assert "history_result_or_fixture_provenance_missing" in diagnostics
    assert "history_fewer_than_10_verified_completed_matches" in diagnostics


def test_duplicate_result_rows_are_not_selected():
    fixtures, results = rows()
    results.append(dict(results[0]))

    profile, diagnostics, invalid = build(fixtures, results)
    assert len(profile["recent_matches"]) == 9
    assert any("Multiple result rows" in row["reason"] for row in invalid)
    assert "history_fewer_than_10_verified_completed_matches" in diagnostics



def test_result_from_different_source_is_not_joined():
    fixtures, results = rows()
    results[0] = {**results[0], "source_id": "other-source"}

    profile, diagnostics, _ = build(fixtures, results)
    assert len(profile["recent_matches"]) == 9
    assert "history_completed_fixture_result_missing" in diagnostics


def test_duplicate_fixture_identity_excludes_all_matching_rows():
    fixtures, results = rows()
    fixtures.append(dict(fixtures[0]))

    profile, diagnostics, invalid = build(fixtures, results)
    assert len(profile["recent_matches"]) == 9
    assert any("Duplicate fixture identity" in row["reason"] for row in invalid)
    assert "history_fewer_than_10_verified_completed_matches" in diagnostics


def test_history_uses_current_and_immediately_previous_season_with_season_scoped_identity():
    previous_season = "eng-pl:2025-26"
    fixtures, results = rows(2)
    for index in range(8):
        fixture_id = f"previous-{index}"
        fixtures.append({
            **provenance(), "fixture_id": fixture_id,
            "competition_id": COMP, "season_id": previous_season,
            "home_team_id": "home" if index % 2 == 0 else "away",
            "away_team_id": "away" if index % 2 == 0 else "home",
            "kickoff_date": f"2026-05-{index + 1:02d}",
            "kickoff_time_local": "15:00", "kickoff_timezone": "Europe/London",
            "status": "finished",
        })
        results.append({
            **provenance(), "fixture_id": fixture_id,
            "home_score": "1", "away_score": "0", "result_status": "final",
        })

    identity = registry()
    for index, (source_team, canonical_id) in enumerate((("home", HOME), ("away", AWAY)), start=3):
        identity["source_links"].append({
            "link_id": f"30000000-0000-4000-8000-00000000000{index}",
            "source_id": SOURCE, "source_team_id": source_team,
            "source_competition_id": COMP, "source_season_id": previous_season,
            "canonical_team_id": canonical_id, "observed_team_name": source_team,
            "link_status": "approved", "decision_basis": "prior season evidence",
            "evidence_refs": ["prior-season:reviewed"], "created_at_utc": NOW,
            "created_by": "test", "reviewer_id": "reviewer", "decided_at_utc": NOW,
        })

    profile, diagnostics, invalid = build_team_history_profile(
        canonical_team_id=HOME, team_name="Home FC", source_id=SOURCE,
        competition_id=COMP, season_id=SEASON,
        history_season_ids=[SEASON, previous_season],
        selected_kickoff_utc="2026-11-30T15:00:00Z",
        fixtures=fixtures, results=results, statistics=[],
        teams=[{"team_id": "home", "name": "Home FC"}, {"team_id": "away", "name": "Away FC"}],
        team_registry=identity,
    )

    assert profile["history_match_count"] == 10
    assert profile["history_complete"] is True
    assert [row["season_id"] for row in profile["recent_matches"]] == [previous_season] * 8 + [SEASON] * 2
    assert diagnostics == []
    assert invalid == []


def test_result_lifecycle_must_be_final_even_when_fixture_is_marked_finished():
    fixtures, results = rows()
    results[0] = {**results[0], "result_status": "unknown"}

    profile, diagnostics, _ = build(fixtures, results)

    assert profile["history_match_count"] == 9
    assert "history_fewer_than_10_verified_completed_matches" in diagnostics
