from __future__ import annotations

import hashlib

from openfooty.csv_store import CsvStore
from openfooty.field_coverage import build_field_coverage_report

NOW = "2026-12-01T00:00:00Z"


def _fixture(**overrides):
    base = {
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "source_id": "openfootball",
        "source_url": "https://example.invalid/data",
        "retrieved_at_utc": "2026-11-30T10:00:00Z",
        "parser_version": "1",
        "record_hash": "a" * 64,
    }
    base.update(overrides)
    return base


def _provenance(fixture_id, field, *, status="VERIFIED", verified_at="2026-11-30T12:00:00Z"):
    return {
        "fixture_id": fixture_id,
        "field_name": field,
        "provenance_status": status,
        "verified_at_utc": verified_at,
        "valid_from_utc": verified_at,
        "source_id": "test",
        "source_url": "https://example.invalid/provenance",
        "record_hash": hashlib.sha256(
            f"{fixture_id}:{field}:{status}:{verified_at}".encode("utf-8")
        ).hexdigest(),
    }


def _store(tmp_path, fixtures=None, provenance=None, results=None):
    store = CsvStore(tmp_path)
    store.write(
        "seasons",
        [
            {
                "season_id": "eng-pl:2026-27",
                "competition_id": "eng-pl",
                "season_name": "2026-27",
                "is_current": "true",
            }
        ],
    )
    store.write(
        "teams",
        [{"team_id": "home", "name": "Home"}, {"team_id": "away", "name": "Away"}],
    )
    store.write("fixtures", fixtures or [_fixture()])
    if provenance:
        store.write("fixture_field_provenance", provenance)
    if results:
        store.write("results", results)
    return store


def _rows(report, dataset, field):
    return [
        row
        for row in report["fields"]
        if row["dataset"] == dataset and row["field"] == field
    ]


def test_fixture_field_split_counts_raw_verified_and_fresh(tmp_path):
    store = _store(
        tmp_path,
        fixtures=[_fixture(fixture_id="f1"), _fixture(fixture_id="f2", record_hash="c" * 64)],
        provenance=[_provenance("f1", "kickoff_time_local")],
    )
    report = build_field_coverage_report(
        store,
        fields=[("fixtures", "kickoff_time_local")],
        generated_at_utc=NOW,
        cutoff_hours=168,
    )
    row = _rows(report, "fixtures", "kickoff_time_local")[0]
    assert row["eligible"] == 2
    assert row["raw"] == 2
    assert row["verified"] == 1
    assert row["fresh"] == 1
    assert row["model_eligible"] == 1
    assert row["coverage"] == {
        "raw": 1.0,
        "verified": 0.5,
        "fresh": 0.5,
        "model_eligible": 0.5,
    }


def test_provisional_provenance_is_not_verified(tmp_path):
    store = _store(
        tmp_path,
        provenance=[_provenance("f1", "kickoff_time_local", status="PROVISIONAL")],
    )
    report = build_field_coverage_report(
        store, fields=[("fixtures", "kickoff_time_local")], generated_at_utc=NOW
    )
    row = _rows(report, "fixtures", "kickoff_time_local")[0]
    assert row["raw"] == 1
    assert row["verified"] == 0
    assert row["fresh"] == 0


def test_stale_verified_evidence_is_not_fresh(tmp_path):
    store = _store(
        tmp_path,
        provenance=[
            _provenance("f1", "kickoff_time_local", verified_at="2026-11-20T00:00:00Z")
        ],
    )
    report = build_field_coverage_report(
        store,
        fields=[("fixtures", "kickoff_time_local")],
        generated_at_utc=NOW,
        cutoff_hours=168,
    )
    row = _rows(report, "fixtures", "kickoff_time_local")[0]
    assert row["verified"] == 1
    assert row["fresh"] == 0


def test_as_of_excludes_evidence_from_after_the_cutoff(tmp_path):
    store = _store(
        tmp_path,
        provenance=[
            _provenance("f1", "kickoff_time_local", verified_at="2026-11-30T12:00:00Z")
        ],
    )
    report = build_field_coverage_report(
        store,
        fields=[("fixtures", "kickoff_time_local")],
        generated_at_utc=NOW,
        as_of_utc="2026-11-30T00:00:00Z",
        cutoff_hours=168,
    )
    row = _rows(report, "fixtures", "kickoff_time_local")[0]
    assert row["verified"] == 1
    assert row["fresh"] == 0


