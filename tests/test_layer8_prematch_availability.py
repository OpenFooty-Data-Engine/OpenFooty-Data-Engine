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
