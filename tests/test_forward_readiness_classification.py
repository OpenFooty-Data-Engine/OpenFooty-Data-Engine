from __future__ import annotations

from openfooty.forward_readiness_classification import classify_forward_report


def test_classifies_ready_history_and_statistics_blockers():
    forward = {
        "generated_at_utc": "2026-12-19T12:00:00Z",
        "run_date_utc": "2026-12-19",
        "records": [
            {
                "fixture_id": "ready",
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
                "kickoff_utc": "2026-12-20T12:00:00Z",
                "readiness_status": "LIMITED",
                "block_reasons": [],
                "package_path": "ready.json",
            },
            {
                "fixture_id": "history",
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
                "kickoff_utc": "2026-12-20T12:00:00Z",
                "readiness_status": "BLOCKED",
                "block_reasons": ["INSUFFICIENT_HISTORY"],
                "package_path": None,
            },
            {
                "fixture_id": "tactics",
                "competition_id": "de-bundesliga",
                "season_id": "de-bundesliga:2026-27",
                "kickoff_utc": "2026-12-20T12:00:00Z",
                "readiness_status": "BLOCKED",
                "block_reasons": ["PACKAGE_READINESS_BLOCKED:home:tactics"],
                "package_path": "tactics.json",
            },
        ],
    }
    package = {
        "response_v2": {
            "team_profiles": {
                "home": {
                    "recent_matches": [{
                        "statistics": {"shots": 10},
                        "source_provenance": [{"source_id": "cornerflick"}],
                    }]
                },
                "away": {"recent_matches": []},
            }
        }
    }
    report = classify_forward_report(
        forward, package_loader=lambda path: package if str(path) == "tactics.json" else None
    )
    assert report["status_counts"] == {"LIMITED": 1, "BLOCKED": 2}
    assert report["reason_counts"]["READY"] == 1
    assert report["reason_counts"]["INSUFFICIENT_HISTORY"] == 1
    assert report["recoverable_count"] == 2
    assert report["unrecoverable_count"] == 1
    tactics = next(row for row in report["fixtures"] if row["fixture_id"] == "tactics")
    assert tactics["candidate_providers"] == ["cornerflick", "pitchapi", "espn"]
    assert tactics["statistics_sources"] == ["cornerflick"]
    assert report["by_competition"] == [
        {"competition_id": "de-bundesliga", "FULL": 0, "LIMITED": 0, "BLOCKED": 1},
        {"competition_id": "eng-pl", "FULL": 0, "LIMITED": 1, "BLOCKED": 1},
    ]


def test_identity_blocker_is_not_marked_recoverable_automatically():
    report = classify_forward_report({
        "records": [{
            "fixture_id": "f",
            "competition_id": "eng-pl",
            "readiness_status": None,
            "block_reasons": ["FIXTURE_IDENTITY_UNRESOLVED"],
        }]
    })
    fixture = report["fixtures"][0]
    assert fixture["recoverable"] is False
    assert "owner identity approval" in fixture["recovery_worker"]
