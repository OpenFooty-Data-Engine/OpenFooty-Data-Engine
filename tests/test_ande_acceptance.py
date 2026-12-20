"""ANDE acceptance tests, mapped to the blueprint's AT-01 ... AT-15.

AT-08 (identity resolution) is covered by tests/test_identity_resolution.py,
tests/test_identity_registry.py, tests/test_team_alias_register.py and
tests/test_canonical_fixture_identity.py. AT-11 (per-market readiness) is
covered by tests/test_market_readiness.py.
Everything else is exercised here through the real exchange, evidence,
derivation and readiness paths.
"""
from __future__ import annotations

import csv
import hashlib
import io
import socket
import zipfile
from pathlib import Path


from openfooty.csv_exchange.package import export_batch, read_package
from openfooty.csv_exchange.submission import import_submission
from openfooty.csv_store import CsvStore
from openfooty.derived import derive_standings_and_performance
from openfooty.field_coverage import build_field_coverage_report
from openfooty.prediction_data_adapter import _kickoff_utc
from openfooty.readiness.model_requirements import (
    build_market_readiness_report,
    load_market_requirements,
)

FIXTURE = "openfootball:fixture:1"
NOW = "2026-12-01T00:00:00Z"
CONTRACT = (
    Path(__file__).resolve().parents[1]
    / "docs/ande/contracts/ande_market_requirements.v1.example.json"
)


def _queue():
    return {
        "items": [
            {
                "dataset": "fixtures",
                "entity_key": FIXTURE,
                "field_name": "venue",
                "state": "MISSING",
                "current_value": "",
                "evidence": [{
                    "evidence_id": "EV-VENUE",
                    "source_id": "premierleague",
                    "source_name": "Premier League",
                    "url": "https://www.premierleague.com/fixtures/1",
                    "quote": "Venue: Example Stadium",
                    "retrieved_at_utc": "2026-12-01T00:00:00Z",
                }],
            },
            {
                "dataset": "results",
                "entity_key": FIXTURE,
                "field_name": "home_score",
                "state": "MISSING",
                "current_value": "",
                "evidence": [{
                    "evidence_id": "EV-SCORE",
                    "source_id": "premierleague",
                    "source_name": "Premier League",
                    "url": "https://www.premierleague.com/match/1",
                    "quote": "Arsenal 2-0 Chelsea",
                    "retrieved_at_utc": "2026-12-02T00:00:00Z",
                }],
            },
        ]
    }


def _conflict_queue():
    return {
        "items": [{
            "dataset": "fixtures",
            "entity_key": FIXTURE,
            "field_name": "kickoff_utc",
            "state": "CONFLICTING",
            "current_value": "2026-12-20T16:30:00Z",
            "evidence": [{
                "evidence_id": "EV-KICK",
                "source_id": "premierleague",
                "source_name": "Premier League",
                "url": "https://www.premierleague.com/fixtures/1",
                "quote": "Kick-off: 2026-12-20T16:30:00Z",
                "retrieved_at_utc": "2026-12-01T00:00:00Z",
            }],
        }]
    }


def _export(tmp_path, queue=None):
    return export_batch(
        queue or _queue(),
        tmp_path / "out",
        competition_id="eng-premier-league",
        season_id="2026-27",
        created_at_utc=NOW,
    )


def _fill(csv_text, values):
    reader = csv.DictReader(io.StringIO(csv_text))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in reader:
        key = (row["entity_key"], row["field_name"])
        if key in values:
            row["proposed_value"], row["evidence_id"] = values[key]
        writer.writerow(row)
    return stream.getvalue()


def _template(package, name):
    return read_package(package)["files"][name]


def _rewrite(source, target, updates):
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members.update({name: text.encode("utf-8") for name, text in updates.items()})
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])
    return target


