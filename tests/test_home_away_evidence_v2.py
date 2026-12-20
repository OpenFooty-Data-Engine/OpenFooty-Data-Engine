from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from openfooty.home_away_evidence_v2 import (
    HomeAwayEvidenceV2Error,
    build_home_away_performance_evidence_v2,
)

HOME = "11111111-1111-4111-8111-111111111111"
AWAY = "22222222-2222-4222-8222-222222222222"
OPPONENT = "33333333-3333-4333-8333-333333333333"
FIXTURE = "44444444-4444-4444-8444-444444444444"
CURRENT = "eng-pl:2026-27"
PREVIOUS = "eng-pl:2025-26"


def stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def profile(team_id: str, *, count: int = 10) -> dict:
    start = datetime(2026, 5, 1, 15, tzinfo=timezone.utc)
    matches = []
    for index in range(count):
        kickoff = start + timedelta(days=index * 20)
        season = PREVIOUS if index < 8 else CURRENT
        venue = "home" if index % 2 == 0 else "away"
        goals_for = 2 if index % 3 else 0
        goals_against = 1
        matches.append({
            "source_fixture_id": f"{team_id}-fixture-{index}",
            "competition_id": "eng-pl",
            "season_id": season,
            "kickoff_at_utc": stamp(kickoff),
            "venue": venue,
            "canonical_opponent_id": OPPONENT,
            "goals_for": goals_for,
            "goals_against": goals_against,
            "source_provenance": [
                {
                    "source_id": "test-source",
                    "source_record_id": f"fixture-{index}",
                    "record_hash": f"{index + 1:064x}",
                    "source_url": "https://example.test/fixtures.csv",
                    "retrieved_at_utc": stamp(kickoff + timedelta(hours=1)),
                    "parser_version": "test-v1",
                    "payload_sha256": None,
                    "validation_status": "accepted",
                    "raw_evidence_ref": None,
                },
                {
                    "source_id": "test-source",
                    "source_record_id": f"result-{index}",
                    "record_hash": f"{index + 100:064x}",
                    "source_url": "https://example.test/results.csv",
                    "retrieved_at_utc": stamp(kickoff + timedelta(hours=2)),
                    "parser_version": "test-v1",
                    "payload_sha256": None,
                    "validation_status": "accepted",
                    "raw_evidence_ref": None,
                },
            ],
        })
    return {
        "canonical_team_id": team_id,
        "team_name": "Test team",
        "profile_version": "openfooty-canonical-team-history-profile-v1",
        "history_match_count": count,
        "history_complete": count == 10,
        "recent_matches": matches,
        "availability": None,
        "source_provenance": [],
    }


def target() -> dict:
    return {
        "canonical_fixture_id": FIXTURE,
        "source_id": "test-source",
        "source_fixture_id": "target-source-1",
        "source_record_hash": "a" * 64,
        "source_url": "https://example.test/target-fixture.json",
        "retrieved_at_utc": "2026-11-29T12:00:00Z",
        "competition_id": "eng-pl",
        "season_id": CURRENT,
        "kickoff_at_utc": "2026-11-30T18:00:00Z",
        "canonical_home_team_id": HOME,
        "canonical_away_team_id": AWAY,
    }


def build(home=None, away=None, *, history_season_ids=None, previous_season_id=PREVIOUS):
    return build_home_away_performance_evidence_v2(
        target(), home or profile(HOME), away or profile(AWAY),
        history_season_ids=history_season_ids or [CURRENT, PREVIOUS],
        previous_season_id=previous_season_id,
    )


def test_two_season_history_builds_reproducible_ten_match_60_40_form():
    result = build()

    home = result["home_team"]
    assert result["feature_version"] == "home-away-performance-evidence-v2"
    assert [row["season_id"] for row in home["matches"]] == [PREVIOUS] * 8 + [CURRENT] * 2
    assert home["history_match_count"] == 10
    assert home["history_complete"] is True
    assert len(home["form_last_10"]) == 10
    assert home["weighted_features"]["latest_five_weight"] == 0.60
    assert home["weighted_features"]["preceding_five_weight"] == 0.40
    assert home["weighted_features"]["weighted_points_rate"] == round(
        0.60 * home["latest_five"]["points_rate"]
        + 0.40 * home["preceding_five"]["points_rate"], 6
    )
    assert result["history_policy"]["history_season_ids"] == [CURRENT, PREVIOUS]
    assert result["history_policy"]["model_score_computed"] is False


def test_incomplete_history_keeps_weighted_features_null():
    result = build(home=profile(HOME, count=7))
    assert result["home_team"]["history_complete"] is False
    assert result["home_team"]["weighted_features"] is None
    assert result["home_team"]["quality_flags"] == ["INCOMPLETE_LAST_10_HISTORY"]


