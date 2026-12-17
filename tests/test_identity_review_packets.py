from openfooty.identity_review import build_identity_review_queue


def _fixture():
    return {
        "fixture_id": "fixture-1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "team-home",
        "away_team_id": "team-away",
        "kickoff_date": "2027-01-17",
        "kickoff_time_local": "",
        "kickoff_timezone": "Europe/London",
    }


def _team(team_id, name):
    return {"team_id": team_id, "name": name}


def _audit():
    return {
        "fixtures": [
            {
                "fixture_id": "fixture-1",
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
                "kickoff_date": "2027-01-17",
                "classification": "IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION",
                "official_event": {
                    "source_id": "premierleague-official",
                    "source_record_id": "event-1",
                    "kickoff_utc": "",
                },
            }
        ]
    }


def _packet():
    return {
        "review_id": "identity:one",
        "source_id": "premierleague-official",
        "source_event_id": "event-1",
        "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27",
        "official_home_team_id": "provider-home",
        "official_away_team_id": "provider-away",
        "official_home_name": "Home FC",
        "official_away_name": "Away FC",
        "official_kickoff_utc": "2027-01-17T15:00:00Z",
        "kickoff_date": "2027-01-17",
        "disposition": "ELIGIBLE_FOR_LINK_REVIEW",
        "evidence_hash": "abc",
        "canonical_candidates": [],
    }


def test_queue_packet_preserves_candidate_evidence_and_does_not_approve_identity():
    queue = build_identity_review_queue(
        [_packet()],
        _audit(),
        fixtures=[_fixture()],
        teams=[_team("team-home", "Home FC"), _team("team-away", "Away FC")],
    )

    assert queue["summary"]["queue_items"] == 1
    packet = queue["packets"][0]
    assert packet["fixture_id"] == "fixture-1"
    assert packet["review_status"] == "OFFICIAL_TIME_PUBLISHED_IDENTITY_REVIEW"
    assert packet["official_kickoff_utc"] == "2027-01-17T15:00:00Z"
    assert packet["candidate_official_events"][0]["source_event_id"] == "event-1"
    assert "canonical_fixture_id" not in packet
