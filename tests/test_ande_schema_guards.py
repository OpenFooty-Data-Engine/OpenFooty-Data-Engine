"""Guards for the ANDE definition-of-done items about schema stability and rollback."""
from __future__ import annotations

import json
from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.schemas import SCHEMAS

SNAPSHOT = (
    Path(__file__).resolve().parents[1]
    / "docs/ande/ande_canonical_schema_snapshot.json"
)


def test_canonical_schema_columns_are_not_removed_or_reordered():
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert expected["datasets"] == {
        name: list(columns) for name, columns in sorted(SCHEMAS.items())
    }


def test_no_ande_star_canonical_dataset_exists():
    assert [name for name in SCHEMAS if name.startswith("ande_")] == []


def test_interrupted_transaction_rolls_back_on_next_open(tmp_path):
    store = CsvStore(tmp_path)
    store.write("fixtures", [{
        "fixture_id": "f-old",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
    }])
    original = store.read("fixtures")
    old_bytes = store.path_for("fixtures").read_bytes()

    other = CsvStore(tmp_path / "other")
    other.write("fixtures", [{
        "fixture_id": "f-new",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "home",
        "away_team_id": "away",
    }])
    new_bytes = other.path_for("fixtures").read_bytes()

    transaction = store.transaction_root / "tx-interrupted"
    (transaction / "staged").mkdir(parents=True)
    (transaction / "backup").mkdir()
    (transaction / "staged" / "fixtures.csv").write_bytes(new_bytes)
    (transaction / "backup" / "fixtures.csv").write_bytes(old_bytes)
    (transaction / "manifest.json").write_text(json.dumps({
        "transaction_id": "tx-interrupted",
        "state": "prepared",
        "datasets": {"fixtures": True},
    }), encoding="utf-8")
    # Simulate a crash after the new file was moved into place.
    store.path_for("fixtures").write_bytes(new_bytes)

    reopened = CsvStore(tmp_path)
    assert reopened.read("fixtures") == original
    assert not transaction.exists()


def test_interrupted_transaction_removes_dataset_that_did_not_exist(tmp_path):
    store = CsvStore(tmp_path)
    transaction = store.transaction_root / "tx-new"
    (transaction / "staged").mkdir(parents=True)
    (transaction / "backup").mkdir()
    (transaction / "manifest.json").write_text(json.dumps({
        "transaction_id": "tx-new",
        "state": "prepared",
        "datasets": {"results": False},
    }), encoding="utf-8")
    store.path_for("results").write_text("partial", encoding="utf-8")

    reopened = CsvStore(tmp_path)
    assert not reopened.path_for("results").exists()
    assert not transaction.exists()