def test_at01_generate_empty_versioned_package(tmp_path):
    result = _export(tmp_path)
    assert result["status"] == "EXPORTED"
    assert result["rows"] == 2
    with zipfile.ZipFile(result["package"]) as archive:
        assert set(archive.namelist()) == {
            "manifest.json", "README.txt", "submission_manifest.csv",
            "evidence_bundle.csv", "fixtures.csv", "results.csv",
        }
    manifest = read_package(result["package"])["manifest"]
    assert manifest["contract"] == "openfooty-ande-batch"
    assert manifest["allow_new_records"] is False
    assert manifest["allow_updates"] is False
    assert {row["dataset"] for row in manifest["requested"]} == {"fixtures", "results"}


def test_at02_untouched_package_creates_no_records(tmp_path):
    result = _export(tmp_path)
    store = CsvStore(tmp_path / "data")
    report = import_submission(result["package"], store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {}
    assert report["unresolved"] == 2
    assert store.read("completion_candidates") == []
    assert report["canonical_touched"] is False


def test_at03_completed_package_imports_as_candidates(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", "EV-VENUE"),
        }),
        "results.csv": _fill(_template(exported["package"], "results.csv"), {
            (FIXTURE, "home_score"): ("2", "EV-SCORE"),
        }),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"ACCEPT": 2}
    rows = store.read("completion_candidates")
    assert {row["entity_key"] for row in rows} == {FIXTURE}
    assert not (tmp_path / "data" / "fixtures.csv").exists()


def test_at04_reimport_is_idempotent(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", "EV-VENUE"),
        }),
    })
    store = CsvStore(tmp_path / "data")
    first = import_submission(package, store, output_dir=tmp_path / "data")
    second = import_submission(package, store, output_dir=tmp_path / "data")
    assert first["status"] == "IMPORTED"
    assert second["status"] == "ALREADY_IMPORTED"
    assert len(store.read("completion_candidates")) == first["candidate_rows"]


def test_at05_value_without_evidence_is_rejected(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", ""),
        }),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"REJECT": 1}
    rows = store.read("completion_candidates")
    assert "evidence_id is required" in rows[0]["validator_reason"]
    assert report["canonical_touched"] is False


def test_at06_conflicting_value_is_not_silently_resolved(tmp_path):
    exported = _export(tmp_path, _conflict_queue())
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "kickoff_utc"): ("2026-12-20T16:30:00Z", "EV-KICK"),
        }),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"REJECT": 1}
    row = store.read("completion_candidates")[0]
    assert "CONTRADICTION_REQUIRES_ADJUDICATION" in row["validator_reason"]
    assert row["proposed_value"] == "2026-12-20T16:30:00Z"
    assert report["canonical_touched"] is False


def test_at07_derived_standings_are_reproducible():
    fixtures = [
        {
            "fixture_id": "f1", "competition_id": "eng-pl", "season_id": "2026-27",
            "home_team_id": "home", "away_team_id": "away",
            "kickoff_date": "2026-08-01", "kickoff_time_local": "15:00",
            "source_url": "https://example.invalid/fixtures",
        },
        {
            "fixture_id": "f2", "competition_id": "eng-pl", "season_id": "2026-27",
            "home_team_id": "away", "away_team_id": "home",
            "kickoff_date": "2026-08-08", "kickoff_time_local": "15:00",
            "source_url": "https://example.invalid/fixtures",
        },
    ]
    results = [
        {"fixture_id": "f1", "home_score": "2", "away_score": "1", "result_status": "final"},
        {"fixture_id": "f2", "home_score": "0", "away_score": "0", "result_status": "final"},
    ]
    derived = derive_standings_and_performance(
        fixtures,
        results,
        [{"team_id": "home", "name": "Home"}, {"team_id": "away", "name": "Away"}],
        calculated_at_utc=NOW,
    )
    standings = {row["team_id"]: row for row in derived["standings"]}
    assert standings["home"]["points"] == "4"
    assert standings["home"]["goal_difference"] == "1"
    assert standings["home"]["position"] == "1"
    assert standings["away"]["points"] == "1"
    assert standings["away"]["goal_difference"] == "-1"
    assert all(row["ranking_method"] for row in derived["standings"])


