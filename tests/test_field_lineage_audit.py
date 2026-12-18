from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.field_lineage_audit import audit_field_lineage
from openfooty.field_provenance import backfill_field_provenance, field_value_hash


def _store(tmp_path: Path, *, with_provenance: bool = True) -> CsvStore:
    store = CsvStore(tmp_path)
    store.write_many_atomic(
        {
            "fixtures": [
                {
                    "fixture_id": "f1",
                    "competition_id": "eng-pl",
                    "season_id": "eng-pl:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t2",
                    "kickoff_date": "2026-12-20",
                    "kickoff_time_local": "15:00",
                    "kickoff_timezone": "Europe/London",
                    "status": "scheduled",
                    "venue": "Stadium",
                    "round": "16",
                    "source_id": "openfootball",
                    "source_url": "https://example.test/fixtures",
                    "retrieved_at_utc": "2026-12-16T00:00:00Z",
                    "parser_version": "2",
                }
            ]
        }
    )
    if with_provenance:
        store.write(
            "fixture_field_provenance",
            [
                _provenance(field, value)
                for field, value in (
                    ("kickoff_date", "2026-12-20"),
                    ("kickoff_time_local", "15:00"),
                    ("kickoff_timezone", "Europe/London"),
                    ("status", "scheduled"),
                    ("venue", "Stadium"),
                    ("round", "16"),
                )
            ],
        )
    return store


def _provenance(field: str, value: str, **overrides) -> dict[str, str]:
    row = {
        "fixture_id": "f1",
        "field_name": field,
        "field_value_hash": field_value_hash(value),
        "source_id": "laliga-official",
        "source_url": "https://example.test/evidence",
        "source_record_id": "record-1",
        "evidence_observation_id": "a" * 64,
        "promotion_id": f"promotion-{field}",
        "authority_class": "OFFICIAL",
        "verified_at_utc": "2026-12-16T00:00:00Z",
        "valid_from_utc": "2026-12-16T00:00:00Z",
        "valid_to_utc": "",
        "provenance_status": "VERIFIED",
    }
    row.update(overrides)
    return row


def test_complete_lineage_has_no_findings(tmp_path):
    report = audit_field_lineage(_store(tmp_path))

    assert report["summary"]["findings"] == 0
    assert report["summary"]["fixtures_fully_traced"] == 1


def test_missing_provenance_is_reported(tmp_path):
    store = _store(tmp_path, with_provenance=False)

    report = audit_field_lineage(store)

    reasons = {item["reason"] for item in report["findings"]}
    assert reasons == {"MISSING_FIELD_PROVENANCE"}
    assert report["summary"]["findings"] == 6


def test_stale_value_hash_is_reported(tmp_path):
    store = _store(tmp_path)
    rows = store.read("fixture_field_provenance")
    rows[1]["field_value_hash"] = field_value_hash("16:00")
    store.write("fixture_field_provenance", rows)

    report = audit_field_lineage(store)

    assert report["summary"]["by_reason"] == {"STALE_FIELD_PROVENANCE": 1}


def test_duplicate_active_provenance_is_reported(tmp_path):
    store = _store(tmp_path)
    rows = store.read("fixture_field_provenance")
    rows.append(_provenance("status", "scheduled", promotion_id="duplicate"))
    store.write("fixture_field_provenance", rows)

    report = audit_field_lineage(store)

    assert report["summary"]["by_reason"] == {"DUPLICATE_ACTIVE_PROVENANCE": 1}


def test_orphan_provenance_is_reported(tmp_path):
    store = _store(tmp_path)
    rows = store.read("fixture_field_provenance")
    rows.append(_provenance("status", "scheduled", fixture_id="missing"))
    store.write("fixture_field_provenance", rows)

    report = audit_field_lineage(store)

    assert report["summary"]["by_reason"] == {"ORPHAN_PROVENANCE_FIXTURE": 1}


def test_legacy_row_provenance_can_omit_record_and_observation_ids(tmp_path):
    store = _store(tmp_path)
    rows = store.read("fixture_field_provenance")
    rows[3]["authority_class"] = "LEGACY"
    rows[3]["source_record_id"] = ""
    rows[3]["evidence_observation_id"] = ""
    store.write("fixture_field_provenance", rows)

    report = audit_field_lineage(store)

    assert report["summary"]["findings"] == 0


def test_legacy_backfill_is_reported_separately_from_verified_lineage(tmp_path):
    store = _store(tmp_path, with_provenance=False)

    backfill_field_provenance(
        store,
        promotion_dir=tmp_path / "promotions",
        write_legacy=True,
    )
    report = audit_field_lineage(store)

    assert report["summary"]["findings"] == 0
    assert report["summary"]["legacy_fields"] == 6
    assert report["summary"]["fixtures_fully_traced"] == 1
    assert report["summary"]["fixtures_fully_verified"] == 0
    assert report["summary"]["by_authority"] == {"LEGACY": 6}
    assert all(counts["legacy"] == 1 for counts in report["summary"]["coverage"].values())
