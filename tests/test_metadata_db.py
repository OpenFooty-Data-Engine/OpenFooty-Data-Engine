import hashlib
import json

import pytest

from openfooty import metadata_db


def test_database_url_requires_configuration(monkeypatch):
    monkeypatch.delenv("OPENFOOTY_DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="not configured"):
        metadata_db.database_url()


def test_database_url_accepts_postgres_schemes():
    assert metadata_db.database_url("postgresql://user:pass@host/db").startswith("postgresql://")
    assert metadata_db.database_url("postgres://user:pass@host/db").startswith("postgres://")


@pytest.mark.parametrize("value", ["https://host/db", "sqlite:///tmp/test.db", "postgresql://"])
def test_database_url_rejects_non_postgres_or_incomplete_urls(value):
    with pytest.raises(ValueError):
        metadata_db.database_url(value)


def test_payload_hash_is_stable_and_matches_canonical_json():
    payload = {"z": 1, "a": {"b": True}}
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    assert metadata_db.payload_sha256(payload) == hashlib.sha256(canonical).hexdigest()


def test_payload_hash_changes_when_payload_changes():
    assert metadata_db.payload_sha256({"count": 1}) != metadata_db.payload_sha256({"count": 2})


def test_migration_exists_and_defines_operational_tables():
    sql = metadata_db._MIGRATION.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS collection_runs" in sql
    assert "CREATE TABLE IF NOT EXISTS diagnostic_reports" in sql
    assert "CREATE TABLE IF NOT EXISTS backup_archives" in sql
    assert "CREATE TABLE IF NOT EXISTS fixtures" not in sql
