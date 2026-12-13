"""Tests for fixture-bound availability evidence."""
import csv

from openfooty.prediction_evidence_package import _availability_evidence

FIELDS = (
    "fixture_id",
    "team_id",
    "player_id",
    "player_name",
    "availability",
    "starting_xi",
    "source_id",
    "source_record_id",
    "source_url",
    "retrieved_at_utc",
)


def _write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def test_availability_is_bound_to_the_target_fixture(tmp_path):
    rows = [
        {
            "fixture_id": "target",
            "team_id": "home",
            "player_id": "1",
            "player_name": "Target Starter",
            "availability": "available",
            "starting_xi": "true",
            "source_id": "espn",
            "source_record_id": "target:1",
            "source_url": "https://example.test/target",
            "retrieved_at_utc": "2026-12-20T13:00:00Z",
        },
        {
            "fixture_id": "other",
            "team_id": "home",
            "player_id": "2",
            "player_name": "Previous Match Starter",
            "availability": "available",
            "starting_xi": "true",
            "source_id": "espn",
            "source_record_id": "other:2",
            "source_url": "https://example.test/other",
            "retrieved_at_utc": "2026-12-19T13:00:00Z",
        },
        {
            "fixture_id": "target",
            "team_id": "home",
            "player_id": "3",
            "player_name": "Late Row",
            "availability": "available",
            "starting_xi": "true",
            "source_id": "espn",
            "source_record_id": "target:3",
            "source_url": "https://example.test/target",
            "retrieved_at_utc": "2026-12-20T14:00:00Z",
        },
    ]
    _write(tmp_path / "availability.csv", rows)

    output = _availability_evidence(
        tmp_path,
        {"home": "home", "away": "away"},
        "2026-12-20T14:00:00Z",
        fixture_id="target",
    )

    assert [player["player_id"] for player in output["home"]["starting_xi"]] == ["1"]
    assert [player["player_name"] for player in output["home"]["players"]] == ["Target Starter"]
    assert output["away"]["status"] == "unknown"