def test_rejects_out_of_scope_season_and_post_kickoff_provenance():
    bad_season = profile(HOME)
    bad_season["recent_matches"][0]["season_id"] = "eng-pl:2024-25"
    with pytest.raises(HomeAwayEvidenceV2Error, match="season scope"):
        build(home=bad_season)

    bad_retrieval = profile(HOME)
    bad_retrieval["recent_matches"][0]["source_provenance"][1]["retrieved_at_utc"] = "2026-12-01T00:00:00Z"
    with pytest.raises(HomeAwayEvidenceV2Error, match="retrieved at or after"):
        build(home=bad_retrieval)



def test_allows_independent_statistics_provenance_for_history_matches():
    home = profile(HOME)
    home["recent_matches"][0]["source_provenance"].append({
        "source_id": "independent-stats",
        "source_record_id": "match-0-possession",
        "record_hash": "d" * 64,
        "source_url": "https://stats.example.test/match-0",
        "retrieved_at_utc": "2026-11-29T12:00:00Z",
        "parser_version": "stats-v1",
        "payload_sha256": None,
        "validation_status": "accepted",
        "raw_evidence_ref": None,
    })

    evidence = build(home=home)

    sources = [
        row["source_id"]
        for row in evidence["home_team"]["matches"][0]["source_provenance"]
    ]
    assert sources == ["test-source", "test-source", "independent-stats"]


def test_rejects_result_provenance_from_a_different_source_than_target():
    home = profile(HOME)
    home["recent_matches"][0]["source_provenance"][1]["source_id"] = "other-source"

    with pytest.raises(
        HomeAwayEvidenceV2Error,
        match="fixture and result history provenance must come from the same source",
    ):
        build(home=home)


def test_rejects_a_second_explicit_fixture_role_from_an_independent_source():
    home = profile(HOME)
    home["recent_matches"][0]["source_provenance"].append({
        "source_id": "other-source",
        "source_record_id": "fixture-duplicate",
        "evidence_role": "fixture",
        "record_hash": "e" * 64,
        "source_url": "https://other.example.test/fixture",
        "retrieved_at_utc": "2026-11-29T12:00:00Z",
        "parser_version": "other-v1",
        "payload_sha256": None,
        "validation_status": "accepted",
        "raw_evidence_ref": None,
    })

    with pytest.raises(
        HomeAwayEvidenceV2Error,
        match="exactly one fixture and one result row",
    ):
        build(home=home)


def test_correction_lineage_is_preserved_and_regulation_score_orientation_is_checked():
    home = profile(HOME)
    first = home["recent_matches"][0]
    first["score_semantics"] = "After90Minutes"
    first["score_correction"] = {
        "correction_id": "openfootball-wm26-2026-001",
        "basis": "CC0 reference with explicit regulation score",
        "source_id": "openfootball",
        "source_license": "CC0-1.0",
        "source_urls": ["https://github.com/openfootball/worldcup.json/blob/master/2026/worldcup.json"],
        "source_blob_sha": "b" * 64,
        "verified_at_utc": "2026-11-29T12:00:00Z",
        "regulation_score": [0, 1],
    }
    first["score_provenance"] = {
        "source_id": "test-source", "source_record_id": "model-feature-0",
        "record_hash": "c" * 64, "source_url": "https://example.test/model-features.csv",
        "retrieved_at_utc": "2026-11-29T12:00:00Z",
        "parser_version": "test-v1", "payload_sha256": None,
        "validation_status": "NOT_APPLICABLE", "raw_evidence_ref": "openfootball-wm26-2026-001",
    }
    evidence = build(home=home)
    corrected = evidence["home_team"]["matches"][0]
    assert corrected["score_semantics"] == "After90Minutes"
    assert corrected["score_correction"]["source_license"] == "CC0-1.0"
    assert "model_feature_score" in [row["evidence_role"] for row in corrected["source_provenance"]]

    bad = profile(HOME)
    bad["recent_matches"][0].update(first)
    bad["recent_matches"][0]["score_correction"] = {
        **first["score_correction"], "regulation_score": [1, 0]
    }
    with pytest.raises(HomeAwayEvidenceV2Error, match="contradicts team-side score"):
        build(home=bad)


def test_source_updates_at_or_after_target_kickoff_are_rejected():
    target_fixture = target()
    target_fixture["source_updated_at_utc"] = "2026-12-01T00:00:00Z"
    with pytest.raises(HomeAwayEvidenceV2Error, match="source was updated"):
        build_home_away_performance_evidence_v2(
            target_fixture, profile(HOME), profile(AWAY),
            history_season_ids=[CURRENT, PREVIOUS], previous_season_id=PREVIOUS,
        )

    home = profile(HOME)
    home["recent_matches"][0]["source_provenance"][0]["source_updated_at_utc"] = "2026-12-01T00:00:00Z"
    with pytest.raises(HomeAwayEvidenceV2Error, match="source evidence was updated"):
        build(home=home)

def test_previous_season_must_be_explicit_and_match_active_scope():
    with pytest.raises(HomeAwayEvidenceV2Error, match="inconsistent"):
        build(history_season_ids=[CURRENT, "eng-pl:2024-25"], previous_season_id=PREVIOUS)
