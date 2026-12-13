import json
from pathlib import Path


PACKET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21_event_context_v6.json"
)


def test_liga_tdp_femenil_event_context_uses_explicit_machine_readable_utc():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mineros de Zacatecas Femenil"
        and item["fixture"]["away_team_name"] == "Agaveros F.C. Femenil"
    )
    expected = "2026-11-21T22:00:00Z"
    for source_id in ("sofascore", "checklive"):
        evidence = next(
            item for item in case["field_results"]["kickoff_utc"]["evidence"]
            if item["source_id"] == source_id
        )
        context = evidence["event_context"]
        assert context["competition"] == "Grupo 4"
        assert context["home_team"] == "Mineros de Zacatecas Femenil"
        assert context["away_team"] == "Agaveros F.C. Femenil"
        assert context["kickoff_utc"] == expected
        assert evidence["independence_status"] == "unknown"
        assert "Schema.org startDate" in evidence["observed_value"]


def test_liga_tdp_round_number_discrepancy_is_preserved_not_normalized_away():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mineros de Zacatecas Femenil"
        and item["fixture"]["away_team_name"] == "Agaveros F.C. Femenil"
    )
    sofascore = next(
        item for item in case["field_results"]["kickoff_utc"]["evidence"]
        if item["source_id"] == "sofascore"
    )
    ntr = case["field_results"]["competition"]["evidence"][0]
    assert "Jornada 10" in sofascore["observation_note"]
    assert "Jornada 9" in sofascore["observation_note"]
    assert "Jornada 9" in ntr["observed_value"]
    assert "independence_status" in ntr
    assert ntr["independence_status"] == "unknown"


def test_liga_tdp_context_does_not_upgrade_source_independence():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Mineros de Zacatecas Femenil"
        and item["fixture"]["away_team_name"] == "Agaveros F.C. Femenil"
    )
    for evidence in case["field_results"]["kickoff_utc"]["evidence"]:
        if evidence["source_id"] in {"sofascore", "checklive"}:
            assert evidence["source_family_id"].startswith("unresolved:")
            assert evidence["independence_status"] == "unknown"
