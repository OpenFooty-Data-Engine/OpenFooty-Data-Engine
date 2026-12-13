from __future__ import annotations

from pathlib import Path
import json

from openfooty.layer8_prematch_availability import build_audit


def test_retained_four_fixture_availability_totals_and_unknown_semantics():
    report = build_audit(Path("."))
    assert report["totals"] == {
        "teams": 4,
        "fixtures": 4,
        "competitions": 4,
        "squad_player_records": 118,
        "players_with_injury_object": 17,
        "players_without_injury_object": 101,
        "suspension_entries": 0,
    }
    assert report["interpretation"]["null_injury_object_means_fit"] is False
    assert report["interpretation"]["absence_from_matchday_callup_proves_injury"] is False
    assert report["controls"]["player_names_exported"] is False
    assert report["official_comparison"]["aberdeen_positive_injury_records_correlated"] == 3
    assert report["official_comparison"]["wolves_null_injury_records_contradicted_by_official_update"] == 1


def test_liverpool_player_details_are_reduced_to_counts_only():
    report = build_audit(Path("."))
    serialized = json.dumps(report)
    assert "Hugo Ekitiké" not in serialized
    assert "Achilles Tendon Injury" not in serialized
    assert report["official_comparison"]["liverpool_positive_injury_records_reviewed"] == 4


def test_missing_or_invalid_counts_remain_unknown_instead_of_becoming_zero(tmp_path, monkeypatch):
    import openfooty.layer8_prematch_availability as module

    reports = []
    for index in range(4):
        reports.append({
            "fixture": {
                "competition": f"Competition {index}",
                "team": f"Team {index}",
                "provider_event_id": str(index),
                "kickoff_utc": "2026-11-28T15:00:00Z",
                "snapshot_lead_seconds": 0,
                "seconds_from_retrieval_to_kickoff": 123,
            },
            "comparison": {
                "provider_squad_player_count": 10,
                "provider_players_with_injury_object": 2,
                "provider_players_without_injury_object": 8,
                "provider_suspension_entries": 0,
            },
            "players": [],
        })
    reports[1]["comparison"].pop("provider_suspension_entries")
    reports[2]["comparison"].pop("provider_players_with_injury_object")
    reports[3]["comparison"]["provider_players_without_injury_object"] = True

    relative_paths = []
    for index, report in enumerate(reports):
        path = tmp_path / f"report-{index}.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        relative_paths.append(path.name)
    monkeypatch.setattr(module, "INPUTS", tuple(relative_paths))

    result = build_audit(tmp_path)
    assert result["fixture_coverage"][0]["snapshot_lead_seconds"] == 0
    assert result["fixture_coverage"][1]["suspension_entries"] is None
    assert result["fixture_coverage"][2]["players_with_injury_object"] is None
    assert result["fixture_coverage"][3]["players_without_injury_object"] is True
    assert result["totals"]["suspension_entries"] is None
    assert result["totals"]["players_with_injury_object"] is None
    assert result["totals"]["players_without_injury_object"] is None
    assert result["official_comparison"]["aberdeen_positive_injury_records_correlated"] is None
    assert result["official_comparison"]["napoli_official_callup_names_matched"] is None
    assert result["count_completeness"]["suspension_entries"] == {
        "expected_fixtures": 4,
        "observed_fixtures": 3,
        "missing_fixtures": 1,
        "invalid_fixtures": 0,
    }
    assert result["count_completeness"]["players_without_injury_object"] == {
        "expected_fixtures": 4,
        "observed_fixtures": 3,
        "missing_fixtures": 0,
        "invalid_fixtures": 1,
    }
