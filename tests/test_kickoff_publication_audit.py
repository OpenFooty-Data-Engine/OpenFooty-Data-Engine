from datetime import datetime, timezone

from openfooty.kickoff_publication_audit import (
    CANONICAL_DATE_CONFLICT,
    GENUINELY_UNPUBLISHED,
    IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION,
    OFFICIAL_DATE_ONLY_PENDING,
    OFFICIAL_TIME_PUBLISHED_UNMATCHED,
    SOURCE_NOT_COVERED,
    TIMEZONE_UNRESOLVED,
    build_kickoff_publication_audit,
)

NOW = datetime(2026, 12, 16, 9, tzinfo=timezone.utc)


def _fixture(fixture_id="f1", **overrides):
    row = {
        "fixture_id": fixture_id,
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "t1",
        "away_team_id": "t2",
        "kickoff_date": "2026-12-19",
        "kickoff_time_local": "",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
    }
    row.update(overrides)
    return row


def _teams():
    return [
        {"team_id": "t1", "name": "Liverpool FC"},
        {"team_id": "t2", "name": "Tottenham Hotspur FC"},
    ]


def _observation(**overrides):
    row = {
        "source_id": "efl-official",
        "entity_key": "eng pl|2026-12-19|liverpool|tottenham hotspur",
        "competition_id": "eng-pl",
        "home_team": "Liverpool",
        "away_team": "Tottenham Hotspur",
        "kickoff_date": "2026-12-19",
        "kickoff_utc": "2026-12-19T17:30:00Z",
    }
    row.update(overrides)
    return row


def _audit(fixtures, observations=(), **kwargs):
    return build_kickoff_publication_audit(
        fixtures,
        observations=observations,
        teams=_teams(),
        covered_competitions={"eng-pl"},
        now_utc=NOW,
        **kwargs,
    )


def test_official_published_time_is_reported_as_identity_problem():
    report = _audit([_fixture()], [_observation()])
    row = report["fixtures"][0]
    assert row["classification"] == OFFICIAL_TIME_PUBLISHED_UNMATCHED
    assert row["recovery_owner"] == "IDENTITY_REVIEW_WORKER"


def test_official_date_only_is_not_called_unpublished():
    report = _audit([_fixture()], [_observation(kickoff_utc="")])
    assert report["fixtures"][0]["classification"] == OFFICIAL_DATE_ONLY_PENDING


def test_official_date_conflict_is_separate_from_publication():
    report = _audit([_fixture()], [_observation(kickoff_date="2026-12-20")])
    assert report["fixtures"][0]["classification"] == CANONICAL_DATE_CONFLICT


def test_covered_competition_with_nearby_official_data_is_identity_unresolved():
    report = _audit([_fixture(home_team_id="t2", away_team_id="t1")], [_observation()])
    assert (
        report["fixtures"][0]["classification"]
        == IDENTITY_UNRESOLVED_OFFICIAL_PUBLICATION
    )


def test_competition_without_official_source_is_source_not_covered():
    report = _audit([_fixture(competition_id="de-bundesliga")], [])
    assert report["fixtures"][0]["classification"] == SOURCE_NOT_COVERED


def test_missing_timezone_is_not_treated_as_missing_kickoff_time():
    report = _audit([_fixture(kickoff_time_local="15:00", kickoff_timezone="")], [])
    assert report["fixtures"][0]["classification"] == TIMEZONE_UNRESOLVED


def test_no_official_data_anywhere_is_genuinely_unpublished():
    report = _audit([_fixture(kickoff_date="2028-12-19")], [])
    assert report["fixtures"][0]["classification"] == GENUINELY_UNPUBLISHED


def test_date_only_utc_is_not_classified_as_a_published_kickoff_time():
    from openfooty.kickoff_publication_audit import (
        OFFICIAL_DATE_ONLY,
        publication_states_from_observations,
    )

    states = publication_states_from_observations([
        {
            "entity_key": "f1",
            "source_id": "football-data-org",
            "source_record_id": "558419",
            "field_name": "kickoff_utc",
            "observed_value": "2027-01-31T00:00:00Z",
        },
        {
            "entity_key": "f1",
            "source_id": "football-data-org",
            "source_record_id": "558419",
            "field_name": "kickoff_date",
            "observed_value": "2027-01-31",
        },
    ])

    assert states == {"f1": OFFICIAL_DATE_ONLY}


def test_real_local_time_wins_over_date_only_utc():
    from openfooty.kickoff_publication_audit import (
        OFFICIAL_TIME_PUBLISHED_UNPROMOTED,
        publication_states_from_observations,
    )

    states = publication_states_from_observations([
        {
            "entity_key": "f1",
            "source_id": "football-data-org",
            "source_record_id": "558419",
            "field_name": "kickoff_utc",
            "observed_value": "2027-01-31T00:00:00Z",
        },
        {
            "entity_key": "f1",
            "source_id": "football-data-org",
            "source_record_id": "558419",
            "field_name": "kickoff_date",
            "observed_value": "2027-01-31",
        },
        {
            "entity_key": "f1",
            "source_id": "lega-serie-a-official",
            "source_record_id": "serie-a::Football_Match::1",
            "field_name": "kickoff_time_local",
            "observed_value": "20:45",
        },
    ])

    assert states == {"f1": OFFICIAL_TIME_PUBLISHED_UNPROMOTED}
