from __future__ import annotations

from pathlib import Path

from openfooty.completion_snapshot_merge import merge_completion_snapshot
from openfooty.csv_store import CsvStore
from openfooty.field_provenance import field_value_hash

FIXTURE = {
    "fixture_id": "fixture-1",
    "competition_id": "eng-pl",
    "season_id": "eng-pl:2026-27",
    "home_team_id": "team-1",
    "away_team_id": "team-2",
    "kickoff_date": "2026-12-19",
    "kickoff_time_local": "",
    "kickoff_timezone": "Europe/London",
    "status": "scheduled",
    "venue": "",
    "round": "17",
    "source_id": "openfootball",
    "source_url": "https://example.test/openfootball",
    "retrieved_at_utc": "2026-12-18T00:00:00Z",
    "parser_version": "test",
    "source_record_id": "fixture-1",
    "record_hash": "fixture-hash",
}

PROVENANCE = {
    "fixture_id": "fixture-1",
    "field_name": "kickoff_time_local",
    "field_value_hash": field_value_hash("20:00"),
    "source_id": "completion-evidence",
    "source_url": "https://example.test/evidence",
    "source_record_id": "source-1",
    "evidence_observation_id": "observation-1",
    "promotion_id": "promotion-1",
    "authority_class": "COMPLETION_EVIDENCE",
    "verified_at_utc": "2026-12-18T01:00:00Z",
    "valid_from_utc": "2026-12-18T01:00:00Z",
    "valid_to_utc": "",
    "provenance_status": "VERIFIED",
    "record_hash": "provenance-hash",
}


def _store(root: Path, fixture: dict[str, str], provenance: dict[str, str] | None) -> CsvStore:
    store = CsvStore(root)
    store.write("fixtures", [fixture])
    if provenance is not None:
        store.write("fixture_field_provenance", [provenance])
    return store


def test_merge_fills_empty_field_with_verified_provenance(tmp_path: Path) -> None:
    canonical = _store(tmp_path / "canonical", dict(FIXTURE), None)
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    _store(tmp_path / "snapshot", snapshot_fixture, dict(PROVENANCE))

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    fixture = canonical.read("fixtures")[0]
    assert fixture["kickoff_time_local"] == "20:00"
    provenance = canonical.read("fixture_field_provenance")
    by_field = {row["field_name"]: row for row in provenance}
    assert by_field["kickoff_time_local"]["source_id"] == "completion-evidence"
    assert by_field["kickoff_time_local"]["promotion_id"] == "promotion-1"
    assert by_field["status"]["source_id"] == "openfootball"
    assert report["summary"]["fields_filled"] == 1


def test_merge_corrects_unprovenanced_existing_value(tmp_path: Path) -> None:
    canonical = _store(
        tmp_path / "canonical",
        {**FIXTURE, "kickoff_time_local": "18:00"},
        None,
    )
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    _store(tmp_path / "snapshot", snapshot_fixture, dict(PROVENANCE))

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    assert canonical.read("fixtures")[0]["kickoff_time_local"] == "20:00"
    assert report["summary"]["fields_filled"] == 1
    assert report["summary"]["fields_corrected"] == 1


def test_merge_does_not_overwrite_provenanced_value(tmp_path: Path) -> None:
    canonical_provenance = {
        **PROVENANCE,
        "source_id": "official-source",
        "field_value_hash": field_value_hash("18:00"),
    }
    canonical = _store(
        tmp_path / "canonical",
        {**FIXTURE, "kickoff_time_local": "18:00"},
        canonical_provenance,
    )
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    _store(tmp_path / "snapshot", snapshot_fixture, dict(PROVENANCE))

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    assert canonical.read("fixtures")[0]["kickoff_time_local"] == "18:00"
    assert report["summary"]["fields_filled"] == 0
    assert report["summary"]["skipped_provenance_protected"] == 1


def test_merge_copies_snapshot_status_provenance(tmp_path: Path) -> None:
    canonical = _store(tmp_path / "canonical", dict(FIXTURE), None)
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    status_provenance = {
        **PROVENANCE,
        "field_name": "status",
        "field_value_hash": field_value_hash("scheduled"),
        "record_hash": "status-provenance-hash",
    }
    store = CsvStore(tmp_path / "snapshot")
    store.write("fixtures", [snapshot_fixture])
    store.write("fixture_field_provenance", [PROVENANCE, status_provenance])

    merge_completion_snapshot(tmp_path / "canonical", tmp_path / "snapshot")

    provenance = canonical.read("fixture_field_provenance")
    by_field = {row["field_name"]: row for row in provenance}
    assert by_field["status"]["source_id"] == "completion-evidence"


def test_merge_repairs_status_provenance_without_new_value(tmp_path: Path) -> None:
    canonical = _store(
        tmp_path / "canonical",
        {**FIXTURE, "kickoff_time_local": "20:00"},
        dict(PROVENANCE),
    )
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    _store(tmp_path / "snapshot", snapshot_fixture, dict(PROVENANCE))

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    provenance = canonical.read("fixture_field_provenance")
    by_field = {row["field_name"]: row for row in provenance}
    assert "status" in by_field
    assert report["summary"]["fields_filled"] == 0


def test_merge_copies_missing_parser_version(tmp_path: Path) -> None:
    canonical = _store(tmp_path / "canonical", {**FIXTURE, "parser_version": ""}, None)
    _store(tmp_path / "snapshot", dict(FIXTURE), None)

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    fixture = canonical.read("fixtures")[0]
    assert fixture["parser_version"] == FIXTURE["parser_version"]
    assert report["summary"]["fields_filled"] == 0


def test_merge_skips_value_without_verified_provenance(tmp_path: Path) -> None:
    canonical = _store(tmp_path / "canonical", dict(FIXTURE), None)
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    _store(tmp_path / "snapshot", snapshot_fixture, None)

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    assert canonical.read("fixtures")[0]["kickoff_time_local"] == ""
    assert report["summary"]["fields_filled"] == 0
    assert report["summary"]["skipped_without_provenance"] == 1


def test_merge_skips_superseded_provenance(tmp_path: Path) -> None:
    canonical = _store(tmp_path / "canonical", dict(FIXTURE), None)
    snapshot_fixture = {**FIXTURE, "kickoff_time_local": "20:00"}
    _store(
        tmp_path / "snapshot",
        snapshot_fixture,
        {**PROVENANCE, "valid_to_utc": "2026-12-18T02:00:00Z", "provenance_status": "SUPERSEDED"},
    )

    report = merge_completion_snapshot(
        tmp_path / "canonical", tmp_path / "snapshot"
    )

    assert canonical.read("fixtures")[0]["kickoff_time_local"] == ""
    assert report["summary"]["fields_filled"] == 0
