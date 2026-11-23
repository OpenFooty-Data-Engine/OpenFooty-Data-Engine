from pathlib import Path

import pytest

from openfooty.target_coverage import build_target_coverage_report, load_target_registry


ROOT = Path(__file__).resolve().parents[1]


def test_target_registry_configures_all_twenty_unique_competition_and_season_ids():
    registry = load_target_registry(ROOT / "config" / "target_competitions.toml")
    competitions = registry["competitions"]

    assert len(competitions) == 20
    assert len({row["competition_id"] for row in competitions}) == 20
    assert len({row["season_id"] for row in competitions}) == 20
    assert all(row["source_assessment"] and row["evidence"] for row in competitions)
    assert {row["competition_id"] for row in competitions} == {
        "eng-premier-league", "eng-championship", "esp-la-liga",
        "esp-segunda-division", "de-bundesliga", "de-2-bundesliga",
        "it-serie-a", "it-serie-b", "fr-ligue-1", "fr-ligue-2",
        "uefa-champions-league", "uefa-europa-league",
        "uefa-conference-league", "nl-eredivisie", "pt-primeira-liga",
        "sco-premiership", "tr-super-lig", "saudi-pro-league",
        "fifa-world-cup", "afcon",
    }


def test_target_coverage_separates_configured_targets_from_observed_data():
    observed = {
        "generated_at_utc": "2026-11-23T00:00:00Z",
        "summary": {"current_season": "2026-27"},
        "competition_dataset_matrix": [
            {
                "competition_id": "eng-pl", "dataset": "fixtures",
                "total_rows": 10, "status": "PRESENT_UNVERIFIED",
            },
            {
                "competition_id": "pl", "dataset": "results",
                "total_rows": 3, "status": "HELD",
            },
            {
                "competition_id": "it-serie-a", "dataset": "fixtures",
                "total_rows": 5, "status": "VERIFIED",
            },
            {
                "competition_id": "unrelated-name", "dataset": "fixtures",
                "total_rows": 100, "status": "VERIFIED",
            },
        ],
    }

    report = build_target_coverage_report(
        observed, registry_path=ROOT / "config" / "target_competitions.toml"
    )
    summary = report["summary"]
    by_id = {row["competition_id"]: row for row in report["competitions"]}

    assert summary["configured_competitions"] == 20
    assert summary["documented_source_assessments"] == 20
    assert summary["competitions_with_observations"] == 2
    assert summary["competitions_with_verified_cells"] == 1
    assert summary["total_observed_dataset_rows"] == 18
    assert by_id["eng-premier-league"]["observed_status"] == "HELD_OR_MIXED"
    assert by_id["it-serie-a"]["observed_status"] == "VERIFIED_CELLS_PRESENT"
    assert by_id["esp-segunda-division"]["observed_status"] == "NOT_OBSERVED"
    assert by_id["eng-premier-league"]["observed_competition_ids"] == ["eng-pl", "pl"]
    assert by_id["esp-segunda-division"]["observed_dataset_rows"] == 0


def test_target_registry_rejects_duplicate_canonical_ids(tmp_path):
    source = (ROOT / "config" / "target_competitions.toml").read_text(encoding="utf-8")
    duplicate = source.replace(
        'competition_id = "eng-championship"',
        'competition_id = "eng-premier-league"',
        1,
    )
    path = tmp_path / "duplicate.toml"
    path.write_text(duplicate, encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate canonical competition_id"):
        load_target_registry(path)


def test_target_registry_rejects_missing_source_assessment_evidence(tmp_path):
    source = (ROOT / "config" / "target_competitions.toml").read_text(encoding="utf-8")
    missing = source.replace(
        'evidence = ["docs/OPENFOOTBALL_TARGET_COVERAGE_MATRIX_2026-11-18.md"]',
        "evidence = []",
        1,
    )
    path = tmp_path / "missing-evidence.toml"
    path.write_text(missing, encoding="utf-8")

    with pytest.raises(ValueError, match="missing required fields"):
        load_target_registry(path)
