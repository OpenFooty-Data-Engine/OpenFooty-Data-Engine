import json
import tempfile
import unittest
from pathlib import Path

from openfooty.layer7_comparison_raw_lineage import build_comparison_raw_lineage


class Layer7ComparisonRawLineageTests(unittest.TestCase):
    def _write_archive(self, root: Path, event_id: str, payload: dict) -> None:
        (root / "raw").mkdir(parents=True)
        raw_bytes = json.dumps(payload, separators=(",", ":")).encode()
        raw_path = root / "raw" / f"fixture_statistics_{event_id}.raw"
        raw_path.write_bytes(raw_bytes)
        import hashlib
        digest = hashlib.sha256(raw_bytes).hexdigest()
        report = {
            "generated_at_utc": "2026-11-30T00:00:00Z",
            "qualification_provenance": {"artifact_id": 123},
            "raw_response_manifest": [{
                "raw_file": f"raw/{raw_path.name}",
                "sha256": digest,
                "retrieved_at_utc": "2026-11-30T00:00:00Z",
                "http_status": 200,
            }],
        }
        (root / "report.json").write_text(json.dumps(report), encoding="utf-8")

    def test_unique_numeric_pair_match_retains_full_native_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            payload = {"data": {"periods": [
                {"period": "all", "groups": [{"key": "matchOverview", "name": "Match overview", "items": [
                    {"key": "passes", "name": "Passes", "kind": "value", "higherIs": "better",
                     "home": {"display": "10", "value": 10, "total": None},
                     "away": {"display": "8", "value": 8, "total": None}}
                ]}]}
            ]}}
            self._write_archive(archive, "42", payload)
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"report_date": "2026-11-30", "fixtures": [{
                "provider_event_id": "42", "competition": "Test", "raw_sha256":
                __import__("hashlib").sha256((archive / "raw" / "fixture_statistics_42.raw").read_bytes()).hexdigest(),
                "metrics": [{"metric_key": "passes", "provider": [10, 8], "status": "CONFLICT"}]
            }]}), encoding="utf-8")
            report = build_comparison_raw_lineage(ledger, [archive])
            row = report["fixtures"][0]["metric_rows"][0]
            self.assertEqual(row["link_status"], "UNIQUE_VALUE_MATCH")
            self.assertEqual(row["selected_raw_item"]["period"], "all")
            self.assertEqual(row["selected_raw_item"]["group_key"], "matchOverview")
            self.assertEqual(row["selected_raw_item"]["home"]["display"], "10")
            self.assertEqual(row["ledger_comparison_status"], "CONFLICT")

    def test_home_away_values_are_not_swapped_to_force_a_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            payload = {"data": {"periods": [
                {"period": "all", "groups": [{"key": "matchOverview", "name": "Match overview", "items": [
                    {"key": "passes", "name": "Passes", "kind": "value", "higherIs": "better",
                     "home": {"display": "10", "value": 10, "total": None},
                     "away": {"display": "8", "value": 8, "total": None}}
                ]}]}
            ]}}
            self._write_archive(archive, "52", payload)
            raw_path = archive / "raw" / "fixture_statistics_52.raw"
            raw_sha = __import__("hashlib").sha256(raw_path.read_bytes()).hexdigest()
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [{
                "provider_event_id": "52", "raw_sha256": raw_sha,
                "metrics": [{"metric_key": "passes", "provider": [8, 10], "status": "CONFLICT"}]
            }]}), encoding="utf-8")
            row = build_comparison_raw_lineage(ledger, [archive])["fixtures"][0]["metric_rows"][0]
            self.assertEqual(row["link_status"], "RAW_VALUES_DIFFER_FROM_LEDGER")
            self.assertIsNone(row["selected_raw_item"])
            self.assertEqual(row["raw_candidates"][0]["home"]["value"], 10)
            self.assertEqual(row["raw_candidates"][0]["away"]["value"], 8)
            self.assertEqual(row["ledger_comparison_status"], "CONFLICT")

    def test_duplicate_period_or_group_matches_remain_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            item = {"key": "saves", "name": "Saves", "kind": "value", "higherIs": "better",
                    "home": {"display": "2", "value": 2, "total": None},
                    "away": {"display": "1", "value": 1, "total": None}}
            payload = {"data": {"periods": [
                {"period": "all", "groups": [{"key": "matchOverview", "name": "Match overview", "items": [item]}]},
                {"period": "period1", "groups": [{"key": "goalkeeping", "name": "Goalkeeping", "items": [item]}]},
            ]}}
            self._write_archive(archive, "43", payload)
            raw_sha = __import__("hashlib").sha256((archive / "raw" / "fixture_statistics_43.raw").read_bytes()).hexdigest()
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [{
                "provider_event_id": "43", "raw_sha256": raw_sha,
                "metrics": [{"metric_key": "saves", "provider": [2, 1], "status": "EXACT"}]
            }]}), encoding="utf-8")
            row = build_comparison_raw_lineage(ledger, [archive])["fixtures"][0]["metric_rows"][0]
            self.assertEqual(row["link_status"], "AMBIGUOUS_MULTIPLE_VALUE_MATCHES")
            self.assertIsNone(row["selected_raw_item"])
            self.assertEqual(row["value_matching_candidate_count"], 2)
            self.assertEqual(len(row["raw_candidates"]), 2)

    def test_missing_raw_metric_and_missing_fixture_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            self._write_archive(archive, "44", {"data": {"periods": []}})
            raw_sha = __import__("hashlib").sha256((archive / "raw" / "fixture_statistics_44.raw").read_bytes()).hexdigest()
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [
                {"provider_event_id": "44", "raw_sha256": raw_sha, "metrics": [
                    {"metric_key": "passes", "provider": [1, 2], "status": "EXACT"}]},
                {"provider_event_id": "45", "raw_sha256": "a" * 64, "metrics": []},
            ]}), encoding="utf-8")
            report = build_comparison_raw_lineage(ledger, [archive])
            self.assertEqual(report["fixtures"][0]["metric_rows"][0]["link_status"], "METRIC_KEY_NOT_IN_RAW")
            self.assertEqual(report["fixtures"][1]["fixture_status"], "RAW_FIXTURE_NOT_FOUND")

    def test_raw_hash_mismatch_is_not_repaired(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            self._write_archive(archive, "46", {"data": {"periods": []}})
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [{
                "provider_event_id": "46", "raw_sha256": "0" * 64, "metrics": []
            }]}), encoding="utf-8")
            report = build_comparison_raw_lineage(ledger, [archive])
            self.assertEqual(report["fixtures"][0]["fixture_status"], "RAW_HASH_MISMATCH")

    def test_period_specific_ledger_row_filters_other_period_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            item = {"key": "totalShots", "name": "Total shots", "kind": "value", "higherIs": "better",
                    "home": {"display": "3", "value": 3, "total": None},
                    "away": {"display": "11", "value": 11, "total": None}}
            payload = {"data": {"periods": [
                {"period": "all", "groups": [{"key": "matchOverview", "name": "Match overview", "items": [item]}]},
                {"period": "period1", "groups": [{"key": "shots", "name": "Shots", "items": [item]}]},
            ]}}
            self._write_archive(archive, "51", payload)
            raw_path = archive / "raw" / "fixture_statistics_51.raw"
            raw_sha = __import__("hashlib").sha256(raw_path.read_bytes()).hexdigest()
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [{
                "provider_event_id": "51", "raw_sha256": raw_sha, "comparison_records": 1,
                "comparison_record_detail_count": 1,
                "metrics": [{"metric_key": "totalShots", "period": "period1",
                             "provider": [3, 11], "official": [3, 11], "status": "EXACT"}]
            }]}), encoding="utf-8")
            row = build_comparison_raw_lineage(ledger, [archive])["fixtures"][0]["metric_rows"][0]
            self.assertEqual(row["link_status"], "UNIQUE_VALUE_MATCH")
            self.assertEqual(row["period"], "period1")
            self.assertEqual(row["selected_raw_item"]["period"], "period1")
            self.assertEqual(row["selected_raw_item"]["group_key"], "shots")
            self.assertEqual(row["official_values"], [3, 11])

    def test_multiple_ledgers_keep_aggregate_only_rows_unlinked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive_a, archive_b = root / "archive_a", root / "archive_b"
            payload = {"data": {"periods": [
                {"period": "all", "groups": [{"key": "matchOverview", "name": "Match overview", "items": [
                    {"key": "passes", "name": "Passes", "kind": "value", "higherIs": "better",
                     "home": {"display": "10", "value": 10, "total": None},
                     "away": {"display": "8", "value": 8, "total": None}}
                ]}]}
            ]}}
            self._write_archive(archive_a, "49", payload)
            self._write_archive(archive_b, "50", payload)
            raw_a = archive_a / "raw" / "fixture_statistics_49.raw"
            raw_b = archive_b / "raw" / "fixture_statistics_50.raw"
            sha_a = __import__("hashlib").sha256(raw_a.read_bytes()).hexdigest()
            sha_b = __import__("hashlib").sha256(raw_b.read_bytes()).hexdigest()
            ledger_a = root / "baseline.json"
            ledger_b = root / "expanded.json"
            ledger_a.write_text(json.dumps({"report_date": "2026-11-27", "fixtures": [{
                "provider_event_id": "49", "raw_sha256": sha_a, "comparison_records": 2,
                "metrics": []
            }]}), encoding="utf-8")
            ledger_b.write_text(json.dumps({"report_date": "2026-11-28", "fixtures": [{
                "provider_event_id": "50", "raw_sha256": sha_b, "comparison_records": 1,
                "metrics": [{"metric_key": "passes", "provider": [10, 8], "status": "EXACT"}]
            }]}), encoding="utf-8")
            report = build_comparison_raw_lineage(
                [ledger_a, ledger_b], [archive_a, archive_b], [111, 222]
            )
            self.assertEqual(report["summary"]["COMPARISON_RECORDS_REPORTED"], 3)
            self.assertEqual(report["summary"]["COMPARISON_ROWS_WITH_METRIC_DETAIL"], 1)
            self.assertEqual(report["summary"]["COMPARISON_ROWS_WITHOUT_METRIC_DETAIL"], 2)
            self.assertEqual(report["summary"]["RAW_ONLY_AGGREGATE_FIXTURE"], 1)
            baseline = next(row for row in report["fixtures"] if row["provider_event_id"] == "49")
            self.assertFalse(baseline["comparison_record_detail_available"])
            self.assertEqual(baseline["comparison_records_reported"], 2)
            self.assertEqual(baseline["metric_rows"], [])

    def test_actual_raw_hash_failure_blocks_metric_linking(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            self._write_archive(archive, "48", {"data": {"periods": [
                {"period": "all", "groups": [{"key": "matchOverview", "name": "Match overview", "items": [
                    {"key": "passes", "name": "Passes", "kind": "value", "higherIs": "better",
                     "home": {"display": "10", "value": 10, "total": None},
                     "away": {"display": "8", "value": 8, "total": None}}
                ]}]}
            ]}})
            raw_path = archive / "raw" / "fixture_statistics_48.raw"
            declared_sha = __import__("hashlib").sha256(raw_path.read_bytes()).hexdigest()
            raw_path.write_text(raw_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [{
                "provider_event_id": "48", "raw_sha256": declared_sha, "metrics": [
                    {"metric_key": "passes", "provider": [10, 8], "status": "EXACT"}]
            }]}), encoding="utf-8")
            fixture = build_comparison_raw_lineage(ledger, [archive])["fixtures"][0]
            self.assertEqual(fixture["fixture_status"], "RAW_HASH_INVALID")
            self.assertEqual(fixture["metric_rows"][0]["link_status"], "RAW_HASH_INVALID")
            self.assertIsNone(fixture["metric_rows"][0]["selected_raw_item"])

    def test_archive_artifact_id_is_separate_and_summary_gap_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            payload = {"data": {"periods": [
                {"period": "all", "groups": [{"key": "shots", "name": "Shots", "items": [
                    {"key": "shotsOnGoal", "name": "Shots on goal", "kind": "value", "higherIs": "better",
                     "home": {"display": "3", "value": 3, "total": None},
                     "away": {"display": "2", "value": 2, "total": None}}
                ]}]}
            ]}}
            self._write_archive(archive, "47", payload)
            snapshots = {"fixture_statistics": [{
                "provider_event_id": "47", "status": "NO_STATISTIC_ENTRIES",
                "statistic_entries": 0, "statistic_observations": []
            }]}
            (archive / "snapshots.json").write_text(json.dumps(snapshots), encoding="utf-8")
            raw_sha = __import__("hashlib").sha256((archive / "raw" / "fixture_statistics_47.raw").read_bytes()).hexdigest()
            ledger = root / "ledger.json"
            ledger.write_text(json.dumps({"fixtures": [{
                "provider_event_id": "47", "raw_sha256": raw_sha, "metrics": [
                    {"metric_key": "shotsOnGoal", "provider": [3, 2], "status": "EXACT"}]
            }]}), encoding="utf-8")
            report = build_comparison_raw_lineage(ledger, [archive], [999])
            fixture = report["fixtures"][0]
            self.assertEqual(fixture["archive_artifact_id"], "999")
            self.assertEqual(fixture["raw_statistic_item_count"], 1)
            self.assertFalse(fixture["snapshot_summary_matches_raw"])
            self.assertEqual(report["summary"]["SNAPSHOT_SUMMARY_RAW_COUNT_MISMATCH"], 1)


if __name__ == "__main__":
    unittest.main()
