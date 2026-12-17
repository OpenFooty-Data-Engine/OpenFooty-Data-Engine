from datetime import datetime, timezone

from openfooty.kickoff_publication_watcher import build_kickoff_publication_watch
from openfooty.kickoff_promotion_trace import build_kickoff_promotion_trace


def test_unpromoted_kickoff_traces_to_a_dry_run_promotion():
    fixtures = [
        {
            "fixture_id": "fixture-1",
            "competition_id": "pt-primeira-liga",
            "season_id": "pt-primeira-liga:2026-27",
            "kickoff_date": "2027-01-10",
            "kickoff_time_local": "",
            "kickoff_timezone": "Europe/Lisbon",
        }
    ]
    audit = {
        "fixtures": [
            {
                "fixture_id": "fixture-1",
                "competition_id": "pt-primeira-liga",
                "season_id": "pt-primeira-liga:2026-27",
                "kickoff_date": "2027-01-10",
                "classification": "OFFICIAL_TIME_PUBLISHED_UNPROMOTED",
                "official_event": {
                    "source_id": "liga-portugal-official",
                    "source_record_id": "event-1",
                    "source_url": "https://example.test/event-1",
                    "kickoff_date": "2027-01-10",
                    "kickoff_utc": "2027-01-10T18:00:00Z",
                },
            }
        ]
    }
    report = build_kickoff_promotion_trace(
        fixtures,
        audit,
        observations=[
            {
                "source_id": "liga-portugal-official",
                "source_record_id": "event-1",
                "retrieved_at_utc": "2026-12-17T10:00:00Z",
            }
        ],
    )
    assert report["summary"]["cases"] == 1
    assert report["cases"][0]["rejection_reason"] == "NO_PROMOTION_RECORD_OBSERVED"
    assert report["cases"][0]["dry_run_status"] == "WOULD_PROMOTE"


def test_date_only_and_unpublished_fixtures_get_deterministic_next_checks():
    audit = {
        "fixtures": [
            {
                "fixture_id": "fixture-1",
                "competition_id": "eng-pl",
                "classification": "OFFICIAL_DATE_ONLY_PENDING",
                "kickoff_date": "2027-01-17",
                "retry_after_utc": "2027-01-02T06:00:00Z",
            },
            {
                "fixture_id": "fixture-2",
                "competition_id": "eng-pl",
                "classification": "GENUINELY_UNPUBLISHED",
                "kickoff_date": "2027-02-17",
            },
        ]
    }
    report = build_kickoff_publication_watch(
        audit, now_utc=datetime(2026, 12, 17, tzinfo=timezone.utc)
    )
    assert report["summary"]["watch_items"] == 2
    assert report["summary"]["by_cadence"]["AUDIT_RETRY_AFTER"] == 1
    assert report["summary"]["by_cadence"]["WEEKLY_UNPUBLISHED"] == 1
    assert report["items"][0]["next_check_utc"] == "2027-01-02T06:00:00Z"
