import json

import pytest

from openfooty import cli
from openfooty.schedule_freshness import (
    compare_schedule_events,
    compare_schedule_files,
    compare_qualification_directories,
)


def event(event_id, kickoff, status="notstarted", home=10, away=20):
    return {
        "id": event_id,
        "startTimestamp": kickoff,
        "status": {"type": status},
        "homeTeam": {"id": home, "name": "Home"},
        "awayTeam": {"id": away, "name": "Away"},
    }


def test_snapshot_diff_detects_additions_removals_kickoff_and_status_changes():
    previous = [
        event(1, 1000),
        event(2, 2000),
        event(3, 3000, status="notstarted"),
    ]
    current = [
        event(1, 1100, status="postponed"),
        event(3, 3000, status="finished"),
        event(4, 4000),
    ]

    report = compare_schedule_events(
        previous,
        current,
        requested_date_utc="2026-11-21",
        previous_captured_at_utc="2026-11-20T10:00:00Z",
        current_captured_at_utc="2026-11-20T16:00:00Z",
    )

    assert report["changes"]["added_event_ids"] == ["4"]
    assert report["changes"]["removed_event_ids"] == ["2"]
    assert report["summary"]["kickoff_changes"] == 1
    assert report["summary"]["status_changes"] == 2
    assert report["requested_date_utc"] == "2026-11-21"
    assert report["previous_captured_at_utc"] == "2026-11-20T10:00:00Z"
    assert report["current_captured_at_utc"] == "2026-11-20T16:00:00Z"


def test_snapshot_diff_detects_team_identity_changes_and_preserves_inputs():
    previous = [event(1, 1000)]
    current = [event(1, 1000, home=99)]
    previous_before = json.dumps(previous, sort_keys=True)
    current_before = json.dumps(current, sort_keys=True)

    report = compare_schedule_events(previous, current)

    assert report["summary"]["team_identity_changes"] == 1
    assert report["changes"]["team_identity_changed"][0]["current"]["home_team_id"] == "99"
    assert json.dumps(previous, sort_keys=True) == previous_before
    assert json.dumps(current, sort_keys=True) == current_before


def test_snapshot_diff_reports_duplicate_and_missing_event_ids():
    previous = [event(1, 1000), event(1, 1001), {"startTimestamp": 2000}]
    current = [event(2, 3000), None]

    report = compare_schedule_events(previous, current)

    assert report["previous_snapshot"]["duplicate_event_ids"] == 1
    assert report["previous_snapshot"]["missing_event_ids"] == 1
    assert report["current_snapshot"]["invalid_event_rows"] == 1
    assert report["summary"]["duplicate_event_ids_across_snapshots"] == 1
    assert report["summary"]["missing_event_ids_across_snapshots"] == 1


def test_snapshot_diff_does_not_treat_status_as_prediction_or_infer_missing_data():
    report = compare_schedule_events(
        [event(1, 1000, status="notstarted")],
        [event(1, 1000, status="postponed")],
    )

    assert report["changes"]["status_changed"] == [{
        "event_id": "1",
        "previous_status": "notstarted",
        "current_status": "postponed",
    }]
    assert any("no status is inferred" in item for item in report["limitations"])


def test_compare_schedule_files_rejects_different_requested_dates(tmp_path):
    previous = tmp_path / "previous.json"
    current = tmp_path / "current.json"
    previous.write_text(json.dumps({"date": "2026-11-21", "events": []}))
    current.write_text(json.dumps({"date": "2026-11-22", "events": []}))

    with pytest.raises(ValueError, match="different payload dates"):
        compare_schedule_files(previous, current)


def test_compare_schedule_files_loads_events_and_date(tmp_path):
    previous = tmp_path / "previous.json"
    current = tmp_path / "current.json"
    previous.write_text(json.dumps({"date": "2026-11-21", "events": [event(1, 1000)]}))
    current.write_text(json.dumps({"date": "2026-11-21", "events": [event(1, 1000), event(2, 2000)]}))

    report = compare_schedule_files(previous, current)

    assert report["requested_date_utc"] == "2026-11-21"
    assert report["summary"]["added_events"] == 1



