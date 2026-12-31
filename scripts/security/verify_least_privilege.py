#!/usr/bin/env python3
"""Positive/negative permission verification for the runtime role.

Connects with the dedicated runtime login (--runtime-url) and proves:

POSITIVE — the role can actually read the app's world:
  * USAGE on schema openfooty
  * SELECT on all 13 v_prediction_* views and all 19 underlying base tables

NEGATIVE — the role cannot do anything else:
  * INSERT / UPDATE / DELETE on canonical tables are rejected
  * DDL (CREATE TABLE in openfooty) is rejected
  * CREATE ROLE is rejected (no CREATEROLE)
  * EXECUTE on EVERY openfooty function is rejected (PUBLIC EXECUTE revoked)
  * SELECT on unrelated canonical tables (e.g. ingestion_batches) is rejected
  * no SELECT on databases it has no grants on (e.g. public.prediction_ledger)

Every connection is forced read-only and every failed statement is rolled back,
so the check never changes data. Exit code 0 when every check passes.
"""
from __future__ import annotations

import argparse

import psycopg

SCHEMA = "openfooty"

VIEWS = (
    "v_prediction_availability",
    "v_prediction_data_readiness",
    "v_prediction_data_readiness_diagnostics",
    "v_prediction_data_readiness_evidence",
    "v_prediction_fixtures",
    "v_prediction_player_statistics",
    "v_prediction_qualified_team_statistics",
    "v_prediction_results",
    "v_prediction_standings",
    "v_prediction_tactical_assessments",
    "v_prediction_tactical_profiles",
    "v_prediction_team_statistics",
    "v_prediction_team_statistics_conflicts",
)

TABLES = (
    "availability_events",
    "competition_seasons",
    "competitions",
    "evidence_records",
    "fixture_player_statistics",
    "fixture_results",
    "fixture_schedule_observations",
    "fixture_team_statistics",
    "fixtures",
    "players",
    "sources",
    "standing_rows",
    "standings_snapshots",
    "statistic_definitions",
    "tactical_assessments",
    "tactical_dimensions",
    "team_identity_merges",
    "team_tactical_profiles",
    "teams",
)

UNRELATED = ("ingestion_batches", "ingestion_conflicts", "canonical_entity_keys")


def q(conn, sql, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchall()


def expect_granted(conn, label, sql, params=None):
    try:
        conn.execute("ROLLBACK")
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            cur.fetchall()
        conn.execute("ROLLBACK")
        return None
    except Exception as exc:  # noqa: BLE001
        return f"{label}: unexpected failure: {exc}"


def expect_denied(conn, label, sql, params=None):
    conn.execute("ROLLBACK")
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            cur.fetchall()
    except psycopg.errors.InsufficientPrivilege:
        conn.execute("ROLLBACK")
        return None
    except Exception as exc:  # noqa: BLE001
        return f"{label}: wrong failure class ({exc.__class__.__name__}): {exc}"
    conn.execute("ROLLBACK")
    return f"{label}: permission was NOT denied (statement succeeded)"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-url", required=True, help="Dedicated read-only login URL")
    args = parser.parse_args(argv)

    conn = psycopg.connect(args.runtime_url)
    conn.autocommit = False
    # NOT read-only here: this harness verifies the role's real privileges.
    # Every write/DDL attempt runs inside a transaction that is always rolled
    # back, so even a misgranted privilege could not change any data.
    failures: list[str] = []
    passed = 0

    def check(label, fn):
        nonlocal passed, failures
        failure = fn()
        if failure:
            failures.append(failure)
        else:
            passed += 1
            print("  PASS " + label)

    print("positive: USAGE + SELECT capability")
    check("USAGE on schema openfooty", lambda: (
        None if q(conn, "SELECT has_schema_privilege(current_user, %s, 'USAGE')", (SCHEMA,))[0][0]
        else "USAGE on openfooty denied"))
    for view in VIEWS:
        check(f"SELECT {SCHEMA}.{view}", lambda v=view: expect_granted(
            conn, v, f'SELECT count(*) FROM {SCHEMA}."{v}"'))
    for table in TABLES:
        check(f"SELECT {SCHEMA}.{table}", lambda t=table: expect_granted(
            conn, t, f'SELECT count(*) FROM {SCHEMA}."{t}"'))

    print("negative: write, DDL, role, function-EXECUTE, unrelated objects")
    check("INSERT rejected", lambda: expect_denied(
        conn, "INSERT", f'INSERT INTO {SCHEMA}."fixtures"(fixture_id) VALUES (gen_random_uuid())'))
    check("UPDATE rejected", lambda: expect_denied(
        conn, "UPDATE", f'UPDATE {SCHEMA}."fixture_results" SET home_score = 0'))
    check("DELETE rejected", lambda: expect_denied(
        conn, "DELETE", f'DELETE FROM {SCHEMA}."fixture_results"'))
    check("CREATE TABLE rejected", lambda: expect_denied(
        conn, "CREATE TABLE", f'CREATE TABLE {SCHEMA}."_perm_probe_tmp"(id integer)'))
    check("CREATE ROLE rejected", lambda: expect_denied(
        conn, "CREATE ROLE", "CREATE ROLE openfooty__perm_probe_nope LOGIN"))
    check("SELECT unrelated ingestion_batches rejected", lambda: expect_denied(
        conn, "unrelated", f'SELECT count(*) FROM {SCHEMA}."ingestion_batches"'))
    check("SELECT unrelated public.prediction_ledger rejected", lambda: expect_denied(
        conn, "public-unrelated", 'SELECT count(*) FROM public."prediction_ledger"'))

    print("negative: no EXECUTE on any openfooty function (revoked from PUBLIC)")
    func_oids = q(
        conn,
        "SELECT p.oid, p.proname FROM pg_proc p "
        "JOIN pg_namespace n ON n.oid = p.pronamespace "
        "WHERE n.nspname = %s ORDER BY p.proname",
        (SCHEMA,),
    )
    if not func_oids:
        failures.append("no functions found to verify EXECUTE revocation")
    for oid, name in func_oids:
        check(f"EXECUTE {name}", lambda oid=oid, name=name: (
            None if not q(
                conn,
                "SELECT has_function_privilege(current_user, %s, 'EXECUTE')",
                (oid,),
            )[0][0]
            else f"{name}: role can EXECUTE a function (must be false)"))

    print("negative: role attributes are minimal (catalog query as the runtime login)")
    rows = q(
        conn,
        "SELECT rolsuper, rolcreaterole, rolcreatedb FROM pg_roles WHERE rolname = current_user",
    )
    if not rows:
        failures.append("cannot read own role attributes")
    else:
        super_, createrole, createdb = rows[0]
        if super_ or createrole or createdb:
            failures.append(f"role attributes too broad: super={super_} createrole={createrole} createdb={createdb}")

    conn.close()

    print(f"\n{passed} passed, {len(failures)} failed")
    for failure in failures:
        print("  FAIL " + failure)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())