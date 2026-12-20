"""Regression tests for the next ANDE LaLiga batches and the offline builder."""

from __future__ import annotations

import csv
import json
import socket
from pathlib import Path

import pytest

from openfooty.csv_exchange.submission import import_submission
from openfooty.csv_store import CsvStore
from scripts.build_ande_batch import (
    EXPECTED_MD1,
    BatchBuildError,
    IdentityGateError,
    _parse,
    _team_names,
    build_batch,
    reproduce_identity,
    select_fixtures,
    validate_batch_identity,
)

SOURCE = Path("data/reference/openfootball_espana_2026-27_1-liga.txt")


def _gate():
    return reproduce_identity(SOURCE.read_text(encoding="utf-8"))


def _data():
    gate = _gate()
    return _parse(
        SOURCE.read_text(encoding="utf-8"),
        gate["parameterization"]["competition_id"],
        gate["parameterization"]["season_id"],
    )


def _build_both(tmp_path: Path):
    data_dir = tmp_path / "data"
    submissions = tmp_path / "submissions"
    common = {
        "created_at_utc": "2026-12-20T00:00:00Z",
        "data_dir": data_dir,
        "submissions_dir": submissions,
        "fill": True,
        "import_now": True,
    }
    batch_a = build_batch(
        round_name="Matchday 1",
        batch_id="ANDE-ES-LALIGA-2026-27-MD1B",
        output=submissions / "ANDE-ES-LALIGA-2026-27-MD1B",
        date_from="2026-08-25",
        date_to="2026-08-27",
        **common,
    )
    batch_b = build_batch(
        round_name="Matchday 2",
        batch_id="ANDE-ES-LALIGA-2026-27-MD2",
        output=submissions / "ANDE-ES-LALIGA-2026-27-MD2",
        **common,
    )
    return batch_a, batch_b, data_dir, submissions


def test_identity_gate_reproduces_all_six_md1_keys():
    gate = _gate()
    assert gate["parameterization"] == {
        "competition_id": "es-la-liga",
        "season_id": "es-la-liga:2026-27",
        "part_order": "competition,season,date,time,[timezone],round,home,away",
    }
    assert gate["summary"]["generated"] == 6
    assert gate["summary"]["expected"] == 6
    assert gate["summary"]["matches"] == 6
    assert gate["summary"]["mismatches"] == 0
    assert gate["summary"]["gate_result"] == "PASS"
    assert len(gate["entries"]) == 6
    assert all(entry["match"] is True for entry in gate["entries"])


def test_identity_gate_fails_closed_on_altered_key(tmp_path: Path):
    altered = dict(EXPECTED_MD1)
    first = next(iter(altered))
    altered[first] = "openfootball:fixture:00000000000000000000"
    with pytest.raises(IdentityGateError):
        reproduce_identity(SOURCE.read_text(encoding="utf-8"), expected=altered)
    output = tmp_path / "blocked"
    with pytest.raises(IdentityGateError):
        build_batch(
            round_name="Matchday 2",
            batch_id="ANDE-ES-LALIGA-2026-27-MD2",
            output=output,
            created_at_utc="2026-12-20T00:00:00Z",
            data_dir=tmp_path / "data",
            submissions_dir=tmp_path / "subs",
            fill=True,
            import_now=False,
            expected_md1=altered,
        )
    assert not output.exists()
    assert not (tmp_path / "data" / "completion_candidates.csv").exists()


def test_batch_a_selects_exactly_four_postponed_md1_fixtures():
    data = _data()
    fixtures = select_fixtures(
        data, "Matchday 1", date_from="2026-08-25", date_to="2026-08-27",
    )
    assert len(fixtures) == 4
    assert {row["kickoff_date"] for row in fixtures} == {
        "2026-08-25", "2026-08-26", "2026-08-27",
    }
    assert not {row["fixture_id"] for row in fixtures} & set(EXPECTED_MD1.values())


def test_batch_b_selects_exactly_ten_md2_fixtures():
    data = _data()
    fixtures = select_fixtures(data, "Matchday 2")
    assert len(fixtures) == 10
    assert {row["kickoff_date"] for row in fixtures} == {
        "2026-08-20", "2026-08-21", "2026-08-22",
        "2026-08-23", "2026-08-24",
    }


