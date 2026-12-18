import json

from openfooty.csv_store import CsvStore
from openfooty.field_provenance import (
    SUPERSEDED,
    VERIFIED,
    backfill_field_provenance,
    field_value_hash,
    record_promotion_provenance,
)
from openfooty.schemas import SCHEMAS


def _row(**overrides):
    row = {column: "" for column in SCHEMAS["fixtures"]}
    row.update({
        "fixture_id": "fixture-1",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "source_id": "openfootball",
        "source_url": "https://example.test/openfootball",
    })
    row.update(overrides)
    return row


def test_new_promotion_supersedes_the_current_field_value():
    rows = record_promotion_provenance(
        [],
        fixture_id="fixture-1",
        field_name="kickoff_time_local",
        value="15:00",
        source_id="completion-evidence",
        source_url="https://example.test/one",
        source_record_id="one",
        evidence_observation_id="observation-1",
        promotion_id="promotion-1",
        authority_class="OFFICIAL",
        verified_at_utc="2026-12-16T10:00:00Z",
    )
    rows = record_promotion_provenance(
        rows,
        fixture_id="fixture-1",
        field_name="kickoff_time_local",
        value="17:30",
        source_id="completion-evidence",
        source_url="https://example.test/two",
        source_record_id="two",
        evidence_observation_id="observation-2",
        promotion_id="promotion-2",
        authority_class="OFFICIAL",
        verified_at_utc="2026-12-17T10:00:00Z",
    )

    assert len(rows) == 2
    assert rows[0]["provenance_status"] == SUPERSEDED
    assert rows[0]["valid_to_utc"] == "2026-12-17T10:00:00Z"
    assert rows[1]["provenance_status"] == VERIFIED
    assert rows[1]["field_value_hash"] == field_value_hash("17:30")
    assert rows[1]["valid_to_utc"] == ""


def test_backfill_uses_promotion_audits_and_reports_unresolved_fields(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [_row()])
    audit = {
        "status": "PROMOTED",
        "promotion_id": "promotion-1",
        "entity_key": "fixture-1",
        "field_name": "kickoff_time_local",
        "after_value": "15:00",
        "applied_at_utc": "2026-12-16T10:00:00Z",
        "evidence": {
            "source_id": "premierleague-official",
            "source_url": "https://example.test/official",
            "source_record_id": "official-1",
            "observation_id": "observation-1",
            "authority_class": "OFFICIAL",
        },
    }
    (tmp_path / "promotions").mkdir()
    (tmp_path / "promotions" / "completion_promotion_abc.json").write_text(
        json.dumps(audit), encoding="utf-8"
    )

    report = backfill_field_provenance(
        store,
        promotion_dir=tmp_path / "promotions",
        output_dir=tmp_path / "reports",
    )

    rows = store.read("fixture_field_provenance")
    assert len(rows) == 1
    assert rows[0]["source_id"] == "premierleague-official"
    assert rows[0]["authority_class"] == "OFFICIAL"
    assert report["current_fields"] == 1
    assert report["legacy_unresolved_fields"] == 2
    assert (tmp_path / "reports" / "field_provenance_report.json").is_file()


def test_legacy_backfill_records_row_source_and_is_idempotent(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write(
        "fixtures",
        [
            _row(
                kickoff_date="2026-12-20",
                venue="Stadium",
                round="16",
                retrieved_at_utc="2026-12-16T00:00:00Z",
                source_record_id="source-record-1",
            )
        ],
    )

    report = backfill_field_provenance(
        store,
        promotion_dir=tmp_path / "promotions",
        write_legacy=True,
    )

    rows = store.read("fixture_field_provenance")
    assert len(rows) == 6
    assert report["legacy_rows_written"] == 6
    assert report["legacy_unresolved_fields"] == 0
    assert {row["field_name"] for row in rows} == {
        "kickoff_date",
        "kickoff_time_local",
        "kickoff_timezone",
        "status",
        "venue",
        "round",
    }
    assert all(row["authority_class"] == "LEGACY" for row in rows)
    assert all(row["provenance_status"] == VERIFIED for row in rows)
    assert all(row["source_id"] == "openfootball" for row in rows)

    second = backfill_field_provenance(
        store,
        promotion_dir=tmp_path / "promotions",
        write_legacy=True,
    )

    assert second["legacy_rows_written"] == 0
    assert second["legacy_skipped_existing"] == 6
    assert store.read("fixture_field_provenance") == rows


def test_real_evidence_supersedes_legacy_lineage(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write(
        "fixtures",
        [
            _row(
                kickoff_date="2026-12-20",
                venue="Stadium",
                round="16",
                retrieved_at_utc="2026-12-16T00:00:00Z",
                source_record_id="source-record-1",
            )
        ],
    )
    backfill_field_provenance(
        store,
        promotion_dir=tmp_path / "promotions",
        write_legacy=True,
    )
    rows = store.read("fixture_field_provenance")

    rows = record_promotion_provenance(
        rows,
        fixture_id="fixture-1",
        field_name="kickoff_time_local",
        value="15:00",
        source_id="premierleague-official",
        source_url="https://example.test/official",
        source_record_id="official-1",
        evidence_observation_id="observation-1",
        promotion_id="promotion-official-1",
        authority_class="OFFICIAL",
        verified_at_utc="2026-12-17T00:00:00Z",
    )

    legacy = next(row for row in rows if row["authority_class"] == "LEGACY" and row["field_name"] == "kickoff_time_local")
    official = next(row for row in rows if row["promotion_id"] == "promotion-official-1")
    assert legacy["provenance_status"] == SUPERSEDED
    assert official["provenance_status"] == VERIFIED
