import json
from pathlib import Path


PACKET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21_event_context_v7.json"
)


def test_liga_tdp_parent_competition_name_is_extracted_without_group_aliasing():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mineros de Zacatecas Femenil"
        and item["fixture"]["away_team_name"] == "Agaveros F.C. Femenil"
    )
    values = [
        evidence["observed_value"]
        for evidence in case["field_results"]["competition"]["evidence"]
    ]
    assert values
    assert set(values) == {"Liga TDP Femenil"}
    assert case["fixture"]["tournament_name"] == "Grupo 4"
    assert all(
        evidence["source_family_id"].startswith("unresolved:")
        and evidence["independence_status"] == "unknown"
        for evidence in case["field_results"]["competition"]["evidence"]
    )


def test_liga_tdp_competition_evidence_has_same_event_context():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mineros de Zacatecas Femenil"
        and item["fixture"]["away_team_name"] == "Agaveros F.C. Femenil"
    )
    for source_id in ("sofascore", "checklive"):
        evidence = next(
            item for item in case["field_results"]["competition"]["evidence"]
            if item["source_id"] == source_id
        )
        context = evidence["event_context"]
        assert context["competition"] == "Grupo 4"
        assert context["home_team"] == "Mineros de Zacatecas Femenil"
        assert context["away_team"] == "Agaveros F.C. Femenil"
        assert context["kickoff_utc"] == "2026-11-21T22:00:00Z"


def test_liga_tdp_round_disagreement_is_retained_in_observation_notes():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mineros de Zacatecas Femenil"
        and item["fixture"]["away_team_name"] == "Agaveros F.C. Femenil"
    )
    notes = " ".join(
        evidence["observation_note"]
        for evidence in case["field_results"]["competition"]["evidence"]
    )
    assert "Jornada 9" in notes
    assert "Jornada 10" in notes
    assert "Grupo 4" in notes