def test_at09_missing_or_ambiguous_timezone_is_not_assumed_utc():
    assert _kickoff_utc({
        "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "",
    }) == (None, "kickoff_timezone_missing")
    assert _kickoff_utc({
        "kickoff_date": "2026-10-25",
        "kickoff_time_local": "01:30",
        "kickoff_timezone": "Europe/London",
    }) == (None, "kickoff_local_time_ambiguous")
    assert _kickoff_utc({
        "kickoff_date": "2026-03-29",
        "kickoff_time_local": "01:30",
        "kickoff_timezone": "Europe/London",
    }) == (None, "kickoff_local_time_nonexistent")


def test_at10_import_never_overwrites_canonical_rows(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [{
        "fixture_id": FIXTURE,
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "venue": "",
        "source_id": "existing",
        "source_url": "https://example.invalid/existing",
        "record_hash": hashlib.sha256(b"existing").hexdigest(),
    }])
    before = store.read("fixtures")
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", "EV-VENUE"),
        }),
    })
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"ACCEPT": 1}
    assert store.read("fixtures") == before
    assert len(store.read("completion_candidates")) == 1


def _coverage_store(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("seasons", [{
        "season_id": "eng-pl:2026-27",
        "competition_id": "eng-pl",
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "home", "name": "Home"},
        {"team_id": "away", "name": "Away"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
        "kickoff_date": "2026-12-20",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "source_id": "test",
        "source_url": "https://example.invalid/fixtures",
        "retrieved_at_utc": "2026-12-01T00:00:00Z",
        "record_hash": hashlib.sha256(b"f1").hexdigest(),
    }])
    store.write("fixture_field_provenance", [{
        "fixture_id": "f1",
        "field_name": "kickoff_timezone",
        "provenance_status": "VERIFIED",
        "verified_at_utc": "2026-12-01T00:00:00Z",
        "valid_from_utc": "2026-12-01T00:00:00Z",
        "source_id": "test",
        "source_url": "https://example.invalid/provenance",
        "record_hash": hashlib.sha256(b"prov-f1").hexdigest(),
    }])
    return store


def test_at12_future_evidence_is_excluded_by_as_of(tmp_path):
    store = _coverage_store(tmp_path)
    fields = [("fixtures", "kickoff_timezone")]
    before = build_field_coverage_report(
        store, fields=fields, generated_at_utc=NOW, as_of_utc="2026-11-30T00:00:00Z",
    )
    after = build_field_coverage_report(
        store, fields=fields, generated_at_utc=NOW, as_of_utc="2026-12-01T12:00:00Z",
    )
    assert before["fields"][0]["fresh"] == 0
    assert after["fields"][0]["fresh"] == 1


def _partial_queue():
    items = _queue()["items"]
    conflicts = _conflict_queue()["items"]
    return {"items": [*items, *conflicts]}


def test_at13_partial_batch_splits_valid_unsupported_and_conflicting(tmp_path):
    exported = _export(tmp_path, _partial_queue())
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", "EV-VENUE"),
            (FIXTURE, "kickoff_utc"): ("2026-12-20T16:30:00Z", "EV-KICK"),
        }),
        "results.csv": _fill(_template(exported["package"], "results.csv"), {
            (FIXTURE, "home_score"): ("2", ""),
        }),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"ACCEPT": 1, "REJECT": 2}
    assert len(store.read("completion_candidates")) == 3
    assert report["canonical_touched"] is False


