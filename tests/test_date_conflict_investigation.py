from openfooty.date_conflict_investigation import (
    CANONICAL_DATE_STALE,
    COMPETITION_SCOPE_MISMATCH,
    FIXTURE_IDENTITY_MISMATCH,
    SAME_INSTANT_DIFFERENT_LOCAL_DATE,
    UNRESOLVED_TIMEZONE,
    build_date_conflict_investigation,
)


def _fixture(**overrides):
    row = {
        "fixture_id": "fixture-1",
        "competition_id": "de-bundesliga",
        "season_id": "de-bundesliga:2026-27",
        "kickoff_date": "2027-01-18",
        "kickoff_time_local": "00:30",
        "kickoff_timezone": "Europe/Berlin",
        "retrieved_at_utc": "2026-12-17T10:00:00Z",
    }
    row.update(overrides)
    return row


def _audit(official_date="2027-01-17", official_utc="2027-01-17T23:30:00Z"):
    return {
        "fixtures": [
            {
                "fixture_id": "fixture-1",
                "competition_id": "de-bundesliga",
                "season_id": "de-bundesliga:2026-27",
                "kickoff_date": "2027-01-18",
                "classification": "CANONICAL_DATE_CONFLICT",
                "official_event": {
                    "source_id": "bundesliga-official",
                    "source_record_id": "event-1",
                    "source_url": "https://example.test/event-1",
                    "kickoff_date": official_date,
                    "kickoff_utc": official_utc,
                },
            }
        ]
    }


def test_same_instant_with_different_utc_and_local_dates_is_not_a_schedule_change():
    report = build_date_conflict_investigation(
        [_fixture()],
        _audit(),
        observations=[
            {
                "source_id": "bundesliga-official",
                "source_record_id": "event-1",
                "retrieved_at_utc": "2026-12-17T11:00:00Z",
            }
        ],
    )
    assert report["cases"][0]["outcome"] == SAME_INSTANT_DIFFERENT_LOCAL_DATE
    assert report["summary"]["timezone_only"] == 1


def test_newer_official_date_is_queued_as_stale_canonical_not_auto_promoted():
    report = build_date_conflict_investigation(
        [_fixture(kickoff_date="2027-01-18", kickoff_time_local="", retrieved_at_utc="2026-12-16T10:00:00Z")],
        _audit(official_date="2027-01-19", official_utc="2027-01-19T18:00:00Z"),
        observations=[
            {
                "source_id": "bundesliga-official",
                "source_record_id": "event-1",
                "retrieved_at_utc": "2026-12-17T11:00:00Z",
            }
        ],
    )
    assert report["cases"][0]["outcome"] == CANONICAL_DATE_STALE
    assert report["cases"][0]["recommended_action"].startswith("Queue an owner-reviewed correction")


def test_other_season_is_a_scope_mismatch_not_a_date_correction():
    audit = _audit()
    audit["fixtures"][0]["season_id"] = "de-bundesliga:2027-28"
    report = build_date_conflict_investigation(
        [_fixture()], audit, observations=[]
    )
    case = report["cases"][0]
    assert case["outcome"] == COMPETITION_SCOPE_MISMATCH
    assert case["season_scope_matches"] is False


def test_adjacent_date_identity_is_not_exact():
    audit = _audit()
    audit["fixtures"][0]["official_event"]["identity_basis"] = "ADJACENT_DATE_TEAMS"
    report = build_date_conflict_investigation(
        [_fixture()], audit, observations=[]
    )
    case = report["cases"][0]
    assert case["outcome"] == FIXTURE_IDENTITY_MISMATCH
    assert case["identity_exact"] is False


def test_all_official_observations_are_retained():
    report = build_date_conflict_investigation(
        [_fixture()],
        _audit(),
        observations=[
            {
                "source_id": "bundesliga-official",
                "source_record_id": "event-1",
                "retrieved_at_utc": "2026-12-16T11:00:00Z",
                "schedule_change_evidence": "",
            },
            {
                "source_id": "bundesliga-official",
                "source_record_id": "event-1",
                "retrieved_at_utc": "2026-12-17T11:00:00Z",
                "schedule_change_evidence": "official reschedule notice",
            },
        ],
    )
    case = report["cases"][0]
    assert len(case["official_observations"]) == 2
    assert case["correction_eligible"] is True


def test_ambiguous_local_time_is_not_converted():
    report = build_date_conflict_investigation(
        [_fixture(
            kickoff_date="2026-10-25",
            kickoff_time_local="02:30",
            kickoff_timezone="Europe/Berlin",
        )],
        _audit(official_date="2026-10-24", official_utc="2026-10-24T23:30:00Z"),
        observations=[],
    )
    case = report["cases"][0]
    assert case["local_time_validation"] == "AMBIGUOUS_LOCAL_TIME"
    assert case["outcome"] == UNRESOLVED_TIMEZONE
