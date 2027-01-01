#!/usr/bin/env python3
"""Consistent, checksummed, restorable backups of the OpenFooty databases.

Backs up the operational and/or historical databases with a single pg_dump per
database (a consistent on-disk snapshot), writes a sha256 checksum and a
metadata JSON sidecar, then self-verifies the checksum. Nothing here targets
production unless the operator passes production URLs; credentials are taken
only from the command line or the environment, never committed.

Requires the PostgreSQL client tools (pg_dump). See docs/backup/BACKUP_RUNBOOK.md.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import psycopg

SCHEMA = "openfooty"

# High-value tables used to prove a restore matches the source.
CURATED_TABLES = (
    "fixtures",
    "fixture_results",
    "fixture_team_statistics",
    "fixture_player_statistics",
    "teams",
    "players",
    "competitions",
    "competition_seasons",
    "evidence_records",
)

# Per-database schema + curated-tables profile. The Prediction Lab store lives
# in the default `public` schema (app schema_migrations), unlike the engine's
# openfooty schemas.
DB_SPECS = {
    "openfooty_operational": {"schema": "openfooty", "curated": CURATED_TABLES},
    "openfooty_historical": {"schema": "openfooty", "curated": CURATED_TABLES},
    "openfooty_prediction": {"schema": "public", "curated": ("prediction_ledger", "prediction_stages")},
}


def sha256_hex(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pg_version(url: str) -> str:
    with psycopg.connect(url) as conn:
        return conn.execute("SHOW server_version").fetchone()[0]


def relation_count(url: str, schema: str = SCHEMA) -> int:
    with psycopg.connect(url) as conn:
        return conn.execute(
            """SELECT count(*) FROM pg_class c
                 JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = %s AND c.relkind = 'r'""",
            (schema,),
        ).fetchone()[0]


def curated_counts(url: str, schema: str = SCHEMA, curated: tuple = CURATED_TABLES) -> dict[str, int]:
    counts: dict[str, int] = {}
    with psycopg.connect(url) as conn:
        for table in curated:
            try:
                counts[table] = conn.execute(
                    f'SELECT count(*) FROM "{schema}"."{table}"'
                ).fetchone()[0]
            except psycopg.Error:
                counts[table] = -1  # table absent on this database
    return counts


def dump_database(url: str, dest: Path, pg_dump: str) -> None:
    cmd = [
        pg_dump,
        "--format=custom",
        "--no-owner",
        "--no-privileges",
        "--file",
        str(dest),
        url,
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def build_metadata(db_name: str, url: str, artifact: Path) -> dict:
    spec = DB_SPECS[db_name]
    schema = spec["schema"]
    return {
        "database": db_name,
        "schema": schema,
        "format": "custom",
        "produced_by": "openfooty_backup_databases",
        "exported_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "pg_server_version": pg_version(url),
        "relation_count": relation_count(url, schema),
        "curated_table_counts": curated_counts(url, schema, spec["curated"]),
        "artifact": {
            "filename": artifact.name,
            "size_bytes": artifact.stat().st_size,
            "sha256": sha256_hex(artifact),
        },
    }


def prune(output_dir: Path, db_name: str, keep: int) -> None:
    backups = sorted(
        (p for p in output_dir.glob(f"{db_name}.*.dump") if p.name.startswith(db_name + ".")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for stale in backups[keep:]:
        stale.unlink(missing_ok=True)
        print(f"pruned {stale.name}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--operational-database-url", help="operational openfooty URL")
    parser.add_argument("--historical-database-url", help="historical openfooty_historical URL")
    parser.add_argument("--prediction-database-url", help="Prediction Lab store URL (openfooty_prediction)")
    parser.add_argument(
        "--pg-dump",
        default=shutil.which("pg_dump") or "/usr/bin/pg_dump",
        help="path to pg_dump",
    )
    parser.add_argument("--keep", type=int, default=7, help="backups to keep per database")
    args = parser.parse_args(argv)

    if shutil.which("pg_dump") is None and not Path(args.pg_dump).exists():
        print("pg_dump not found; install postgresql-client (see runbook).", file=sys.stderr)
        return 2

    urls = {
        "openfooty_operational": args.operational_database_url,
        "openfooty_historical": args.historical_database_url,
        "openfooty_prediction": args.prediction_database_url,
    }
    urls = {name: url for name, url in urls.items() if url}
    if not urls:
        print("At least one of --operational-database-url / --historical-database-url / --prediction-database-url is required.", file=sys.stderr)
        return 2

    args.output_dir.mkdir(parents=True, exist_ok=True)
    metadata_by_db: dict[str, dict] = {}

    for db_name, url in urls.items():
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        artifact = args.output_dir / f"{db_name}.{stamp}.dump"
        print(f"dumping {db_name} -> {artifact.name}")
        dump_database(url, artifact, args.pg_dump)
        meta = build_metadata(db_name, url, artifact)
        metadata_by_db[db_name] = meta
        # self-verify the checksum immediately after the write.
        actual = sha256_hex(artifact)
        if actual != meta["artifact"]["sha256"]:
            print(f"FATAL: checksum mismatch for {artifact.name}", file=sys.stderr)
            return 1
        print(f"  checksum verified {meta['artifact']['sha256'][:16]}… ({artifact.stat().st_size} bytes)")
        prune(args.output_dir, db_name, args.keep)

    manifest_path = args.output_dir / "manifest.json"
    manifest = {
        "schema_version": 1,
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "databases": metadata_by_db,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"manifest written: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())