import json
from pathlib import Path


PACKET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21_event_context_v4.json"
)


def _load_packet():
    return json.loads(PACKET_PATH.read_text(encoding="utf-8"))


def test_event_context_v4_identity_claims_have_valid_basis_urls():
    packet = _load_packet()
    claims = []
    for case in packet["cases"]:
        for field_result in case["field_results"].values():
            for evidence in field_result.get("evidence", []):
                claim = evidence.get("identity_resolution")
                if claim is None:
                    continue
                claims.append(claim)
                assert claim["relationship"] in {"documented_alias", "sponsor_alias"}
                assert isinstance(claim["canonical_name"], str) and claim["canonical_name"].strip()
                assert isinstance(claim["alias_names"], list)
                assert isinstance(claim["basis"], str) and claim["basis"].strip()
                assert claim["basis_url"].startswith(("https://", "http://"))

    assert len(claims) == 22


def test_event_context_v4_preserves_and_adds_expected_identity_mappings():
    packet = _load_packet()
    counts = {}
    for case in packet["cases"]:
        for field_result in case["field_results"].values():
            for evidence in field_result.get("evidence", []):
                claim = evidence.get("identity_resolution")
                if claim is not None:
                    name = claim["canonical_name"]
                    counts[name] = counts.get(name, 0) + 1

    assert counts == {
        "Ludogorets II": 2,
        "Marek 1915": 2,
        "Vtora Liga": 2,
        "KFC Houtvenne": 2,
        "Sportkring Roeselare": 2,
        "NK Jedinstvo Bihać": 2,
        "Central Argentino de La Banda": 2,
        "Villa Cubas": 2,
        "Devonshire Cougars": 2,
        "St. George's Cricket Club": 2,
        "Australian Championship": 2,
    }


def test_event_context_v4_adds_same_event_context_for_central_argentino_and_bermuda():
    packet = _load_packet()
    targets = {
        ("Central Argentino de La Banda", "Villa Cubas"): "2026-11-21T01:15:00Z",
        ("Devonshire Cougars", "St. George's Cricket Club"): "2026-11-21T01:00:00Z",
    }
    found = set()
    for case in packet["cases"]:
        fixture = case["fixture"]
        key = (fixture["home_team_name"], fixture["away_team_name"])
        if key not in targets:
            continue
        found.add(key)
        for field_result in case["field_results"].values():
            for evidence in field_result.get("evidence", []):
                context = evidence.get("event_context")
                assert context is not None
                assert context["kickoff_utc"] == targets[key]
                assert context["home_team"] == key[0]
                assert context["away_team"] == key[1]
                assert context["competition"]
                assert context["note"]

    assert found == set(targets)


def test_australian_championship_group_and_round_labels_map_to_one_competition():
    packet = _load_packet()
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Marconi Stallions"
        and item["fixture"]["away_team_name"] == "Sydney Olympic"
    )
    claims = [
        evidence["identity_resolution"]
        for evidence in case["field_results"]["competition"]["evidence"]
    ]
    assert len(claims) == 2
    assert all(claim["canonical_name"] == "Australian Championship" for claim in claims)
    assert all(
        set(claim["alias_names"])
        == {"2026 Australian Championship, Round 6", "Australian Championship, Group C"}
        for claim in claims
    )
