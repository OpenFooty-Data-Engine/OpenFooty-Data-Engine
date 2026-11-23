"""PostgreSQL metadata store for OpenFooty diagnostics and backup records.

Canonical football datasets remain in the existing CSV repository. This module
stores operational metadata and JSON diagnostic reports only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

_MIGRATION = Path(__file__).resolve().parents[2] / "migrations" / "001_operational_metadata.sql"


def database_url(value: str | None = None) -> str:
    """Return a validated PostgreSQL URL without exposing its credentials."""
    url = value or os.getenv("OPENFOOTY_DATABASE_URL")
    if not url:
        raise RuntimeError("OPENFOOTY_DATABASE_URL is not configured.")
    parsed = urlsplit(url)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
        raise ValueError("OPENFOOTY_DATABASE_URL must be a PostgreSQL connection URL.")
    return url


def _connect():
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError(
            "Install the optional database dependency with pip install -e '.[database]'."
        ) from exc
    return psycopg.connect(database_url())


def _json_text(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def payload_sha256(payload: dict[str, Any]) -> str:
    return hashlib.sha256(_json_text(payload).encode("utf-8")).hexdigest()


def initialize_database() -> None:
    """Apply the versioned operational-metadata schema."""
    if not _MIGRATION.is_file():
        raise RuntimeError(f"Database migration file is missing: {_MIGRATION.name}")
    with _connect() as connection:
        connection.execute(_MIGRATION.read_text(encoding="utf-8"))


def check_database() -> bool:
    """Return True only when the configured database accepts a simple query."""
    with _connect() as connection:
        row = connection.execute("SELECT 1").fetchone()
    return bool(row and row[0] == 1)


def record_collection_run(
    *,
    run_id: str,
    status: str,
    started_at: str | None = None,
    finished_at: str | None = None,
    sources: dict[str, Any] | None = None,
    metrics: dict[str, Any] | None = None,
    error_summary: str | None = None,
) -> None:
    """Insert/update one collection-run summary; detailed evidence stays in files."""
    parsed_id = str(uuid.UUID(run_id))
    if status not in {"running", "succeeded", "partial", "failed"}:
        raise ValueError("status must be running, succeeded, partial, or failed")
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO collection_runs
                (run_id, status, started_at, finished_at, sources, metrics, error_summary)
            VALUES (%s, %s, COALESCE(%s::timestamptz, now()), %s, %s::jsonb, %s::jsonb, %s)
            ON CONFLICT (run_id) DO UPDATE SET
                status = EXCLUDED.status,
                finished_at = EXCLUDED.finished_at,
                sources = EXCLUDED.sources,
                metrics = EXCLUDED.metrics,
                error_summary = EXCLUDED.error_summary
            """,
            (
                parsed_id, status, started_at, finished_at,
                _json_text(sources or {}), _json_text(metrics or {}), error_summary,
            ),
        )


def record_diagnostic_report(
    *,
    report_type: str,
    payload: dict[str, Any],
    run_id: str | None = None,
    storage_uri: str | None = None,
) -> str:
    """Store a compact JSON diagnostic report and its deterministic SHA-256."""
    if not report_type.strip():
        raise ValueError("report_type must not be empty")
    report_id = str(uuid.uuid4())
    digest = payload_sha256(payload)
    parsed_run_id = str(uuid.UUID(run_id)) if run_id else None
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO diagnostic_reports
                (report_id, run_id, report_type, payload, payload_sha256, storage_uri)
            VALUES (%s, %s, %s, %s::jsonb, %s, %s)
            """,
            (report_id, parsed_run_id, report_type, _json_text(payload), digest, storage_uri),
        )
    return report_id


def record_backup_archive(
    *,
    archive_uri: str,
    sha256: str,
    byte_size: int,
    manifest: dict[str, Any] | None = None,
    status: str = "created",
) -> str:
    """Record backup location and integrity metadata; archive bytes are not stored here."""
    if not archive_uri.strip():
        raise ValueError("archive_uri must not be empty")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
        raise ValueError("sha256 must contain exactly 64 hexadecimal characters")
    if byte_size < 0:
        raise ValueError("byte_size must be non-negative")
    if status not in {"created", "verified", "failed"}:
        raise ValueError("status must be created, verified, or failed")
    archive_id = str(uuid.uuid4())
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO backup_archives
                (archive_id, archive_uri, archive_sha256, byte_size, status, manifest)
            VALUES (%s, %s, %s, %s, %s, %s::jsonb)
            """,
            (archive_id, archive_uri, sha256.lower(), byte_size, status,
             _json_text(manifest or {})),
        )
    return archive_id