def test_md3_to_md7_are_selectable():
    data = _data()
    for round_name in ("Matchday 3", "Matchday 4", "Matchday 5", "Matchday 6", "Matchday 7"):
        assert len(select_fixtures(data, round_name)) == 10


def test_md8_is_deferred():
    data = _data()
    with pytest.raises(BatchBuildError):
        select_fixtures(data, "Matchday 8")


def test_md4_and_md7_have_one_missing_kickoff_each():
    data = _data()
    for round_name in ("Matchday 4", "Matchday 7"):
        fixtures = select_fixtures(data, round_name)
        assert len([row for row in fixtures if not row["kickoff_time_local"]]) == 1


def test_md6_missing_result_stays_blank(tmp_path: Path):
    data = _data()
    fixtures = select_fixtures(data, "Matchday 6")
    result_ids = {row["fixture_id"] for row in data["results"]}
    missing = [row for row in fixtures if row["fixture_id"] not in result_ids]
    missing_kickoff = [row for row in fixtures if not row["kickoff_time_local"]]
    assert len(missing) == 1
    assert len(missing_kickoff) == 1
    batch = build_batch(
        round_name="Matchday 6",
        batch_id="ANDE-ES-LALIGA-2026-27-MD6",
        output=tmp_path / "md6",
        created_at_utc="2026-12-20T00:00:00Z",
        data_dir=tmp_path / "data",
        submissions_dir=tmp_path / "subs",
        fill=True,
        import_now=True,
    )
    assert batch["completed"] == 43
    assert batch["unresolved"] == 27
    root = Path(batch["returned"]).parent.parent
    rows = list(csv.DictReader(open(root / "package" / "results.csv")))
    missing_rows = [row for row in rows if row["entity_key"] == missing[0]["fixture_id"]]
    assert len(missing_rows) == 4
    assert all(row["proposed_value"] == "" for row in missing_rows)
    fixture_rows = list(csv.DictReader(open(root / "package" / "fixtures.csv")))
    kickoff_rows = [
        row for row in fixture_rows
        if row["entity_key"] == missing_kickoff[0]["fixture_id"]
        and row["field_name"] == "kickoff_time_local"
    ]
    assert len(kickoff_rows) == 1
    assert kickoff_rows[0]["proposed_value"] == ""
    text = (root / "SUBMISSION.md").read_text(encoding="utf-8")
    assert "`fixtures.kickoff_time_local`" in text
    assert "`results.home_score` / `results.away_score`" in text


def test_duplicate_and_existing_keys_are_rejected():
    data = _data()
    fixtures = select_fixtures(data, "Matchday 2")
    names = _team_names(data)
    with pytest.raises(BatchBuildError, match="duplicates"):
        validate_batch_identity(
            [fixtures[0], fixtures[0]],
            names,
            known_keys=set(),
            canonical_keys=set(),
        )
    with pytest.raises(BatchBuildError, match="collisions"):
        validate_batch_identity(
            fixtures,
            names,
            known_keys={fixtures[0]["fixture_id"]},
            canonical_keys=set(),
        )


def test_identity_report_shape_and_batch_entries(tmp_path: Path):
    batch_a, batch_b, _, _ = _build_both(tmp_path)
    report_a = json.loads(Path(batch_a["identity_report"]).read_text(encoding="utf-8"))
    report_b = json.loads(Path(batch_b["identity_report"]).read_text(encoding="utf-8"))
    assert report_a["gate"]["summary"]["gate_result"] == "PASS"
    assert report_a["batch"]["summary"]["generated"] == 4
    assert report_a["batch"]["summary"]["expected"] == 0
    assert all(entry["entity_key_expected"] is None for entry in report_a["batch"]["entries"])
    assert report_b["batch"]["summary"]["generated"] == 10
    assert report_b["batch"]["summary"]["expected"] == 0
    assert all(entry["entity_key_expected"] is None for entry in report_b["batch"]["entries"])
    assert report_a["canonical_collision_check"] == "PARTIAL_NO_CANONICAL_DATASET"


def test_fill_and_import_counts_match_the_plan(tmp_path: Path):
    batch_a, batch_b, data_dir, _ = _build_both(tmp_path)
    assert batch_a["completed"] == 20
    assert batch_a["unresolved"] == 8
    assert batch_a["import_report"]["outcomes"] == {"ACCEPT": 20}
    assert batch_a["import_report"]["unresolved"] == 8
    assert batch_b["completed"] == 46
    assert batch_b["unresolved"] == 24
    assert batch_b["import_report"]["outcomes"] == {"ACCEPT": 46}
    assert batch_b["import_report"]["unresolved"] == 24
    assert batch_a["import_report"]["canonical_touched"] is False
    assert batch_b["import_report"]["canonical_touched"] is False
    rows = list(csv.DictReader(open(data_dir / "completion_candidates.csv")))
    assert len(rows) == 66


