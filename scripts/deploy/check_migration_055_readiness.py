#!/usr/bin/env python3
"""Read-only readiness check for migration 055 (duplicate accepted results).

Connects to the canonical database with a read-only connection and verifies the
preconditions for deploying 055_prevent_duplicate_accepted_results.sql:

  PASS index absent            -- one_accepted_idx does not exist yet
  PASS ledger ready            -- 055 is not already recorded (later gaps are fine)
  PASS no duplicate accepted   -- no fixture has >1 accepted non-superseded row
  PASS columns present         -- fixture_id/status/superseded_at exist
  PASS DDL matches             -- committed index definition equals the file

Exits 0 when all PASS, 1 when any FAIL or the database can't be reached.
"""
from __future__ import annotations

import argparse
import pathlib
import re
from collections.abc import Iterable

import psycopg

INDEX_NAME = "fixture_results_one_accepted_idx"
SKELETON = (
    "CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx "
    "ON openfooty.fixture_results (fixture_id) "
    "WHERE status = 'accepted' AND superseded_at IS NULL;"
)


def ledger_ready(versions: Iterable[str]) -> tuple[bool, str]:
    """Ledger readiness: 055 absent (it is a recorded gap, not applied yet).

    Later versions (056-059) may legitimately be recorded even though 055 is
    missing, so "latest < 055" is the wrong gate. Only 055's own presence
    blocks deployment.
    """
    recorded = {
        str(version).zfill(3) if str(version).isdigit() else str(version)
        for version in versions
    }
    if "055" in recorded:
        return False, "055 is already recorded in the ledger"
    return True, "055 is not yet recorded"


def _normalise(sql: str) -> str:
    return re.sub(r"[\s]+", " ", sql).strip().rstrip(";")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="canonical database URL (read-only usage)")
    parser.add_argument(
        "--migration",
        default=pathlib.Path(__file__).resolve().parents[2] / "migrations" / "055_prevent_duplicate_accepted_results.sql",
        help="path to the 055 migration file",
    )
    args = parser.parse_args()

    failures: list[str] = []
    passed = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal passed, failures
        if ok:
            passed += 1
            print("  PASS " + label)
        else:
            failures.append(f"{label}: {detail}")

    conn = psycopg.connect(args.url)
    conn.read_only = True
    cur = conn.cursor()

    def scalar(sql, params=()):
        with conn.cursor() as c:
            c.execute(sql, params)
            return c.fetchone()[0]

    check(
        "index absent",
        scalar("SELECT to_regclass(%s) IS NULL", (f"openfooty.{INDEX_NAME}",)),
        "the partial unique index already exists",
    )

    versions = scalar(
        "SELECT COALESCE(array_agg(DISTINCT version), ARRAY[]::varchar[]) "
        "FROM openfooty.schema_migrations"
    )
    ready, detail = ledger_ready(versions)
    check("ledger ready", ready, detail)

    dup = scalar(
        """SELECT coalesce((
             SELECT count(*) FROM openfooty.fixture_results fr
             WHERE fr.status='accepted' AND fr.superseded_at IS NULL
             GROUP BY fr.fixture_id HAVING count(*)>1 LIMIT 1
           ), 0)"""
    )
    check("no duplicate accepted", int(dup) == 0, f"{dup} fixture(s) have duplicate accepted results")

    cols = {
        row[0]
        for row in cur.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema='openfooty' AND table_name='fixture_results'"
        ).fetchall()
    }
    check("columns present", {"fixture_id", "status", "superseded_at"} <= cols, str(cols))

    file_sql = pathlib.Path(args.migration).read_text()
    body_match = re.search(
        r"CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx.*?ON openfooty\.fixture_results.*?WHERE status = 'accepted' AND superseded_at IS NULL;",
        file_sql,
        re.S,
    )
    check(
        "DDL matches",
        bool(body_match) and _normalise(body_match.group(0)) == _normalise(SKELETON),
        "the 055 file's index DDL changed; update the plan/checker together",
    )

    conn.close()
    print(f"\n{passed} passed, {len(failures)} failed")
    for failure in failures:
        print("  FAIL " + failure)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())