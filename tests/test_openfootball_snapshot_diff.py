from __future__ import annotations

import json

import pytest

from openfooty.openfootball_snapshot_diff import (
    build_snapshot,
    compare_snapshots,
    run_diff,
)


def _envelope(
    competition_id: str,
    fixture_id: str,
    *,
    date: str = "2026-12-01",
    time: str = "15:00",
    status: str = "unknown",
    payload_hash: str = "a" * 64,
    canonical_ingestion: bool = False,
) -> dict:
    return {
        "registry_source_id": "openfootball",
        "provider_source_id": "openfootball_football_json",
        "competition_id": competition_id,
        "season_id": f"{competition_id}:2026-27",
        "payload_sha256": payload_hash,
        "retrieved_at_utc": "2026-11-23T14:00:00Z",
        "source_url": f"https://github.com/openfootball/football.json/{competition_id}.json",
        "canonical_ingestion": canonical_ingestion,
        "prediction_use_authorized": True,
        "normalized_records": {
            "fixtures": [
                {
                    "fixture_id": fixture_id,
                    "competition_id": competition_id,
                    "season_id": f"{competition_id}:2026-27",
                    "home_team_id": f"{competition_id}:home",
                    "away_team_id": f"{competition_id}:away",
                    "kickoff_date": date,
                    "kickoff_time_local": time,
                    "kickoff_timezone": "",
                    "status": status,
                    "round": "Matchday 12",
                    "venue": "",
                    "source_record_id": "",
                    "source_url": f"https://github.com/openfootball/football.json/{competition_id}.json",
                    "retrieved_at_utc": "2026-11-23T14:00:00Z",
                    "parser_version": "2",
                    "record_hash": "",
                }
            ]
        },
    }


def _write_envelope(directory, filename: str, envelope: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / filename).write_text(json.dumps(envelope), encoding="utf-8")


def test_build_snapshot_preserves_provenance_and_unknown_future_candidate(tmp_path):
    observations = tmp_path / "observations"
    _write_envelope(
        observations,
        "premier-league.json",
        _envelope("eng-pl", "fixture-1"),
    )

    snapshot = build_snapshot(observations)

    assert snapshot["source_id"] == "openfootball"
    assert snapshot["fixture_count"] == 1
    assert snapshot["fixtures"][0]["status"] == "unknown"
    assert snapshot["fixtures"][0]["future_date_candidate"] is True
    assert snapshot["fixtures"][0]["kickoff_timezone"] == ""
    assert snapshot["fixtures"][0]["source_record_id"] is None
    assert snapshot["fixtures"][0]["payload_sha256"] == "a" * 64
    assert snapshot["canonical_ingestion"] is False
    assert snapshot["prediction_use_authorized"] is True
    assert snapshot["training_use_authorized"] is True


def test_first_snapshot_has_null_change_counts():
    current = {
        "source_id": "openfootball",
        "season_scope": "configured 2026/27 source files",
        "generated_at_utc": "2026-11-23T14:00:00Z",
        "fixture_count": 1,
        "unique_fixture_ids": 1,
        "duplicate_fixture_ids": [],
        "competition_payload_sha256": {"eng-pl": "a" * 64},
        "fixtures": [],
    }

    report = compare_snapshots(None, current)

    assert report["baseline_available"] is False
    assert report["change_counts"] is None
    assert report["duplicate_identity_counts"]["previous"] is None
    assert report["provider_requests_made_by_diff"] == 0


