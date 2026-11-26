import json
from pathlib import Path


def test_team_alias_register_is_season_scoped_and_evidence_backed():
    path = Path(__file__).parents[1] / "data/identity/team_aliases_2026-27.json"
    register = json.loads(path.read_text(encoding="utf-8"))

    assert register["schema_version"] == 1
    assert register["target_season"] == "2026-27"
    assert register["decision"] == "VERIFIED_FOR_SEASON_SCOPED_ALIAS_REGISTER_ONLY"
    assert register["scope"]["engine_consumption"] == "NOT_YET_IMPLEMENTED"
    assert len(register["verified_events"]) == 5
    assert len(register["aliases"]) == 7

    keys = set()
    for alias in register["aliases"]:
        assert alias["competition"]
        assert alias["canonical_display_name"]
        assert alias["provider"]
        assert alias["provider_team_id"]
        assert alias["provider_name"]
        assert alias["event_id"]
        assert alias["kickoff_utc"].endswith("Z")
        assert alias["official_event_index"] in range(5)
        key = (
            alias["competition"],
            alias["provider"],
            alias["provider_team_id"],
            register["target_season"],
        )
        assert key not in keys
        keys.add(key)

    for event in register["verified_events"]:
        assert event["target_season"] == register["target_season"]
        assert event["kickoff_utc"].endswith("Z")
        assert len(event["provider_observations"]) >= 2
        evidence = event["official_evidence"]
        assert evidence["url"].startswith("https://")
        assert evidence["event_context"] == "same_event_and_exact_utc_kickoff"
        assert evidence["retrieved_on_utc_date"] == "2026-11-26"
        for observation in event["provider_observations"]:
            assert observation["provider_event_id"]
            assert observation["home_team_id"]
            assert observation["away_team_id"]