def test_zero_scores_are_stored_as_zero_and_half_time_remains_blank(tmp_path: Path):
    _, batch_b, _, _ = _build_both(tmp_path)
    package = Path(batch_b["returned"]).parent.parent / "package"
    rows = list(csv.DictReader(open(package / "results.csv")))
    zeros = [
        row for row in rows
        if row["field_name"] in {"home_score", "away_score"} and row["proposed_value"] == "0"
    ]
    assert zeros
    blanks = [
        row for row in rows
        if row["field_name"] in {"half_time_home_score", "half_time_away_score"}
        and row["proposed_value"] == ""
    ]
    assert len(blanks) == 4


def test_second_import_is_idempotent(tmp_path: Path):
    batch_a, _, data_dir, _ = _build_both(tmp_path)
    before = len(list(csv.DictReader(open(data_dir / "completion_candidates.csv"))))
    again = import_submission(
        batch_a["returned"],
        CsvStore(data_dir),
        output_dir=data_dir,
        now_utc="2026-12-20T00:00:00Z",
    )
    after = len(list(csv.DictReader(open(data_dir / "completion_candidates.csv"))))
    assert again["status"] == "ALREADY_IMPORTED"
    assert after == before


def test_promotion_decisions_are_written_without_applying(tmp_path: Path):
    batch_a, batch_b, data_dir, _ = _build_both(tmp_path)
    for batch, expected in ((batch_a, 20), (batch_b, 46)):
        payload = json.loads(
            (Path(batch["returned"]).parent.parent / "promotion_decisions.json").read_text()
        )
        assert payload["decision_count"] == expected
        assert len(payload["decisions"]) == expected
        assert {item["decision"]["status"] for item in payload["decisions"]} <= {
            "PROMOTABLE", "NEEDS_APPROVAL", "BLOCKED",
        }
    assert not (data_dir / "promotions").exists()
    assert not (data_dir / "fixtures.csv").exists()
    assert not (data_dir / "results.csv").exists()


def test_submission_manifest_and_acceptance_counts(tmp_path: Path):
    batch_a, batch_b, _, _ = _build_both(tmp_path)
    for batch, completed, unresolved in (
        (batch_a, 20, 8), (batch_b, 46, 24),
    ):
        root = Path(batch["returned"]).parent.parent
        manifest = list(csv.DictReader(open(root / "package" / "submission_manifest.csv")))
        assert sum(int(row["rows_completed"]) for row in manifest) == completed
        assert sum(int(row["rows_unresolved"]) for row in manifest) == unresolved
        text = (root / "SUBMISSION.md").read_text(encoding="utf-8")
        assert f"| Unresolved rows | {unresolved} |" in text
        assert "| Conflicts | 0 |" in text
        assert "| Duplicate keys | 0 |" in text
        assert "| Rejected records | 0 |" in text


def test_batches_run_with_sockets_blocked(tmp_path: Path, monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("network access is forbidden in the offline builder")

    monkeypatch.setattr(socket, "socket", blocked)
    batch = build_batch(
        round_name="Matchday 1",
        batch_id="ANDE-ES-LALIGA-2026-27-MD1B",
        output=tmp_path / "offline",
        created_at_utc="2026-12-20T00:00:00Z",
        date_from="2026-08-25",
        date_to="2026-08-27",
        data_dir=tmp_path / "data",
        submissions_dir=tmp_path / "subs",
        fill=True,
        import_now=False,
    )
    assert batch["status"] == "FILLED"
    assert batch["completed"] == 20


def test_venue_timezone_design_covers_both_tracks_and_gates():
    text = Path("docs/ande/ANDE_VENUE_TIMEZONE_PLAN.md").read_text(encoding="utf-8")
    for term in (
        "Track V", "Track T", "IANA", "WGS84", "daylight", "tz database",
        "independence", "owner approval", "No network",
    ):
        assert term in text
    assert "venue classification never sets `kickoff_timezone`" in text
    assert "timezone verification never sets venue fields" in text