def _seed_readiness_store(store):
    def fixture(fixture_id, kickoff_date, status):
        return {
            "fixture_id": fixture_id,
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "home_team_id": "home",
            "away_team_id": "away",
            "kickoff_date": kickoff_date,
            "kickoff_time_local": "15:00",
            "kickoff_timezone": "Europe/London",
            "status": status,
            "source_id": "test",
            "source_url": "https://example.invalid/fixtures",
            "retrieved_at_utc": "2026-11-30T10:00:00Z",
            "parser_version": "1",
            "record_hash": hashlib.sha256(fixture_id.encode()).hexdigest(),
        }

    store.write("seasons", [{
        "season_id": "eng-pl:2026-27",
        "competition_id": "eng-pl",
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "home", "name": "Home"},
        {"team_id": "away", "name": "Away"},
    ])
    fixtures = [
        fixture("f-new", "2026-12-20", "scheduled"),
        *[fixture(f"h{i}", f"2026-09-{i + 1:02d}", "completed") for i in range(10)],
    ]
    store.write("fixtures", fixtures)
    store.write("fixture_field_provenance", [{
        "fixture_id": item["fixture_id"],
        "field_name": "kickoff_timezone",
        "provenance_status": "VERIFIED",
        "verified_at_utc": "2026-11-30T12:00:00Z",
        "valid_from_utc": "2026-11-30T12:00:00Z",
        "source_id": "test",
        "source_url": "https://example.invalid/provenance",
        "record_hash": hashlib.sha256(
            f"prov-{item['fixture_id']}".encode()
        ).hexdigest(),
    } for item in fixtures])
    store.write("results", [{
        "fixture_id": f"h{i}",
        "home_score": "2",
        "away_score": "1",
        "result_status": "final",
        "source_id": "test",
        "source_url": "https://example.invalid/results",
        "retrieved_at_utc": "2026-11-30T10:00:00Z",
        "record_hash": hashlib.sha256(f"result-h{i}".encode()).hexdigest(),
    } for i in range(10)])
    store.write("team_performance", [{
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "team_id": team_id,
        "matches_played": "10",
        "average_goals_for": "1.5",
        "average_goals_against": "1.2",
        "clean_sheets": "3",
        "failed_to_score": "2",
        "form_last_5": "WWDLW",
        "source_id": "test",
        "source_url": "https://example.invalid/performance",
        "retrieved_at_utc": "2026-11-30T10:00:00Z",
        "record_hash": hashlib.sha256(f"perf-{team_id}".encode()).hexdigest(),
    } for team_id in ("home", "away")])


def test_at14_all_providers_offline_workflow_still_works(tmp_path, monkeypatch):
    def offline(*args, **kwargs):
        raise AssertionError("network access attempted during offline acceptance test")

    monkeypatch.setattr(socket.socket, "connect", offline)
    monkeypatch.setattr(socket, "create_connection", offline)

    store = CsvStore(tmp_path / "data")
    _seed_readiness_store(store)

    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", "EV-VENUE"),
        }),
    })
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"ACCEPT": 1}

    coverage = build_field_coverage_report(
        store,
        fields=[("fixtures", "kickoff_timezone")],
        generated_at_utc=NOW,
    )
    assert coverage["fields"][0]["verified"] == 11

    readiness = build_market_readiness_report(
        store,
        load_market_requirements(CONTRACT),
        current_season="2026-27",
        generated_at_utc=NOW,
        freshness_hours=168,
    )
    assert readiness["summary"]["markets"] == 6
    assert readiness["summary"]["ready"] >= 1


def test_at15_manual_workflow_is_traceable_and_never_writes_canonical(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(_template(exported["package"], "fixtures.csv"), {
            (FIXTURE, "venue"): ("Example Stadium", "EV-VENUE"),
        }),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    row = store.read("completion_candidates")[0]
    assert report["status"] == "IMPORTED"
    assert row["validator_outcome"] == "ACCEPT"
    assert row["model_id"] == "external_csv"
    assert row["evidence_id"] == "EV-VENUE"
    assert row["source_url"].startswith("https://www.premierleague.com/")
    assert len(row["evidence_sha256"]) == 64
    assert len(row["prompt_sha256"]) == 64
    assert len(row["response_sha256"]) == 64
    assert not (tmp_path / "data" / "fixtures.csv").exists()