def test_results_denominator_only_counts_completed_matches(tmp_path):
    scheduled = _fixture(fixture_id="f2", record_hash="c" * 64)
    completed = _fixture(
        fixture_id="f1",
        kickoff_date="2026-11-20",
        status="completed",
    )
    store = _store(
        tmp_path,
        fixtures=[completed, scheduled],
        provenance=[
            _provenance("f1", "home_score"),
            _provenance("f2", "home_score"),
        ],
        results=[
            {"fixture_id": "f1", "home_score": "2", "away_score": "1", "result_status": "final"},
            {"fixture_id": "f2", "home_score": "0", "away_score": "0", "result_status": ""},
        ],
    )
    report = build_field_coverage_report(
        store, fields=[("results", "home_score")], generated_at_utc=NOW
    )
    row = _rows(report, "results", "home_score")[0]
    assert row["eligible"] == 1
    assert row["raw"] == 1
    assert row["verified"] == 1
    assert row["fresh"] == 1


def test_match_statistics_denominator_is_two_sides(tmp_path):
    store = _store(
        tmp_path,
        fixtures=[_fixture(fixture_id="f1", kickoff_date="2026-11-20", status="completed")],
        provenance=[_provenance("f1", "corners")],
    )
    store.write(
        "match_statistics",
        [{"fixture_id": "f1", "team_id": "home", "statistic": "corners", "value": "5"}],
    )
    report = build_field_coverage_report(
        store, fields=[("match_statistics", "corners")], generated_at_utc=NOW
    )
    row = _rows(report, "match_statistics", "corners")[0]
    assert row["eligible"] == 2
    assert row["raw"] == 1
    assert row["verified"] == 1
    assert row["fresh"] == 1


def test_team_performance_rows_are_never_reported_as_verified(tmp_path):
    store = _store(tmp_path)
    store.write(
        "team_performance",
        [
            {"team_id": "home", "season_id": "eng-pl:2026-27", "matches_played": "10"},
            {"team_id": "away", "season_id": "eng-pl:2026-27", "matches_played": "10"},
        ],
    )
    report = build_field_coverage_report(
        store, fields=[("team_performance", "matches_played")], generated_at_utc=NOW
    )
    row = _rows(report, "team_performance", "matches_played")[0]
    assert row["eligible"] == 2
    assert row["raw"] == 2
    assert row["verified"] == 0
    assert row["fresh"] == 0
    assert row["model_eligible"] == 0
    assert row["verification_supported"] is False


def test_model_eligible_requires_companion_fields(tmp_path):
    store = _store(
        tmp_path,
        fixtures=[
            _fixture(fixture_id="f1"),
            _fixture(fixture_id="f2", kickoff_timezone="", record_hash="c" * 64),
        ],
        provenance=[
            _provenance("f1", "kickoff_time_local"),
            _provenance("f1", "kickoff_timezone"),
            _provenance("f2", "kickoff_time_local"),
        ],
    )
    report = build_field_coverage_report(
        store,
        fields=[("fixtures", "kickoff_time_local")],
        required_fields={"fixtures": ("kickoff_timezone",)},
        generated_at_utc=NOW,
    )
    row = _rows(report, "fixtures", "kickoff_time_local")[0]
    assert row["fresh"] == 2
    assert row["model_eligible"] == 1


def test_unsupported_field_and_dataset_are_reported_not_fabricated(tmp_path):
    store = _store(tmp_path)
    report = build_field_coverage_report(
        store,
        fields=[("fixtures", "not_a_field"), ("player_statistics", "minutes")],
        generated_at_utc=NOW,
    )
    assert all(not row["supported"] for row in report["fields"])
    assert report["summary"]["unsupported_field_rows"] == 2
    assert all(row["eligible"] == 0 for row in report["fields"])
    assert all(row["coverage"]["verified"] == 0.0 for row in report["fields"])


def test_summary_uses_eligible_denominator(tmp_path):
    store = _store(
        tmp_path,
        fixtures=[_fixture(fixture_id="f1"), _fixture(fixture_id="f2", record_hash="c" * 64)],
        provenance=[_provenance("f1", "kickoff_time_local")],
    )
    report = build_field_coverage_report(
        store, fields=[("fixtures", "kickoff_time_local")], generated_at_utc=NOW
    )
    summary = report["summary"]["by_dataset"]["fixtures"]
    assert summary["eligible"] == 2
    assert summary["verified"] == 1
    assert summary["coverage"]["verified"] == 0.5