def test_compare_detects_new_missing_and_kickoff_changes_without_classifying_reschedule():
    base = {
        "source_id": "openfootball",
        "season_scope": "configured 2026/27 source files",
        "generated_at_utc": "2026-11-22T14:00:00Z",
        "fixture_count": 2,
        "unique_fixture_ids": 2,
        "duplicate_fixture_ids": [],
        "competition_payload_sha256": {"eng-pl": "a" * 64},
        "fixtures": [
            {
                "fixture_id": "old-1", "competition_id": "eng-pl", "season_id": "2026-27",
                "home_team_id": "home-1", "away_team_id": "away-1",
                "kickoff_date": "2026-12-01", "kickoff_time_local": "15:00",
                "kickoff_timezone": "", "status": "unknown", "round": "MD12",
                "venue": "", "payload_sha256": "a" * 64,
            },
            {
                "fixture_id": "old-2", "competition_id": "eng-pl", "season_id": "2026-27",
                "home_team_id": "home-2", "away_team_id": "away-2",
                "kickoff_date": "2026-12-02", "kickoff_time_local": "15:00",
                "kickoff_timezone": "", "status": "unknown", "round": "MD12",
                "venue": "", "payload_sha256": "a" * 64,
            },
        ],
    }
    current = {
        **base,
        "generated_at_utc": "2026-11-23T14:00:00Z",
        "fixture_count": 2,
        "unique_fixture_ids": 2,
        "competition_payload_sha256": {"eng-pl": "b" * 64},
        "fixtures": [
            {
                **base["fixtures"][0],
                "fixture_id": "new-1",
                "kickoff_date": "2026-12-03",
                "kickoff_time_local": "17:30",
                "payload_sha256": "b" * 64,
            },
            {
                "fixture_id": "new-3", "competition_id": "eng-pl", "season_id": "2026-27",
                "home_team_id": "home-3", "away_team_id": "away-3",
                "kickoff_date": "2026-12-04", "kickoff_time_local": "15:00",
                "kickoff_timezone": "", "status": "unknown", "round": "MD12",
                "venue": "", "payload_sha256": "b" * 64,
            },
        ],
    }

    report = compare_snapshots(base, current)

    kinds = [kind for item in report["changes"] for kind in item["change_types"]]
    assert "kickoff_date_changed" in kinds
    assert "kickoff_time_changed" in kinds
    assert "missing_from_latest_snapshot" in kinds
    assert "new_in_latest_snapshot" in kinds
    assert all(item["review_required"] for item in report["changes"])
    assert "kickoff changes are not called rescheduled" in report["interpretation"]


def test_duplicate_natural_identity_is_held_as_ambiguous():
    snapshot = {
        "source_id": "openfootball",
        "season_scope": "configured 2026/27 source files",
        "generated_at_utc": "2026-11-23T14:00:00Z",
        "fixture_count": 2,
        "unique_fixture_ids": 2,
        "duplicate_fixture_ids": [],
        "competition_payload_sha256": {"eng-pl": "a" * 64},
        "fixtures": [
            {
                "fixture_id": "one", "competition_id": "eng-pl", "season_id": "2026-27",
                "home_team_id": "home", "away_team_id": "away",
                "kickoff_date": "2026-12-01", "kickoff_time_local": "15:00",
                "kickoff_timezone": "", "status": "unknown", "round": "MD12",
                "venue": "", "payload_sha256": "a" * 64,
            },
            {
                "fixture_id": "two", "competition_id": "eng-pl", "season_id": "2026-27",
                "home_team_id": "home", "away_team_id": "away",
                "kickoff_date": "2026-12-02", "kickoff_time_local": "15:00",
                "kickoff_timezone": "", "status": "unknown", "round": "MD12",
                "venue": "", "payload_sha256": "a" * 64,
            },
        ],
    }

    report = compare_snapshots(snapshot, snapshot)

    assert report["duplicate_identity_counts"]["current"] == 1
    assert report["changes"][0]["change_types"] == ["ambiguous_duplicate_pairing"]


def test_build_snapshot_rejects_canonical_ingestion(tmp_path):
    observations = tmp_path / "observations"
    _write_envelope(
        observations,
        "bad.json",
        _envelope("eng-pl", "fixture-1", canonical_ingestion=True),
    )

    with pytest.raises(ValueError, match="canonical ingestion"):
        build_snapshot(observations)


def test_run_diff_writes_report_and_advances_baseline(tmp_path):
    observations = tmp_path / "observations"
    baseline = tmp_path / "cache" / "snapshot.json"
    output = tmp_path / "reports" / "diff.json"
    _write_envelope(observations, "one.json", _envelope("eng-pl", "fixture-1"))

    first = run_diff(observations, baseline, output)
    assert first["baseline_available"] is False
    assert baseline.is_file()
    assert output.is_file()

    second = run_diff(observations, baseline, output)
    assert second["baseline_available"] is True
    assert second["change_counts"]["changed_identity_count"] == 0
    assert second["change_counts"]["unchanged_identity_count"] == 1


