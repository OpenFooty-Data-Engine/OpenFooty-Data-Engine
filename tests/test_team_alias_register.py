import json
from collections import Counter
from pathlib import Path


def test_season_scoped_team_alias_register_has_official_event_provenance():
    root = Path(__file__).parents[1]
    register = json.loads(
        (root / "data/identity/team_aliases_2026-27.json").read_text(
            encoding="utf-8"
        )
    )

    assert register["decision"] == "VERIFIED_FOR_SEASON_SCOPED_ALIAS_REGISTER_ONLY"
    assert register["target_season"] == "2026-27"
    assert register["scope"]["reviewed_fixture_count"] == 96
    assert register["scope"]["alias_count"] == 281
    assert register["scope"]["provider_observation_count"] == 187
    assert register["scope"]["official_audit_count"] == 4
    assert len(register["verified_events"]) == 96
    assert len(register["aliases"]) == 281
    assert set(register["scope"]["target_competitions"]) == {
        "Premier League",
        "Championship",
        "Bundesliga",
        "Serie A",
        "La Liga",
        "2. Bundesliga",
        "Segunda División",
        "Ligue 1",
        "Premiership",
        "Primeira Liga",
        "Serie B",
        "UEFA Europa League",
        "UEFA Conference League",
        "Eredivisie",
        "Saudi Pro League",
        "Süper Lig",
    }
    assert register["scope"]["region_by_competition"]["Süper Lig"] == "Türkiye"
    assert register["scope"]["region_by_competition"]["UEFA Europa League"] == "Europe"

    expected_alias_counts = {
        "datasportsapi": 117,
        "highlightly": 86,
        "football_data": 78,
    }
    assert register["scope"]["alias_counts_by_provider"] == expected_alias_counts
    assert dict(Counter(a["provider"] for a in register["aliases"])) == expected_alias_counts
    assert register["scope"]["manual_review_candidate_pairs_total"] == 68
    assert register["scope"]["manual_review_candidate_pairs_with_official_context"] == 26
    assert register["scope"]["manual_review_candidate_pairs_remaining"] == 42

    event_keys = set()
    observation_count = 0
    for event in register["verified_events"]:
        assert event["target_season"] == "2026-27"
        assert event["region"] == register["scope"]["region_by_competition"][event["target_competition"]]
        assert event["kickoff_utc"].endswith("Z")
        assert len(event["provider_observations"]) >= 1
        event_key = (
            event["target_competition"],
            event["kickoff_utc"],
            event["official_fixture_label"],
        )
        assert event_key not in event_keys
        event_keys.add(event_key)

        for observation in event["provider_observations"]:
            observation_count += 1
            assert observation["provider_event_id"]
            assert observation["provider_competition_id"]
            assert observation["home_team_id"]
            assert observation["home_team"]
            assert observation["away_team_id"]
            assert observation["away_team"]

    assert observation_count == 187

    alias_keys = set()
    for alias in register["aliases"]:
        index = alias["official_event_index"]
        assert index in range(96)
        event = register["verified_events"][index]
        assert alias["competition"] == event["target_competition"]
        assert alias["region"] == event["region"]
        assert alias["kickoff_utc"] == event["kickoff_utc"]
        assert alias["event_id"] in {
            row["provider_event_id"]
            for row in event["provider_observations"]
            if row["provider"] == alias["provider"]
        }

        if index < 30:
            expected_audit = "data/verification/official_fixture_audit_2026-11-26.json"
        elif index < 60:
            expected_audit = "data/verification/official_fixture_audit_expansion_2026-11-26.json"
        elif index < 90:
            expected_audit = "data/verification/official_fixture_audit_expansion_2_2026-11-26.json"
        else:
            expected_audit = "data/verification/official_fixture_audit_turkey_2026-11-26.json"
        assert alias["evidence_audit"] == expected_audit

        key = (alias["competition"], alias["provider"], alias["provider_team_id"])
        assert key not in alias_keys
        alias_keys.add(key)

    assert register["scope"]["engine_consumption"] == "NOT_YET_IMPLEMENTED"
