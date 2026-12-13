import json
from datetime import datetime
from pathlib import Path


def test_remaining_target_competitions_have_official_window_reasons():
    root = Path(__file__).parents[1]
    report = json.loads(
        (
            root
            / "data/verification/remaining_target_competition_activity_2026-11-26.json"
        ).read_text(encoding="utf-8")
    )

    window_start = datetime.fromisoformat(
        report["qualification_snapshot"]["window_start_utc"].replace("Z", "+00:00")
    )
    window_end = datetime.fromisoformat(
        report["qualification_snapshot"]["window_end_utc"].replace("Z", "+00:00")
    )

    assert report["summary"]["target_competitions_total"] == 20
    assert report["summary"]["competitions_with_official_fixture_samples"] == 16
    assert report["summary"]["competitions_without_fixtures_in_window"] == 4
    assert report["summary"]["target_mapped_provider_observations_for_remaining_competitions"] == 0
    assert report["summary"]["provider_requests_made_for_this_review"] == 0
    assert report["summary"]["permanent_provider_noncoverage_claimed"] is False
    assert len(report["remaining_competitions"]) == 4

    rows = {row["competition"]: row for row in report["remaining_competitions"]}
    assert rows["Ligue 2"]["status"] == "NO_FIXTURES_WITHIN_CAPTURE_WINDOW"
    next_ligue2 = datetime.fromisoformat(
        rows["Ligue 2"]["next_scheduled_window"]["start_utc"].replace("Z", "+00:00")
    )
    assert next_ligue2 > window_end

    assert rows["UEFA Champions League"]["status"] == "NO_FIXTURES_WITHIN_CAPTURE_WINDOW"
    assert rows["UEFA Champions League"]["next_matchday_start_date"] > window_end.date().isoformat()

    assert rows["FIFA World Cup"]["status"] == "COMPLETED_NO_UPCOMING_FIXTURES"
    assert rows["FIFA World Cup"]["completed_at_utc_date"] < window_start.date().isoformat()

    assert rows["Africa Cup of Nations"]["status"] == "NO_FIXTURES_WITHIN_CAPTURE_WINDOW"
    assert rows["Africa Cup of Nations"]["next_qualifying_window"]["start_date"] > window_end.date().isoformat()

    for row in report["remaining_competitions"]:
        assert row["target_mapped_provider_observations"] == 0
        assert row["official_evidence"]
        assert all(item["url"].startswith("https://") for item in row["official_evidence"])
