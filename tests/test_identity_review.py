from datetime import datetime, timezone

from openfooty.identity_review import (
    COMPETITION_OR_SEASON_CONFLICT,
    DOCUMENTED_ALIAS_REQUIRED,
    ELIGIBLE_FOR_LINK_REVIEW,
    EXACT_IDENTITY_ESTABLISHED,
    MULTIPLE_CANDIDATES,
    NO_RELIABLE_IDENTITY_EVIDENCE,
    build_identity_review,
)

NOW = datetime(2026, 12, 16, 9, tzinfo=timezone.utc)


def _fixture(fixture_id, home, away, competition="eng-pl", kickoff_date="2026-12-19"):
    return {
        "fixture_id": fixture_id,
        "competition_id": competition,
        "season_id": f"{competition}:2026-27",
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_date": kickoff_date,
    }


def _teams():
    return [
        {"team_id": "t1", "name": "Liverpool FC"},
        {"team_id": "t2", "name": "Tottenham Hotspur FC"},
        {"team_id": "t3", "name": "Everton FC"},
        {"team_id": "t4", "name": "Arsenal FC"},
    ]


def _observation(**overrides):
    row = {
        "source_id": "goal-api",
        "entity_key": "eng premier league|2026-12-19|liverpool|tottenham hotspur",
        "competition_id": "eng-premier-league",
        "home_team": "Liverpool",
        "away_team": "Tottenham Hotspur",
        "kickoff_date": "2026-12-19",
        "kickoff_utc": "2026-12-19T17:30:00Z",
        "source_url": "https://example.test/match/1",
        "retrieved_at_utc": "2026-12-16T09:00:00Z",
    }
    row.update(overrides)
    return row


def test_exact_team_match_is_eligible_for_review_not_automatic():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2")],
        _teams(),
        [_observation()],
        now_utc=NOW,
    )
    event = report["events"][0]
    assert event["candidate_fixture_ids"] == ["f1"]
    assert event["disposition"] == ELIGIBLE_FOR_LINK_REVIEW
    assert report["summary"]["ELIGIBLE_FOR_LINK_REVIEW"] == 1


def test_documented_alias_is_flagged_for_manual_review():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2")],
        _teams(),
        [_observation()],
        aliases={"Liverpool": "Liverpool FC"},
        now_utc=NOW,
    )
    assert report["events"][0]["disposition"] == DOCUMENTED_ALIAS_REQUIRED
    assert report["events"][0]["alias_required"] is True


def test_multiple_candidates_are_not_linked():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2"), _fixture("f2", "t1", "t2")],
        _teams(),
        [_observation()],
        now_utc=NOW,
    )
    assert report["events"][0]["disposition"] == MULTIPLE_CANDIDATES
    assert report["events"][0]["candidate_count"] == 2


def test_same_teams_under_another_competition_is_a_conflict():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2", competition="es-laliga")],
        _teams(),
        [_observation()],
        now_utc=NOW,
    )
    assert report["events"][0]["disposition"] == COMPETITION_OR_SEASON_CONFLICT


def test_unmatched_team_names_are_not_guessed():
    report = build_identity_review(
        [_fixture("f1", "t3", "t4")],
        _teams(),
        [_observation()],
        now_utc=NOW,
    )
    assert report["events"][0]["disposition"] == NO_RELIABLE_IDENTITY_EVIDENCE
    assert report["events"][0]["candidate_fixture_ids"] == []


def test_same_teams_and_date_in_another_season_are_not_linked():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2") | {"season_id": "eng-pl:2027-28"}],
        _teams(),
        [_observation(season_id="eng-pl:2026-27")],
        now_utc=NOW,
    )
    event = report["events"][0]
    assert event["candidate_fixture_ids"] == []
    assert event["disposition"] == COMPETITION_OR_SEASON_CONFLICT
    assert event["season_evidence"] == "PRESENT"


def test_native_event_crosswalk_is_strong_identity_evidence():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2")],
        _teams(),
        [_observation(season_id="eng-pl:2026-27")],
        event_crosswalk={("goal-api", "eng premier league|2026-12-19|liverpool|tottenham hotspur"): "f1"},
        now_utc=NOW,
    )
    event = report["events"][0]
    assert event["candidate_fixture_ids"] == ["f1"]
    assert event["disposition"] == EXACT_IDENTITY_ESTABLISHED
    assert event["matching_evidence"] == "NATIVE_EVENT_CROSSWALK"


def test_native_team_ids_require_a_crosswalk_and_exact_season():
    report = build_identity_review(
        [_fixture("f1", "t1", "t2")],
        _teams(),
        [_observation(
            season_id="eng-pl:2026-27",
            source_home_team_id="native-home",
            source_away_team_id="native-away",
        )],
        team_crosswalk={
            ("goal-api", "native-home"): "t1",
            ("goal-api", "native-away"): "t2",
        },
        now_utc=NOW,
    )
    event = report["events"][0]
    assert event["candidate_fixture_ids"] == ["f1"]
    assert event["disposition"] == EXACT_IDENTITY_ESTABLISHED
    assert event["matching_evidence"] == "NATIVE_TEAM_IDS_SEASON_DATE"
