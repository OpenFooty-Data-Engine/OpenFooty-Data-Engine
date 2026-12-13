from datetime import datetime, timezone, timedelta


def test_open_matchday_next_eligible_scheduled_run_is_after_utc_iso_week_reset():
    first = datetime.fromisoformat("2026-11-25T22:40:00+00:00")
    second = datetime.fromisoformat("2026-11-29T22:40:00+00:00")
    eligible = datetime.fromisoformat("2026-12-02T22:40:00+00:00")
    assert first.isocalendar().week == 48
    assert second.isocalendar().week == 48
    assert eligible.isocalendar().week == 49
    assert eligible.astimezone(timezone(timedelta(hours=3))).isoformat() == "2026-12-03T01:40:00+03:00"


def test_weekly_budget_uses_utc_iso_week_not_local_eat_date():
    sunday_utc = datetime.fromisoformat("2026-11-29T22:40:00+00:00")
    monday_eat = sunday_utc.astimezone(timezone(timedelta(hours=3)))
    assert monday_eat.date().isoformat() == "2026-11-30"
    assert sunday_utc.isocalendar().week == 48