def test_build_snapshot_refuses_to_replace_baseline_with_empty_observations(tmp_path):
    observations = tmp_path / "observations"
    observations.mkdir()
    with pytest.raises(ValueError, match="snapshot is empty"):
        build_snapshot(observations)


def test_payload_hash_changes_are_reported_separately_from_fixture_changes():
    old = {
        "source_id": "openfootball",
        "season_scope": "configured 2026/27 source files",
        "generated_at_utc": "2026-11-22T14:00:00Z",
        "fixture_count": 1,
        "unique_fixture_ids": 1,
        "duplicate_fixture_ids": [],
        "competition_payload_sha256": {"eng-pl": "a" * 64},
        "fixtures": [
            {
                "fixture_id": "same", "competition_id": "eng-pl", "season_id": "2026-27",
                "home_team_id": "home", "away_team_id": "away",
                "kickoff_date": "2026-12-01", "kickoff_time_local": "15:00",
                "kickoff_timezone": "", "status": "unknown", "round": "MD12",
                "venue": "", "payload_sha256": "a" * 64,
            }
        ],
    }
    new = {
        **old,
        "generated_at_utc": "2026-11-23T14:00:00Z",
        "competition_payload_sha256": {"eng-pl": "b" * 64},
        "fixtures": [{**old["fixtures"][0], "payload_sha256": "b" * 64}],
    }

    report = compare_snapshots(old, new)

    assert report["change_counts"]["changed_identity_count"] == 0
    assert report["change_counts"]["unchanged_identity_count"] == 1
    assert report["payload_hash_changes"] == [
        {
            "competition_id": "eng-pl",
            "previous_sha256": "a" * 64,
            "current_sha256": "b" * 64,
        }
    ]


def test_build_snapshot_uses_latest_observation_and_preserves_history(tmp_path):
    observations = tmp_path / "observations"
    older = _envelope("eng-pl", "old-fixture", date="2026-12-01", payload_hash="a" * 64)
    newer = _envelope("eng-pl", "new-fixture", date="2026-12-02", payload_hash="b" * 64)
    older["retrieved_at_utc"] = "2026-11-22T14:00:00Z"
    newer["retrieved_at_utc"] = "2026-11-23T14:00:00Z"
    _write_envelope(observations, "older.json", older)
    _write_envelope(observations, "newer.json", newer)

    snapshot = build_snapshot(observations)

    assert snapshot["fixture_count"] == 1
    assert snapshot["fixtures"][0]["fixture_id"] == "new-fixture"
    assert snapshot["source_observation_count"] == 2
    assert snapshot["superseded_observation_count"] == 1
    assert snapshot["competition_payload_sha256"]["eng-pl"] == "b" * 64
    assert len(snapshot["observation_history"]["eng-pl"]) == 2


def test_build_snapshot_rejects_conflicting_latest_observations(tmp_path):
    observations = tmp_path / "observations"
    first = _envelope("eng-pl", "fixture-1", payload_hash="a" * 64)
    second = _envelope("eng-pl", "fixture-2", payload_hash="b" * 64)
    _write_envelope(observations, "first.json", first)
    _write_envelope(observations, "second.json", second)

    with pytest.raises(ValueError, match="Conflicting latest"):
        build_snapshot(observations)

def test_legacy_false_prediction_flag_does_not_block_public_snapshot_use(tmp_path):
    observations = tmp_path / "observations"
    envelope = _envelope("eng-pl", "fixture-legacy")
    envelope["prediction_use_authorized"] = False
    _write_envelope(observations, "legacy.json", envelope)

    snapshot = build_snapshot(observations)

    assert snapshot["fixture_count"] == 1
    assert snapshot["prediction_use_authorized"] is True
    assert snapshot["training_use_authorized"] is True
