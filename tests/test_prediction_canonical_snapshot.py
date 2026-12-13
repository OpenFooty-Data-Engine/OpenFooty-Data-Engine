import csv

import pytest

from openfooty.prediction_canonical_snapshot import (
    CanonicalSnapshotError,
    validate_canonical_fixture_snapshot,
)
from openfooty.schemas import SCHEMAS


def _write(root, name, rows):
    with (root / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SCHEMAS[name])
        writer.writeheader()
        writer.writerows(rows)


def _provenance():
    return {
        "source_id": "sample-source",
        "source_url": "https://example.org/schedule.json",
        "retrieved_at_utc": "2026-11-28T10:00:00Z",
        "parser_version": "test-v1",
        "source_record_id": "record-1",
        "record_hash": "a" * 64,
    }


def _snapshot(root):
    teams = [
        {"team_id": "home", "name": "Home FC", "country": "England",
         "gender": "", "age_group": "", **_provenance()},
        {"team_id": "away", "name": "Away FC", "country": "England",
         "gender": "", "age_group": "", **_provenance()},
    ]
    fixtures = [{
        **_provenance(), "fixture_id": "fixture-1", "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27", "home_team_id": "home",
        "away_team_id": "away", "kickoff_date": "2026-12-01",
        "kickoff_time_local": "", "kickoff_timezone": "", "status": "unknown",
        "venue": "", "round": "",
    }]
    _write(root, "teams", teams)
    _write(root, "fixtures", fixtures)


def test_valid_nonempty_current_season_snapshot_passes_without_granting_readiness(tmp_path):
    _snapshot(tmp_path)
    result = validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")
    assert result["valid"] is True
    assert result["team_count"] == 2
    assert result["fixture_count"] == 1
    assert result["current_season_fixture_count"] == 1
    assert result["timezone_inference_performed"] is False
    assert result["lifecycle_verified"] is False
    assert result["prediction_readiness_granted"] is False


def test_missing_dataset_is_rejected(tmp_path):
    with pytest.raises(CanonicalSnapshotError, match="missing: teams.csv"):
        validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")


def test_empty_fixture_dataset_is_rejected(tmp_path):
    _snapshot(tmp_path)
    _write(tmp_path, "fixtures", [])
    with pytest.raises(CanonicalSnapshotError, match="empty: fixtures.csv"):
        validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")


def test_fixture_with_unknown_team_is_rejected(tmp_path):
    _snapshot(tmp_path)
    with (tmp_path / "fixtures.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[0]["away_team_id"] = "missing-team"
    _write(tmp_path, "fixtures", rows)
    with pytest.raises(CanonicalSnapshotError, match="absent from teams.csv"):
        validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")


def test_fixture_without_current_season_rows_is_rejected(tmp_path):
    _snapshot(tmp_path)
    with (tmp_path / "fixtures.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[0]["season_id"] = "eng-pl:2025-26"
    _write(tmp_path, "fixtures", rows)
    with pytest.raises(CanonicalSnapshotError, match="No canonical fixtures exist"):
        validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")


def test_missing_timezone_is_preserved_and_does_not_fail_snapshot_structure(tmp_path):
    _snapshot(tmp_path)
    result = validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")
    assert result["valid"] is True


def test_invalid_provenance_hash_is_rejected(tmp_path):
    _snapshot(tmp_path)
    with (tmp_path / "fixtures.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[0]["record_hash"] = "not-a-hash"
    _write(tmp_path, "fixtures", rows)
    with pytest.raises(CanonicalSnapshotError, match="record_hash"):
        validate_canonical_fixture_snapshot(tmp_path, current_season="2026-27")
