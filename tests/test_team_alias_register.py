import json
from collections import Counter
from pathlib import Path


def test_team_alias_register_is_season_scoped_and_evidence_backed():
    root = Path(__file__).parents[1]
    register = json.loads(
        (root / "data/identity/team_aliases_2026-27.json").read_text(encoding="utf-8")
    )

    assert register["schema_version"] == 1
    assert register["target_season"] == "2026-27"
    assert register["decision"] == "VERIFIED_FOR_SEASON_SCOPED_ALIAS_REGISTER_ONLY"
    assert register["scope"]["engine_consumption"] == "NOT_YET_IMPLEMENTED"
    assert register["scope"]["reviewed_fixture_count"] == 60
    assert register["scope"]["alias_count"] == 185
    assert len(register["verified_events"]) == 60
    assert len(register["aliases"]) == 185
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
    }

    expected_alias_counts = {\n        "datasportsapi": 57,\n        "highlightly": 62,\n        "football_data": 66,\n    }
    assert register["scope"]["alias_counts_by_provider"] == expected_alias_counts
    assert dict(Counter(a["provider"] for a in register["aliases"])) == expected_alias_counts
    assert register["scope"]["manual_review_candidate_pairs_total"] == 68
    assert register["scope"]["manual_review_candidate_pairs_with_official_context"] == 22
    assert register["scope"]["manual_review_candidate_pairs_remaining"] == 46

    event_keys = set()
    for index, event in enumerate(register["verified_events"]):
        assert event["target_season"] == register["target_season"]
        assert event["kickoff_utc"].endswith("Z")
        assert len(event["provider_observations"]) >= 1
        event_key = (\n            event["target_competition"],\n            event["kickoff_utc"],\n            event["official_fixture_label"],\n        )
        assert event_key not in event_keys
        event_keys.add(event_key)
        evidence = event["official_evidence"]
        assert evidence["url"].startswith("https://")
        assert evidence["event_context"] == "same_event_and_exact_utc_kickoff"
        assert evidence["retrieved_on_utc_date"] == "2026-11-26"
        for observation in event["provider_observations"]:
            assert observation["provider_event_id"]
            assert observation["home_team_id"]
            assert observation["away_team_id"]

    alias_keys = set()
    for alias in register["aliases"]:
        assert alias["competition"]
        assert alias["canonical_display_name"]
        assert alias["provider"]
        assert alias["provider_team_id"]
        assert alias["provider_name"]
        assert alias["event_id"]
        assert alias["kickoff_utc"].endswith("Z")
        assert alias["official_event_index"] in range(60)
        event = register["verified_events"][alias["official_event_index"]]
        assert event["target_competition"] == alias["competition"]
        assert event["kickoff_utc"] == alias["kickoff_utc"]
        assert alias["official_source_url"] == event["official_evidence"]["url"]
        expected_audit = (
            "data/verification/official_fixture_audit_2026-11-26.json"
            if alias["official_event_index"] < 30
            else "data/verification/official_fixture_audit_expansion_2026-11-26.json"
        )
        assert alias["evidence_audit"] == expected_audit
        assert any(
            observation["provider"] == alias["provider"]
            and observation["provider_event_id"] == alias["event_id"]
            for observation in event["provider_observations"]
        )
        key = (
            alias["competition"],
            alias["provider"],
            alias["provider_team_id"],
            register["target_season"],
        )
        assert key not in alias_keys
        alias_keys.add(key)
