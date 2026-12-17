import json
from datetime import date

from openfooty.csv_store import CsvStore
from openfooty.kickoff_recovery_queue import (
    build_kickoff_recovery_queue,
    write_kickoff_recovery_queue,
)


def _store(tmp_path):
    store = CsvStore(tmp_path)
    store.write_many_atomic(
        {
            "teams": [
                {"team_id": "t1", "name": "Home FC"},
                {"team_id": "t2", "name": "Away FC"},
                {"team_id": "t3", "name": "Other FC"},
            ],
            "fixtures": [
                {
                    "fixture_id": "f1",
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t2",
                    "kickoff_date": "2026-12-20",
                    "kickoff_time_local": "",
                    "kickoff_timezone": "Europe/London",
                    "status": "scheduled",
                },
                {
                    "fixture_id": "f2",
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t3",
                    "kickoff_date": "2026-12-21",
                    "kickoff_time_local": "",
                    "kickoff_timezone": "Europe/London",
                    "status": "scheduled",
                },
                {
                    "fixture_id": "f3",
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "home_team_id": "t2",
                    "away_team_id": "t3",
                    "kickoff_date": "2026-12-22",
                    "kickoff_time_local": "",
                    "kickoff_timezone": "Europe/London",
                    "status": "scheduled",
                },
                {
                    "fixture_id": "f4",
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t2",
                    "kickoff_date": "2026-12-23",
                    "kickoff_time_local": "",
                    "kickoff_timezone": "Europe/London",
                    "status": "scheduled",
                },
                {
                    "fixture_id": "f5",
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t3",
                    "kickoff_date": "2026-12-24",
                    "kickoff_time_local": "",
                    "kickoff_timezone": "Europe/London",
                    "status": "scheduled",
                },
            ],
            "source_observations": [
                {
                    "observation_id": "o1",
                    "dataset": "fixtures",
                    "entity_key": "eng pl|2026-12-21|home fc|other fc",
                    "field_name": "kickoff_time_local",
                    "observed_value": "15:00",
                    "source_id": "official",
                    "source_url": "https://official.example/f2",
                    "retrieved_at_utc": "2026-12-17T00:00:00Z",
                },
                {
                    "observation_id": "o2",
                    "dataset": "fixtures",
                    "entity_key": "eng pl|2026-12-22|away fc|other fc",
                    "field_name": "kickoff_utc",
                    "observed_value": "2026-12-22T15:00:00Z",
                    "source_id": "provider",
                    "source_url": "https://provider.example/f3",
                    "retrieved_at_utc": "2026-12-17T00:00:00Z",
                },
            ],
        }
    )
    return store


def _backfill():
    return {
        "skipped": [
            {"fixture_id": "f1", "reason": "skipped_no_utc"},
            {"fixture_id": "f2", "reason": "skipped_no_utc"},
            {"fixture_id": "f3", "reason": "skipped_no_utc"},
            {"fixture_id": "f4", "reason": "skipped_conflicting_utc"},
        ]
    }


def _readiness():
    return {
        "fixtures": [
            {"fixture_id": "f1", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
            {"fixture_id": "f2", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
            {"fixture_id": "f3", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
            {"fixture_id": "f4", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
            {"fixture_id": "f5", "primary_blocker": "MISSING_KICKOFF_CLOCK"},
        ]
    }


def test_recovery_queue_classifies_each_fixture(tmp_path):
    report = build_kickoff_recovery_queue(
        _store(tmp_path),
        _backfill(),
        _readiness(),
        today=date(2026, 12, 17),
    )

    by_id = {row["fixture_id"]: row for row in report["fixtures"]}
    assert by_id["f1"]["recovery_state"] == "NO_UTC_OBSERVATION"
    assert by_id["f2"]["recovery_state"] == "LOCAL_TIME_EVIDENCE"
    assert by_id["f3"]["recovery_state"] == "UNMAPPED_UTC_EVIDENCE"
    assert by_id["f4"]["recovery_state"] == "CONFLICTING_UTC_EVIDENCE"
    assert by_id["f5"]["recovery_state"] == "NOT_IN_BACKFILL"
    assert by_id["f2"]["evidence_sources"] == ["official"]
    assert by_id["f2"]["has_local_time_evidence"] is True
    assert report["summary"]["unresolved_fixtures"] == 5
    assert report["summary"]["readiness_any_missing_clock"] == 5
    assert report["summary"]["with_any_evidence"] == 2


def test_recovery_queue_prioritises_recent_fixtures_in_active_competitions(tmp_path):
    report = build_kickoff_recovery_queue(
        _store(tmp_path),
        _backfill(),
        _readiness(),
        today=date(2026, 12, 17),
    )

    assert report["summary"]["by_priority"] == {"P1": 5}
    assert all(row["priority"] == "P1" for row in report["fixtures"])


def test_recovery_queue_handles_missing_reports(tmp_path):
    report = build_kickoff_recovery_queue(
        _store(tmp_path), {}, {}, today=date(2026, 12, 17)
    )

    assert report["summary"]["unresolved_fixtures"] == 0
    assert report["fixtures"] == []


def test_recovery_queue_writes_report(tmp_path):
    report = build_kickoff_recovery_queue(
        _store(tmp_path), _backfill(), _readiness(), today=date(2026, 12, 17)
    )
    path = write_kickoff_recovery_queue(report, tmp_path / "out")

    assert path.name == "kickoff_recovery_queue.json"
    assert json.loads(path.read_text())["schema_version"] == "kickoff-recovery-queue-v1"


def test_collection_workflow_builds_queue_after_reconciliation():
    from pathlib import Path

    workflow = Path(".github/workflows/collect-football-data.yml").read_text(encoding="utf-8")

    assert workflow.index("reconcile-kickoff-readiness") < workflow.index(
        "kickoff-recovery-queue"
    )
