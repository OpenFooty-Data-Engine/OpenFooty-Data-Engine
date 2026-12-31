"""The committed roles.sql must match the live-derived read model exactly.

This is the drift guard for WS1: the grant set in scripts/security/roles.sql is
compared here against the canonical 13 prediction views and the 19 base tables
the app needs (derived live from pg_depend under security-invoker semantics),
and the file must never grant writes, schema CREATE, CREATEROLE or a password.
The real positive/negative capability check runs in CI against a PostgreSQL
service database and locally via scripts/security/verify_least_privilege.py.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ROLES_SQL = ROOT / "scripts" / "security" / "roles.sql"

GROUP = "openfooty_app_readonly"
LOGIN = "openfooty_app_runtime"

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


class RolesSqlSpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = ROLES_SQL.read_text()

    def test_file_exists(self):
        self.assertTrue(ROLES_SQL.exists(), "scripts/security/roles.sql must exist")

    def test_revokes_public_function_execute(self):
        self.assertIn(
            "REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA openfooty FROM PUBLIC;",
            self.sql,
        )

    def test_grants_exactly_the_13_views_and_19_base_tables(self):
        grants = set(
            re.findall(r"GRANT SELECT ON openfooty\.([\w]+)\s+TO openfooty_app_readonly;", self.sql)
        )
        expected = set(VIEWS) | set(TABLES)
        self.assertEqual(grants, expected)

    def test_only_select_is_granted(self):
        statements = re.findall(
            r"GRANT\s+([A-Z_ ]+?)\s+ON\s+openfooty\.[\w]+\s+TO openfooty_app_readonly;",
            self.sql,
        )
        for privileges in statements:
            self.assertEqual(
                privileges,
                "SELECT",
                f"unexpected non-SELECT grant on canonical objects: {privileges}",
            )

    def test_no_schema_create_grant(self):
        self.assertNotIn("GRANT CREATE", self.sql)

    def test_role_definitions_are_minimal(self):
        self.assertIn(f"CREATE ROLE {GROUP} NOLOGIN;", self.sql)
        self.assertIn(f"CREATE ROLE {LOGIN} LOGIN PASSWORD", self.sql)
        self.assertIn(f"GRANT {GROUP} TO {LOGIN};", self.sql)
        self.assertNotIn("CREATEDB", self.sql)
        self.assertNotIn("SUPERUSER", self.sql)

    def test_password_is_a_placeholder(self):
        self.assertIn("__RUNTIME_PASSWORD__", self.sql)
        self.assertNotRegex(self.sql, r"PASSWORD\s+'[^_]", "roles.sql must not contain a real password")

    def test_wrapped_in_a_transaction(self):
        stripped = self.sql.lstrip()
        self.assertTrue(stripped.startswith("--") or stripped.startswith("BEGIN;"))
        self.assertIn("COMMIT;", self.sql)


if __name__ == "__main__":
    unittest.main()