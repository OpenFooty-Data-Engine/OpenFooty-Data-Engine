"""Drift guard: the committed 055 DDL must match the documented index.

The live database is pre-flight checked by scripts/deploy/check_migration_055_readiness.py
(must show index absent, no duplicate accepted rows, ledger < 055). This test
keeps the committed migration and the deployment plan in agreement so the
operator's readiness check never validates a stale definition.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "migrations" / "055_prevent_duplicate_accepted_results.sql"
SKELETON = (
    "CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx "
    "ON openfooty.fixture_results (fixture_id) "
    "WHERE status = 'accepted' AND superseded_at IS NULL"
)


class Migration055SpecTests(unittest.TestCase):
    def test_index_ddl_is_the_single_source_of_truth(self):
        sql = MIGRATION.read_text()
        match = re.search(
            r"CREATE UNIQUE INDEX IF NOT EXISTS fixture_results_one_accepted_idx.*?"
            r"ON openfooty\.fixture_results.*?WHERE status = 'accepted' AND superseded_at IS NULL",
            sql,
            re.S,
        )
        self.assertIsNotNone(match, "055 migration must contain the partial unique index DDL")
        normalised = re.sub(r"[\s]+", " ", match.group(0)).strip()
        self.assertEqual(normalised, SKELETON)

    def test_uses_if_not_exists_and_commits(self):
        sql = MIGRATION.read_text()
        self.assertIn("CREATE UNIQUE INDEX IF NOT EXISTS", sql)
        self.assertIn("COMMIT;", sql)

    def test_does_not_make_intrusive_changes(self):
        sql = MIGRATION.read_text()
        self.assertNotIn("DROP ", sql)
        self.assertNotIn("DELETE FROM", sql)
        self.assertNotIn("TRUNCATE", sql)


if __name__ == "__main__":
    unittest.main()