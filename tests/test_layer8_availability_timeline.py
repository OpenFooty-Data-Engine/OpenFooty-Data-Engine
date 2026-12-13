import json
import tempfile
import unittest
from pathlib import Path

from openfooty.layer8_availability_timeline import build_availability_timeline


RETAINED_REPORT_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "verification"
    / "layer8_availability_timeline_2026-11-30.json"
)


def _snapshot(snapshot_id, retrieved_at, players):
    return {
        "snapshot_id": snapshot_id,
        "retrieved_at_utc": retrieved_at,
        "season_label": "2026/27",
        "snapshot_sha256": "a" * 64,
        "payload_sha256": "b" * 64,
        "team_summaries": [{"team_id": 1}],
        "players": players,
    }


def _player(
    element_id,
    *,
    status="a",
    chance_this=100,
    chance_next=100,
    news="2026-11-24T10:00:00Z",
    minutes=100,
    starts=2,
    team_id=1,
    element_type=3,
):
    return {
        "element_id": element_id,
        "team_id": team_id,
        "element_type": element_type,
        "status": status,
        "chance_of_playing_this_round": chance_this,
        "chance_of_playing_next_round": chance_next,
        "news_added_utc": news,
        "minutes": minutes,
        "starts": starts,
    }


class Layer8AvailabilityTimelineTests(unittest.TestCase):
    def _write_snapshots(self, root, snapshots):
        paths = []
        for index, snapshot in enumerate(snapshots):
            path = root / f"snapshot-{index}.json"
            path.write_text(json.dumps(snapshot), encoding="utf-8")
            paths.append(path)
        return paths

    def test_builds_name_free_timeline_and_adjacent_change_counts(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            snapshots = [
                _snapshot(
                    "s1",
                    "2026-11-25T10:00:00Z",
                    [_player(1), _player(2, news=None, chance_next=None)],
                ),
                _snapshot(
                    "s2",
                    "2026-11-26T10:00:00Z",
                    [
                        _player(
                            1,
                            status="d",
                            chance_this=75,
                            chance_next=50,
                            minutes=150,
                            starts=3,
                            news="2026-11-26T08:00:00Z",
                        ),
                        _player(2, status="i", news=None, chance_next=None),
                        _player(3, status="u"),
                    ],
                ),
            ]
            result = build_availability_timeline(
                self._write_snapshots(root, snapshots)
            )
            self.assertEqual(result["snapshot_count"], 2)
            self.assertEqual(result["unique_player_count"], 3)
            self.assertEqual(result["player_record_count"], 5)
            self.assertEqual(result["missing_news_timestamp_count"], 2)
            self.assertEqual(result["adjacent_comparisons"][0]["added_players"], 1)
            self.assertEqual(
                result["adjacent_comparisons"][0]["status_changed_players"], 2
            )
            self.assertEqual(
                result["adjacent_comparisons"][0][
                    "chance_next_round_changed_players"
                ],
                1,
            )
            serialized = json.dumps(result)
            self.assertNotIn("\\\"player_name\\\":", serialized)
            self.assertNotIn("\\\"news\\\":", serialized)
            self.assertNotIn("\\\"description\\\":", serialized)

    def test_all_adapter_status_codes_are_recognized_by_timeline(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            snapshot = _snapshot(
                "s1",
                "2026-11-25T10:00:00Z",
                [_player(1, status="n")],
            )
            result = build_availability_timeline(
                self._write_snapshots(root, [snapshot])
            )
            self.assertEqual(result["unknown_status_counts"], {})
            self.assertEqual(result["validation_errors"], [])

    def test_future_news_timestamp_is_flagged_not_used(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            snapshot = _snapshot(
                "s1",
                "2026-11-25T10:00:00Z",
                [_player(1, news="2026-11-26T10:00:00Z")],
            )
            result = build_availability_timeline(
                self._write_snapshots(root, [snapshot])
            )
            self.assertEqual(result["future_news_timestamp_count"], 1)
            self.assertIn(
                "future_news_timestamp:snapshot-0.json:1",
                result["validation_errors"],
            )
            self.assertIsNone(result["player_timelines"][0]["events"][0]["news_age_seconds"])

    def test_unknown_status_and_invalid_chance_remain_explicit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            snapshot = _snapshot(
                "s1",
                "2026-11-25T10:00:00Z",
                [_player(1, status="x", chance_next=33)],
            )
            result = build_availability_timeline(
                self._write_snapshots(root, [snapshot])
            )
            self.assertEqual(result["unknown_status_counts"], {"x": 1})
            self.assertEqual(
                result["validation_errors"],
                ["invalid_chance_of_playing_next_round:snapshot-0.json:1"],
            )

    def test_invalid_news_and_missing_measurements_are_counted_without_imputation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            player = _player(
                1,
                news="not-a-timestamp",
                chance_this=None,
                chance_next=None,
                minutes=None,
                starts=None,
            )
            result = build_availability_timeline(
                self._write_snapshots(
                    root,
                    [_snapshot("s1", "2026-11-25T10:00:00Z", [player])],
                )
            )
            self.assertEqual(result["invalid_news_timestamp_count"], 1)
            self.assertEqual(result["missing_news_timestamp_count"], 0)
            self.assertEqual(result["missing_chance_value_count"], 2)
            self.assertEqual(result["missing_minutes_count"], 1)
            self.assertEqual(result["missing_starts_count"], 1)
            event = result["player_timelines"][0]["events"][0]
            self.assertEqual(event["news_added_utc"], "not-a-timestamp")
            self.assertIsNone(event["news_age_seconds"])
            self.assertIsNone(event["chance_next_round"])
            self.assertIsNone(event["minutes"])
            self.assertIsNone(event["starts"])

    def test_team_change_is_recorded_not_assumed_to_be_identity_failure(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            snapshots = [
                _snapshot("s1", "2026-11-25T10:00:00Z", [_player(1, team_id=1)]),
                _snapshot("s2", "2026-11-26T10:00:00Z", [_player(1, team_id=2)]),
            ]
            result = build_availability_timeline(
                self._write_snapshots(root, snapshots)
            )
            self.assertEqual(
                result["adjacent_comparisons"][0]["team_id_changed_players"], 1
            )

    def test_malformed_player_row_and_boolean_element_id_are_flagged(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            players = [
                "not-a-dict",
                _player(1),
                {"element_id": True, "status": "a"},
            ]
            snapshot = _snapshot("s1", "2026-11-25T10:00:00Z", players)
            result = build_availability_timeline(
                self._write_snapshots(root, [snapshot])
            )
            self.assertEqual(result["unique_player_count"], 1)
            self.assertIn(
                "malformed_player_row:snapshot-0.json:0",
                result["validation_errors"],
            )
            self.assertIn(
                "invalid_element_id:snapshot-0.json:2",
                result["validation_errors"],
            )

    def test_timestamp_ties_are_sorted_deterministically(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            s_b = _snapshot("s_b", "2026-11-25T10:00:00Z", [_player(1, status="b")])
            s_a = _snapshot("s_a", "2026-11-25T10:00:00Z", [_player(1, status="a")])
            p1 = root / "snapshot-1.json"
            p1.write_text(json.dumps(s_b), encoding="utf-8")
            p0 = root / "snapshot-0.json"
            p0.write_text(json.dumps(s_a), encoding="utf-8")

            result = build_availability_timeline([p1, p0])
            self.assertEqual(result["snapshot_count"], 2)
            manifest_ids = [s["snapshot_id"] for s in result["snapshots"]]
            self.assertEqual(manifest_ids, ["s_a", "s_b"])

    def test_invalid_snapshot_metadata_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            bad_retrieved = _snapshot("s1", 12345, [_player(1)])
            p = root / "snapshot-0.json"
            p.write_text(json.dumps(bad_retrieved), encoding="utf-8")

            with self.assertRaises(ValueError) as cm:
                build_availability_timeline([p])
            self.assertIn("Invalid retrieved_at_utc", str(cm.exception))

    def test_retained_five_snapshot_summary_is_name_free_and_fail_closed(self):
        report = json.loads(RETAINED_REPORT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(report["summary"]["snapshot_count"], 5)
        self.assertEqual(report["summary"]["unique_player_count"], 675)
        self.assertEqual(report["summary"]["latest_player_count"], 675)
        self.assertEqual(
            report["summary"]["latest_missing_news_timestamp_count"], 275
        )
        self.assertEqual(
            report["summary"]["latest_future_news_timestamp_count"], 0
        )
        self.assertEqual(len(report["adjacent_comparisons"]), 4)
        self.assertEqual(
            report["adjacent_comparisons"][-1]["status_changed_players"], 25
        )
        self.assertEqual(
            report["adjacent_comparisons"][-1]["chance_next_round_changed_players"],
            25,
        )
        serialized = json.dumps(report)
        self.assertNotIn('"player_name":', serialized)
        self.assertNotIn('"news":', serialized)
        self.assertFalse(report["summary"]["availability_feature_activated"])
        self.assertFalse(report["summary"]["player_to_team_impact_validated"])

    def test_model_readiness_stays_disabled(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            result = build_availability_timeline(
                self._write_snapshots(
                    root,
                    [_snapshot("s1", "2026-11-25T10:00:00Z", [_player(1)])],
                )
            )
            self.assertFalse(
                result["model_readiness"]["availability_feature_activated"]
            )
            self.assertFalse(result["model_readiness"]["prediction_eligible"])


if __name__ == "__main__":
    unittest.main()
