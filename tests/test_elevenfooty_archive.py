import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest

from openfooty.elevenfooty_archive import parse_archive


def _controls(path: Path) -> Path:
    permissions = {
        "discovery": True,
        "technical_evaluation": True,
        "quarantine_retention": True,
        "collection_retention": False,
        "canonical_ingestion": False,
        "analytics": False,
        "training": False,
        "evaluation": False,
        "prediction": False,
        "redistribution": False,
        "commercial_use": False,
    }
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "11footy": {
                "enabled": True,
                "rights_status": "SYNTHETIC_TEST_SCOPE",
                "status": "QUARANTINE_ONLY",
                "approved_use_scope": "Synthetic parser test only; quarantine retention is explicit.",
                "activity_permissions": permissions,
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }), encoding="utf-8")
    return path


def _zip(path: Path, matches: list[dict[str, str]], seasons=None) -> None:
    tables = {
        "teams.csv": [
            {"team_id": "1", "name": "Home FC"},
            {"team_id": "2", "name": "Away FC"},
        ],
        "competitions.csv": [
            {
                "competition_id": "1",
                "code": "PL",
                "name": "Premier League",
                "country": "England",
                "time_zone": "Europe/London",
            },
        ],
        "seasons.csv": seasons or [
            {
                "season_id": season_id,
                "competition_id": "1",
                "name": "2026-27",
                "first_match_on": "2026-08-01",
                "last_match_on": "2027-05-30",
            },
        ],
        "matches.csv": matches,
    }
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, rows in tables.items():
            buffer = io.StringIO(newline="")
            writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
            archive.writestr(name, buffer.getvalue())


def _row(
    match_id: str = "m1",
    status: str = "played",
    kickoff: str = "2026-08-01T15:00:00Z",
    season_id: str = "270",
) -> dict[str, str]:
    return {
        "match_id": match_id,
        "season_id": season_id,
        "competition_code": "PL",
        "kickoff_utc": kickoff,
        "kickoff_precision": "minute",
        "local_date": "2026-08-01",
        "home_team_id": "1",
        "away_team_id": "2",
        "status": status,
        "home_goals": "2" if status == "played" else "",
        "away_goals": "1" if status == "played" else "",
        "matchday": "1",
    }


def test_parse_archive_preserves_source_ids_and_marks_prediction_rows_for_review(
    tmp_path: Path,
) -> None:
    archive = tmp_path / "sample.zip"
    _zip(
        archive,
        [
            _row(),
            _row("m2", "scheduled", "2027-01-01T15:00:00Z"),
        ],
    )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    controls = _controls(tmp_path / "controls.json")
    report = parse_archive(
        archive,
        tmp_path / "out",
        retrieved_at_utc="2026-11-24T00:00:00Z",
        expected_sha256=digest,
        expected_size=archive.stat().st_size,
        control_path=controls,
    )
    payload = json.loads((tmp_path / "out" / "matches.json").read_text())
    assert report["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert report["source_permissions"]["activity_permissions"]["training"] is False
    assert report["source_permissions"]["activity_permissions"]["prediction"] is False
    assert report["match_rows"] == 2
    assert report["current_season_epl"]["status_counts"] == {
        "played": 1,
        "scheduled": 1,
    }
    assert payload["records"][0]["source_record_id"] == "m1"
    assert payload["records"][0]["historical_training_candidate"] is True
    assert payload["records"][1]["prediction_review_required"] is True
    assert payload["records"][1]["future_prediction_candidate"] is False
    assert payload["records"][1]["home_team_name"] == "Home FC"
    assert (tmp_path / "out" / "england.premier-league.csv.zip").exists()


def test_parse_archive_emits_only_current_and_previous_seasons(tmp_path: Path) -> None:
    archive = tmp_path / "sample.zip"
    seasons = [
        {"season_id": "268", "competition_id": "1", "name": "2024-25",
         "first_match_on": "2024-08-01", "last_match_on": "2025-05-30"},
        {"season_id": "269", "competition_id": "1", "name": "2025-26",
         "first_match_on": "2025-08-01", "last_match_on": "2026-05-30"},
        {"season_id": "270", "competition_id": "1", "name": "2026-27",
         "first_match_on": "2026-08-01", "last_match_on": "2027-05-30"},
    ]
    _zip(archive, [
        _row("old", season_id="268", kickoff="2024-09-01T15:00:00Z"),
        _row("previous", season_id="269", kickoff="2025-09-01T15:00:00Z"),
        _row("current", season_id="270", kickoff="2026-09-01T15:00:00Z"),
    ], seasons=seasons)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    report = parse_archive(
        archive, tmp_path / "out", retrieved_at_utc="2026-11-24T00:00:00Z",
        expected_sha256=digest, expected_size=archive.stat().st_size,
        control_path=_controls(tmp_path / "controls.json"),
    )
    payload = json.loads((tmp_path / "out" / "matches.json").read_text())
    assert report["archive_match_rows"] == 3
    assert report["match_rows"] == 2
    assert report["in_scope_match_rows"] == 2
    assert report["out_of_scope_match_rows_excluded"] == 1
    assert report["active_season_scope"]["current_season_id"] == "270"
    assert report["active_season_scope"]["previous_season_id"] == "269"
    assert {row["source_record_id"] for row in payload["records"]} == {"previous", "current"}


def test_parse_archive_rejects_duplicate_match_ids(tmp_path: Path) -> None:
    archive = tmp_path / "sample.zip"
    _zip(
        archive,
        [
            _row("dup"),
            _row("dup", "scheduled", "2027-01-01T15:00:00Z"),
        ],
    )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="duplicate match IDs"):
        parse_archive(
            archive,
            tmp_path / "out",
            retrieved_at_utc="2026-11-24T00:00:00Z",
            expected_sha256=digest,
            expected_size=archive.stat().st_size,
            control_path=controls,
        )


def test_parse_archive_rejects_non_utc_kickoff(tmp_path: Path) -> None:
    archive = tmp_path / "sample.zip"
    _zip(archive, [_row(kickoff="2026-08-01T15:00:00+01:00")])
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="must be UTC"):
        parse_archive(
            archive,
            tmp_path / "out",
            retrieved_at_utc="2026-11-24T00:00:00Z",
            expected_sha256=digest,
            expected_size=archive.stat().st_size,
            control_path=controls,
        )


def test_parse_archive_rejects_wrong_archive_hash(tmp_path: Path) -> None:
    archive = tmp_path / "sample.zip"
    _zip(archive, [_row()])
    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        parse_archive(
            archive,
            tmp_path / "out",
            retrieved_at_utc="2026-11-24T00:00:00Z",
            expected_sha256="0" * 64,
            expected_size=archive.stat().st_size,
            control_path=controls,
        )
