#!/usr/bin/env python3
"""Apply the least-privilege runtime role SQL against a target database.

The password is never committed and never taken from the command line: it is
read from the OPENFOOTY_RUNTIME_ROLE_PASSWORD environment variable (or supplied
with --password-file, a chmod-600 file). The SQL template in roles.sql carries a
'__RUNTIME_PASSWORD__' placeholder that this script substitutes before applying.

Requires the PostgreSQL client tool ``psql`` (a standard prerequisite of the
deployment package; see docs/security/runtime_role_rotation_and_deployment.md).

Operator approval is required before this is run against the production
Layerbase database. Local/CI targets are fine.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ROLES_SQL = pathlib.Path(__file__).resolve().parent / "roles.sql"


def _password(args) -> str:
    password = os.environ.get("OPENFOOTY_RUNTIME_ROLE_PASSWORD") or ""
    if args.password_file:
        password = pathlib.Path(args.password_file).read_text().strip()
    if not password:
        raise SystemExit(
            "No runtime password. Set OPENFOOTY_RUNTIME_ROLE_PASSWORD or pass "
            "--password-file (chmod 600). The password is never committed."
        )
    return password.replace("'", "''")  # escape for a SQL string literal


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--admin-url",
        required=True,
        help="superuser/owner URL whose role has CREATEROLE on the target",
    )
    parser.add_argument("--password-file", help="path to a chmod-600 file with the password")
    parser.add_argument(
        "--roles-sql",
        default=ROLES_SQL,
        help="SQL template (default: roles.sql next to this script)",
    )
    args = parser.parse_args()

    psql = shutil.which("psql")
    if not psql:
        print("psql not found; install postgresql-client first.", file=sys.stderr)
        return 2

    sql = pathlib.Path(args.roles_sql).read_text()
    if "__RUNTIME_PASSWORD__" not in sql:
        print("roles.sql has no __RUNTIME_PASSWORD__ placeholder; refusing.", file=sys.stderr)
        return 2
    sql = sql.replace("__RUNTIME_PASSWORD__", _password(args))

    process = subprocess.run(
        [psql, args.admin_url, "-v", "ON_ERROR_STOP=1", "-q"],
        input=sql,
        text=True,
        capture_output=True,
    )
    if process.returncode != 0:
        print("psql failed:", process.stderr[-1600:], file=sys.stderr)
        return process.returncode
    print("least-privilege roles SQL applied (roles: openfooty_app_readonly group, "
          "openfooty_app_runtime login; PUBLIC function EXECUTE revoked; SELECT-only grants).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())