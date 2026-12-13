from __future__ import annotations

import json
from pathlib import Path
from datetime import date, datetime, timezone

from openfooty.football_charts_fixture_probe import DOMESTIC_LEAGUES
from openfooty.football_charts_results_probe import (
    RESULTS_REQUEST_BUDGET,
    _result_summary,
    _score,
    probe_results,
    select_results_leagues,
)


def test_results_rotation_uses_ten_calls_and_covers_each_group_twice_in_three_days():
    days = [date(2026, 11, 27), date(2026, 11, 28), date(2026, 11, 29)]
    selected = [set(item["code"] for item in select_results_leagues(day)) for day in days]
    assert all(len(items) == RESULTS_REQUEST_BUDGET == 10 for items in selected)
    assert set.union(*selected) == {item["code"] for item in DOMESTIC_LEAGUES}
    assert all(sum(code in day for day in selected) == 2 for code in selected[0] | selected[1] | selected[2])


def test_results_rotation_rejects_unexpected_catalogue_size():
    import pytest

    with pytest.raises(ValueError, match="exactly 15"):
        select_results_leagues(date(2026, 11, 29), DOMESTIC_LEAGUES[:10])


def test_score_parser_preserves_only_valid_non_negative_integer_scores():
    assert _score("2:1") == (2, 1)
    assert _score(" 0 : 0 ") == (0, 0)
    assert _score("1:-1") is None
    assert _score("1:x") is None
    assert _score(None) is None


def test_result_summary_derives_utc_from_documented_api_contract_and_keeps_source_identity():
    row = {
        "date": "2026-11-29",
        "time": "15:00",
        "homeTeam": "Liverpool",
        "awayTeam": "Sunderland",
        "score": "2:0",
        "ht_result": "1:0",
        "first_goal_time": 18,
        "first_goal_time_extra": 0,
        "goalless": False,
    }
    summary = _result_summary(row, DOMESTIC_LEAGUES[0])
    assert summary["kickoff_utc_derived_from_documented_api_contract"] == "2026-11-29T15:00:00Z"
    assert summary["identity_candidate"]["home_team"] == "Liverpool"
    assert summary["identity_candidate"]["away_team"] == "Sunderland"
    assert summary["valid_minimum_identity"] is True
    assert summary["score_parsed"] == {"home": 2, "away": 0}


class _Response:
    status = 200

    def __init__(self, body: bytes):
        self.body = body
        self.headers = {"Content-Type": "application/json"}

    def getcode(self):
        return self.status

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class _Opener:
    def __init__(self):
        self.urls = []

    def open(self, request, timeout=30):
        self.urls.append(request.full_url)
        payload = {
            "league": "premier",
            "season": "2026-2027",
            "count": 1,
            "matches": [{
                "date": "2026-11-28",
                "time": "15:00",
                "homeTeam": "Liverpool",
                "awayTeam": "Sunderland",
                "score": "2:0",
                "ht_result": "1:0",
                "first_goal_time": 18,
                "first_goal_time_extra": 0,
                "goalless": False,
            }],
            "source_url": "https://www.football-charts.com/",
            "attribution": "Data by football-charts.com",
        }
        return _Response(json.dumps(payload).encode())


def test_results_probe_retains_raw_response_and_does_not_exceed_ten_requests(tmp_path):
    opener = _Opener()
    report = probe_results(
        tmp_path,
        now=datetime(2026, 11, 29, 7, 0, tzinfo=timezone.utc),
        opener=opener,
        sleep_fn=lambda _: None,
    )
    assert len(opener.urls) == 10
    assert report["source"]["requests_attempted"] == 10
    assert report["summary"]["total_result_rows"] == 10
    assert report["summary"]["rows_with_valid_final_score"] == 10
    assert report["qualification"]["canonical_ingestion"] is False
    assert (tmp_path / "raw" / "premier.json").exists()
    assert (tmp_path / "raw" / "premier.headers.json").exists()


def test_results_probe_skips_after_fixture_probe_rate_limit(tmp_path):
    fixture_report = tmp_path / "fixture_report.json"
    fixture_report.write_text(json.dumps({"source": {"stop_reason": "RATE_LIMITED"}}))
    opener = _Opener()
    report = probe_results(
        tmp_path / "results",
        fixture_report_path=fixture_report,
        opener=opener,
        sleep_fn=lambda _: None,
    )
    assert opener.urls == []
    assert report["source"]["requests_attempted"] == 0
    assert report["qualification"]["status"] == "SKIPPED_AFTER_FIXTURE_STOP"


def test_daily_workflow_publishes_results_reports_to_diagnostics_branch():
    workflow = (
        Path(__file__).parents[1]
        / ".github"
        / "workflows"
        / "football_charts_fixture_quarantine.yml"
    ).read_text(encoding="utf-8")
    assert 'cp data/quarantine/football-charts-results/probe_report.json "$DEST/results_${DATE}_run_${GITHUB_RUN_ID}.json"' in workflow
    assert 'cp data/quarantine/football-charts-results/probe_report.md "$DEST/results_${DATE}_run_${GITHUB_RUN_ID}.md"' in workflow
    assert 'git -C diagnostics-reports add "diagnostics/football-charts/results_${DATE}_run_${GITHUB_RUN_ID}.json" "diagnostics/football-charts/results_${DATE}_run_${GITHUB_RUN_ID}.md"' in workflow
