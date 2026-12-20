"""Integration tests for the ANDE CSV exchange adapter.

These tests prove the adapter feeds the existing evidence gate and never writes
canonical data.
"""
from __future__ import annotations

import csv
import io
import zipfile

import pytest

from openfooty.csv_exchange.package import PackageError, export_batch, read_package
from openfooty.csv_exchange.submission import import_submission
from openfooty.csv_store import CsvStore

FIXTURE = "openfootball:fixture:1"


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


def _export(tmp_path, **kwargs):
    return export_batch(
        _queue(), tmp_path / "out",
        competition_id="eng-premier-league", season_id="2026-27", **kwargs,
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


def _abstain(csv_text, key, reason):
    reader = csv.DictReader(io.StringIO(csv_text))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in reader:
        if (row["entity_key"], row["field_name"]) == key:
            row["abstain_reason"] = reason
        writer.writerow(row)
    return stream.getvalue()


def _rewrite(source, target, updates):
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members.update({name: text.encode("utf-8") for name, text in updates.items()})
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])
    return target


def test_export_creates_contract_package(tmp_path):
    result = _export(tmp_path)
    assert result["status"] == "EXPORTED"
    assert result["rows"] == 2
    assert result["evidence_rows"] == 2
    with zipfile.ZipFile(result["package"]) as archive:
        names = set(archive.namelist())
    assert names == {
        "manifest.json", "README.txt", "submission_manifest.csv",
        "evidence_bundle.csv", "fixtures.csv", "results.csv",
    }
    package = read_package(result["package"])
    assert package["manifest"]["contract"] == "openfooty-ande-batch"
    assert package["manifest"]["allow_new_records"] is False
    assert package["manifest"]["allow_updates"] is False
    assert len(package["evidence"]) == 2
    assert len(package["datasets"]["fixtures.csv"]) == 1


def test_import_accepts_supported_rows_without_touching_canonical(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(
            read_package(exported["package"])["files"]["fixtures.csv"],
            {(FIXTURE, "venue"): ("Example Stadium", "EV-VENUE")},
        ),
        "results.csv": _fill(
            read_package(exported["package"])["files"]["results.csv"],
            {(FIXTURE, "home_score"): ("2", "EV-SCORE")},
        ),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["status"] == "IMPORTED"
    assert report["outcomes"] == {"ACCEPT": 2}
    assert report["canonical_touched"] is False
    assert not (tmp_path / "data" / "fixtures.csv").exists()
    assert not (tmp_path / "data" / "results.csv").exists()
    rows = store.read("completion_candidates")
    assert len(rows) == 2
    assert {row["validator_outcome"] for row in rows} == {"ACCEPT"}


def test_availability_rows_export_and_import_through_the_evidence_gate(tmp_path):
    queue = {
        "items": [{
            "dataset": "availability",
            "entity_key": f"{FIXTURE}:team-a:player-1",
            "field_name": "availability",
            "state": "MISSING",
            "current_value": "",
            "fixture_id": FIXTURE,
            "team_id": "team-a",
            "player_id": "player-1",
            "player_name": "Mikel Merino",
            "importance": "75",
            "evidence": [{
                "evidence_id": "EV-AVAIL",
                "source_id": "premierleague",
                "source_name": "Premier League",
                "url": "https://www.premierleague.com/players/1",
                "quote": "Mikel Merino is out with a knee injury.",
                "retrieved_at_utc": "2026-12-19T12:00:00Z",
            }],
        }]
    }
    exported = export_batch(
        queue, tmp_path / "out",
        competition_id="eng-premier-league", season_id="2026-27",
    )
    with zipfile.ZipFile(exported["package"]) as archive:
        assert "availability.csv" in archive.namelist()
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "availability.csv": _fill(
            read_package(exported["package"])["files"]["availability.csv"],
            {(f"{FIXTURE}:team-a:player-1", "availability"): ("unavailable", "EV-AVAIL")},
        ),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"ACCEPT": 1}
    assert report["canonical_touched"] is False
    assert not (tmp_path / "data" / "availability.csv").exists()
    candidate = store.read("completion_candidates")[0]
    assert candidate["dataset"] == "availability"
    assert candidate["proposed_value"] == "unavailable"
    assert candidate["validator_outcome"] == "ACCEPT"