def test_cli_schedule_diff_writes_valid_json_report(tmp_path, monkeypatch, capsys):
    previous = tmp_path / "previous.raw"
    current = tmp_path / "current.raw"
    output = tmp_path / "diff.json"
    previous.write_text(json.dumps({
        "date": "2026-11-21", "events": [event(1, 1000)]
    }))
    current.write_text(json.dumps({
        "date": "2026-11-21", "events": [event(1, 1000), event(2, 2000)]
    }))
    monkeypatch.setattr(
        "sys.argv",
        [
            "openfooty", "schedule-diff", str(previous), str(current),
            "--previous-captured-at-utc", "2026-11-20T10:00:00Z",
            "--current-captured-at-utc", "2026-11-20T16:00:00Z",
            "--output", str(output),
        ],
    )

    cli.main()

    saved = json.loads(output.read_text(encoding="utf-8"))
    printed = json.loads(capsys.readouterr().out)
    assert saved["summary"]["added_events"] == 1
    assert printed["summary"]["added_events"] == 1
    assert saved["provider_requests_attempted"] == 0



def make_qualification_dir(root, requested_date, captured_at, page_events):
    root.mkdir(parents=True, exist_ok=True)
    results = []
    for name, events in page_events.items():
        raw_file = f"{name}.raw"
        (root / raw_file).write_text(json.dumps({"events": events}), encoding="utf-8")
        results.append({
            "name": name,
            "raw_file": raw_file,
            "retrieved_at_utc": captured_at,
            "schedule_summary": {"requested_date_utc": requested_date},
        })
    (root / "qualification_report.json").write_text(
        json.dumps({
            "source_id": "sportsapipro",
            "generated_at_utc": captured_at,
            "results": results,
        }),
        encoding="utf-8",
    )


def test_qualification_directory_diff_compares_matching_date_page_samples(tmp_path):
    previous = tmp_path / "previous"
    current = tmp_path / "current"
    make_qualification_dir(
        previous, "2026-11-21", "2026-11-20T06:00:00Z", {
            "next_day_schedule": [event(1, 1000), event(2, 2000)],
            "next_day_schedule_page_2": [event(3, 3000)],
            "next_day_schedule_last_page": [event(4, 4000)],
        },
    )
    make_qualification_dir(
        current, "2026-11-21", "2026-11-20T18:00:00Z", {
            "next_day_schedule": [
                event(1, 1000, status="postponed"),
                event(2, 2500),
            ],
            "next_day_schedule_page_2": [event(3, 3000)],
            "next_day_schedule_last_page": [event(5, 5000)],
        },
    )

    report = compare_qualification_directories(current, previous_dir=previous)

    assert report["decision"] == "SNAPSHOT_COMPARISON_COMPLETE"
    assert report["requested_date_utc"] == "2026-11-21"
    assert report["previous_captured_at_utc"] == "2026-11-20T06:00:00Z"
    assert report["current_captured_at_utc"] == "2026-11-20T18:00:00Z"
    assert report["summary"]["added_events"] == 1
    assert report["summary"]["removed_events"] == 1
    assert report["summary"]["kickoff_changes"] == 1
    assert report["summary"]["status_changes"] == 1
    assert report["provider_requests_attempted"] == 0


def test_qualification_directory_diff_skips_different_target_dates(tmp_path):
    previous = tmp_path / "previous"
    current = tmp_path / "current"
    make_qualification_dir(
        previous, "2026-11-21", "2026-11-20T18:00:00Z",
        {"next_day_schedule": [event(1, 1000)]},
    )
    make_qualification_dir(
        current, "2026-11-22", "2026-11-21T06:00:00Z",
        {"next_day_schedule": [event(1, 1000)]},
    )

    report = compare_qualification_directories(current, previous_dir=previous)

    assert report["decision"] == "SKIPPED_DIFFERENT_REQUESTED_DATE"
    assert report["previous_requested_date_utc"] == "2026-11-21"
    assert report["current_requested_date_utc"] == "2026-11-22"
    assert report["provider_requests_attempted"] == 0


def test_qualification_directory_diff_marks_first_snapshot(tmp_path):
    current = tmp_path / "current"
    make_qualification_dir(
        current, "2026-11-21", "2026-11-20T06:00:00Z",
        {"next_day_schedule": [event(1, 1000)]},
    )

    report = compare_qualification_directories(current)

    assert report["decision"] == "FIRST_SNAPSHOT_NO_COMPARISON"
    assert report["current_event_rows"] == 1
    assert report["provider_requests_attempted"] == 0
