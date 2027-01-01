"""Drift guard for migration 060: the readiness view stays on contract.

060 rewrites openfooty.v_prediction_data_readiness to remove per-row
correlated count subqueries (the app's 10s page timeout root cause) while
keeping the exact 22-column output contract. This test keeps the committed
migration's column contract and anti-pattern-free structure in agreement so a
later edit cannot silently change what the app's catalogue joins expect.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "migrations" / "060_optimize_prediction_data_readiness.sql"

EXPECTED_COLUMNS = [
    "fixture_id",
    "competition_key",
    "competition_name",
    "season_key",
    "home_team_id",
    "home_team",
    "away_team_id",
    "away_team",
    "lifecycle_status",
    "kickoff_utc",
    "schedule_status",
    "has_exact_kickoff",
    "has_accepted_result",
    "team_statistic_count",
    "player_statistic_count",
    "home_tactical_profile_present",
    "away_tactical_profile_present",
    "core_input_status",
    "home_last10_result_matches",
    "home_last10_stat_matches",
    "away_last10_result_matches",
    "away_last10_stat_matches",
]


class Migration060SpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text()

    def test_wraps_in_transaction(self):
        # The file opens with a -- comment header, so BEGIN/COMMIT are not at
        # byte 0; assert their presence on their own lines instead.
        self.assertRegex(self.sql, r"(?m)^BEGIN;$", "migration must open a transaction")
        self.assertRegex(self.sql, r"(?m)^COMMIT;$", "migration must close a transaction")

    def test_uses_create_or_replace(self):
        # CREATE OR REPLACE preserves dependent views (e.g. the diagnostics view).
        self.assertIn(
            "CREATE OR REPLACE VIEW openfooty.v_prediction_data_readiness AS",
            self.sql,
        )

    def test_self_records_060(self):
        self.assertIn(
            "VALUES('060','Optimize v_prediction_data_readiness",
            self.sql,
        )
        self.assertIn("ON CONFLICT(version)", self.sql)

    def test_output_columns_match_contract(self):
        final_select = re.search(
            r"SELECT\s+(s\.fixture_id.*?)\s+FROM scored s\s+LEFT JOIN fixture_slot_totals",
            self.sql,
            re.S,
        )
        self.assertIsNotNone(final_select, "could not locate the final SELECT column list")
        block = final_select.group(1)
        # Every contract column must be selected as an output column. The final
        # SELECT uses both bare `s.<name>` projections and explicit `AS <name>`
        # aliases for the computed columns.
        for name in EXPECTED_COLUMNS:
            self.assertRegex(
                block,
                rf"(?:s\.|\bAS\s+){name}\b",
                f"output column {name} missing from the 060 SELECT list",
            )
        # Nothing outside the contract may be emitted at the top level: every
        # explicit AS alias in the SELECT list must name a contract column
        # (subquery correlation aliases live inside the EXISTS bodies, which are
        # not matched here because they are preceded by a nested SELECT).
        aliases = re.findall(r"\bAS\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", block)
        unexpected = sorted(set(aliases) - set(EXPECTED_COLUMNS))
        self.assertEqual(
            unexpected,
            [],
            f"SELECT list emits aliases outside the contract: {unexpected}",
        )

    def test_no_correlated_count_over_qualified_view(self):
        # The pre-060 form ran `count(*) FROM v_prediction_qualified_team_statistics
        # WHERE fixture_id = <outer fixture>` per row. 060 must not reintroduce it.
        self.assertNotRegex(
            self.sql,
            r"SELECT count\(\*\).*v_prediction_qualified_team_statistics.*fixture_id",
            re.S,
        )

    def test_counts_aggregated_once(self):
        # team_statistic_count comes from a grouped pre-aggregate, not a subquery.
        self.assertIn("fixture_slot_totals", self.sql)
        self.assertIn("GROUP BY fixture_id", self.sql)

    def test_types_remain_bigint(self):
        # count(*) in the base view columns is bigint; keep it so CREATE OR REPLACE
        # of an already-applied 060 does not reject on a type change.
        self.assertIn("count(*)::bigint AS metric_count", self.sql)
        self.assertIn("sum(metric_count)::bigint AS team_statistic_count", self.sql)
        self.assertIn("count(*)::bigint AS player_statistic_count", self.sql)