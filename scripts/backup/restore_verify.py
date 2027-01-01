#!/usr/bin/env python3
"""Restore an OpenFooty backup into a scratch database and verify it matches.

Restores the custom-format dump produced by backup_databases.py, then compares
the curated table counts and relation count in the restored database against
the baseline captured in the manifest. The scratch database must be explicitly
supplied; nothing here touches the operational/historical production databases,
and the target is never dropped without --drop-scratch.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import psycopg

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


def relation_count(url: str, schema: str = "openfooty") -> int:
    with psycopg.connect(url) as conn:
        return conn.execute(
            """SELECT count(*) FROM pg_class c
                 JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = %s AND c.relkind = 'r'""",
            (schema,),
        ).fetchone()[0]


def curated_counts(url: str, schema: str = "openfooty", curated: tuple = CURATED_TABLES) -> dict[str, int]:
    counts: dict[str, int] = {}
    with psycopg.connect(url) as conn:
        for table in curated:
            try:
                counts[table] = conn.execute(
                    f'SELECT count(*) FROM "{schema}"."{table}"'
                ).fetchone()[0]
            except psycopg.Error:
                counts[table] = -1
    return counts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump", required=True, type=Path)
    parser.add_argument("--target-url", required=True, help="scratch database to restore into")
    parser.add_argument(
        "--manifest",
        required=True,
        type=Path,
        help="manifest.json (or per-database metadata JSON) from backup_databases.py",
    )
    parser.add_argument(
        "--pg-restore", default=shutil.which("pg_restore") or "/usr/bin/pg_restore"
    )
    parser.add_argument(
        "--schema",
        help="restrict restore to one schema (e.g. openfooty); omit to restore the whole dump",
    )
    parser.add_argument(
        "--drop-scratch",
        action="store_true",
        help="DROP SCHEMA openfooty CASCADE before restore (destructive on the scratch target only)",
    )
    args = parser.parse_args(argv)

    # pg_restore dumps SET transaction_timeout only for servers >= 17; warn when
    # the client is NEWER than the server so the operator sees a friendly message
    # instead of a silent restore failure.
    try:
        with psycopg.connect(args.target_url) as conn:
            server = int(conn.execute("SELECT current_setting('server_version_num')").fetchone()[0])
        if server < 170000:
            print(
                "note: target server is < 17. A pg_restore client >= 17 may emit "
                "SET transaction_timeout, which this server rejects. Prefer a "
                "client <= server version (see runbook).",
                file=sys.stderr,
            )
    except Exception as exc:  # noqa: BLE001
        print(f"warning: cannot read target server version ({exc})", file=sys.stderr)

    manifest = json.loads(args.manifest.read_text())
    databases = manifest.get("databases", dict(manifest))  # tolerate per-db metadata too
    entry = None
    for value in databases.values():
        if not isinstance(value, dict):
            continue
        artifact = value.get("artifact") or {}
        if artifact.get("filename") == Path(args.dump).name:
            entry = value
            break
    if entry is None:
        print(f"No manifest entry found for {args.dump.name}", file=sys.stderr)
        return 2

    if not Path(args.pg_restore).exists() and shutil.which("pg_restore") is None:
        print("pg_restore not found; install postgresql-client (see runbook).", file=sys.stderr)
        return 2

    schema = entry.get("schema", "openfooty")
    if args.drop_scratch:
        with psycopg.connect(args.target_url) as conn:
            conn.autocommit = True
            conn.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')

    cmd = [args.pg_restore, "--no-owner", "--no-privileges"]
    if args.schema:
        cmd += ["--schema", args.schema]
    cmd += ["--dbname", args.target_url, str(args.dump)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("pg_restore failed:", result.stderr[-1600:], file=sys.stderr)
        return result.returncode

    expected_rel = entry.get("relation_count")
    expected_counts = entry.get("curated_table_counts", {})
    curated = tuple(expected_counts) or CURATED_TABLES
    actual_rel = relation_count(args.target_url, schema)
    actual_counts = curated_counts(args.target_url, schema, curated)

    failures = []
    if expected_rel is not None and actual_rel != expected_rel:
        failures.append(f"relation_count expected={expected_rel} got={actual_rel}")
    for table, expected in expected_counts.items():
        if expected == -1:
            continue
        if actual_counts.get(table) != expected:
            failures.append(f"{table} expected={expected} got={actual_counts.get(table)}")

    print(f"restored {args.dump.name}: relation_count={actual_rel} "
          f"(expected {expected_rel}); curated tables checked={len(expected_counts)}")
    for table, value in sorted(actual_counts.items()):
        print(f"  {table}: {value}")
    if failures:
        print("VERIFY FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("VERIFY PASS — restored database matches the recorded baseline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())