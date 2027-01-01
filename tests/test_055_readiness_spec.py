"""Drift guard: the committed 055 DDL must match the documented index.

The live database is pre-flight checked by scripts/deploy/check_migration_055_readiness.py
(must show index absent, no duplicate accepted rows, 055 not yet recorded).
This test keeps the committed migration and the deployment plan in agreement
so the operator's readiness check never validates a stale definition.
"""
from __future__ import annotations

import importlib.util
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
# Stdlib-only load of the readiness predicates, so this drift-guard runs even
# on runners (Buildkite) that do not install the psycopg runtime.
READINESS = ROOT / "scripts" / "deploy" / "migration_readiness.py"


def _load_readiness_module():
    spec = importlib.util.spec_from_file_location("_readiness", READINESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Migration055SpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readiness = _load_readiness_module()


class LedgerReadinessTests(Migration055SpecTests):
    def test_absent_055_is_ready_even_when_later_versions_recorded(self):
        # Live ledger top is 059 while 055 is a recorded gap: still ready.
        self.assertEqual(self.readiness.ledger_ready(["057", "058", "059"]), (True, "055 is not yet recorded"))

    def test_empty_ledger_is_ready(self):
        self.assertEqual(self.readiness.ledger_ready([]), (True, "055 is not yet recorded"))

    def test_recorded_055_blocks_deployment(self):
        ready, detail = self.readiness.ledger_ready(["055", "059"])
        self.assertFalse(ready)
        self.assertIn("already recorded", detail)

    def test_unpadded_version_is_normalised(self):
        self.assertFalse(self.readiness.ledger_ready(["55"])[0])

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