def test_blank_value_is_unknown_not_zero(tmp_path):
    result = _export(tmp_path)
    store = CsvStore(tmp_path / "data")
    report = import_submission(result["package"], store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {}
    assert report["unresolved"] == 2
    assert store.read("completion_candidates") == []


def test_forbidden_column_is_rejected(tmp_path):
    result = _export(tmp_path)
    template = read_package(result["package"])["files"]["fixtures.csv"]
    tampered = template.replace("notes", "notes,source_url")
    with zipfile.ZipFile(result["package"]) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["fixtures.csv"] = (tampered + "").encode()
    broken = tmp_path / "broken.zip"
    with zipfile.ZipFile(broken, "w") as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])
    with pytest.raises(PackageError, match="columns"):
        read_package(broken)


def test_unknown_evidence_id_is_rejected(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(
            read_package(exported["package"])["files"]["fixtures.csv"],
            {(FIXTURE, "venue"): ("Example Stadium", "EV-UNKNOWN")},
        ),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"REJECT": 1}
    rows = store.read("completion_candidates")
    assert "not in the batch evidence bundle" in rows[0]["validator_reason"]


def test_tampered_evidence_bundle_is_rejected(tmp_path):
    exported = _export(tmp_path)
    with zipfile.ZipFile(exported["package"]) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["evidence_bundle.csv"] = members["evidence_bundle.csv"].replace(
        b"https://www.premierleague.com/fixtures/1",
        b"https://attacker.example/not-official",
    )
    broken = tmp_path / "tampered.zip"
    with zipfile.ZipFile(broken, "w") as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])
    with pytest.raises(PackageError, match="evidence bundle"):
        read_package(broken)


def test_reimport_is_idempotent(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(
            read_package(exported["package"])["files"]["fixtures.csv"],
            {(FIXTURE, "venue"): ("Example Stadium", "EV-VENUE")},
        ),
    })
    store = CsvStore(tmp_path / "data")
    first = import_submission(package, store, output_dir=tmp_path / "data")
    second = import_submission(package, store, output_dir=tmp_path / "data")
    assert first["status"] == "IMPORTED"
    assert second["status"] == "ALREADY_IMPORTED"
    assert len(store.read("completion_candidates")) == first["candidate_rows"]


def test_submission_manifest_batch_mismatch_is_rejected(tmp_path):
    exported = _export(tmp_path)
    with zipfile.ZipFile(exported["package"]) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["submission_manifest.csv"] = members["submission_manifest.csv"].replace(
        b"ANDE-", b"EVIL-", 1,
    )
    broken = tmp_path / "wrong_batch.zip"
    with zipfile.ZipFile(broken, "w") as archive:
        for name in sorted(members):
            archive.writestr(name, members[name])
    with pytest.raises(PackageError, match="batch_id"):
        read_package(broken)


def test_abstain_reason_formula_prefix_is_neutralized(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _abstain(
            read_package(exported["package"])["files"]["fixtures.csv"],
            (FIXTURE, "venue"),
            "=cmd|' /C calc'!A0",
        ),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"ABSTAIN": 1}
    rows = store.read("completion_candidates")
    assert rows[0]["validator_reason"].startswith("'=")
    assert not rows[0]["validator_reason"].startswith("=")


def test_path_traversal_member_is_rejected(tmp_path):
    target = tmp_path / "evil.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("../evil.csv", "x")
    with pytest.raises(PackageError, match="unsafe"):
        read_package(target)


def test_formula_value_is_rejected(tmp_path):
    exported = _export(tmp_path)
    package = _rewrite(exported["package"], tmp_path / "returned.zip", {
        "fixtures.csv": _fill(
            read_package(exported["package"])["files"]["fixtures.csv"],
            {(FIXTURE, "venue"): ("=HYPERLINK(\"http://x\")", "EV-VENUE")},
        ),
    })
    store = CsvStore(tmp_path / "data")
    report = import_submission(package, store, output_dir=tmp_path / "data")
    assert report["outcomes"] == {"REJECT": 1}
    rows = store.read("completion_candidates")
    assert "spreadsheet formula" in rows[0]["validator_reason"]
