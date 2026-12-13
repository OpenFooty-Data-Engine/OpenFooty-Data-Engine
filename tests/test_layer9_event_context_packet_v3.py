import json
from pathlib import Path


PACKET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21_event_context_v3.json"
)


def test_event_context_v3_identity_claims_have_valid_basis_urls():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    claims = []
    for case in packet["cases"]:
        for field_result in case["field_results"].values():
            for evidence in field_result.get("evidence", []):
                claim = evidence.get("identity_resolution")
                if claim is not None:
                    claims.append(claim)
                    assert claim["relationship"] in {"documented_alias", "sponsor_alias"}
                    assert isinstance(claim["canonical_name"], str) and claim["canonical_name"].strip()
                    assert isinstance(claim["alias_names"], list)
                    assert isinstance(claim["basis"], str) and claim["basis"].strip()
                    assert claim["basis_url"].startswith(("https://", "http://"))

    assert len(claims) == 12


def test_event_context_v3_contains_only_the_three_new_team_alias_groups():
    packet = json.loads(PACKET_PATH.read_text(encoding="utf-8"))
    counts = {}
    for case in packet["cases"]:
        for field_result in case["field_results"].values():
            for evidence in field_result.get("evidence", []):
                claim = evidence.get("identity_resolution")
                if claim is not None:
                    name = claim["canonical_name"]
                    counts[name] = counts.get(name, 0) + 1

    assert counts["KFC Houtvenne"] == 2
    assert counts["Sportkring Roeselare"] == 2
    assert counts["NK Jedinstvo Bihać"] == 2
    # Preserve the three earlier v2 alias mappings and their source evidence.
    assert counts["Ludogorets II"] == 2
    assert counts["Marek 1915"] == 2
    assert counts["Vtora Liga"] == 2
