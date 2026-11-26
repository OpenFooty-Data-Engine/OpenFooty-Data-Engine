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
    assert register["scope"]["reviewed_fixture_count"] == 30
    assert register["scope"]["alias_count"] == 65
    assert len(register["verified_events"]) == 30
    assert len(register["aliases"]) == 65
    assert set(register["scope"]["target_competitions"]) == {
        "Premier League", "Championship", "Bundesliga", "Serie A", "La Liga"
    }

    expected_alias_counts = {"datasportsapi": 9, "highlightly": 14, "football_data": 42}
    assert register["scope"]["alias_counts_by_provider"] == expected_alias_counts
    assert dict(Counter(a["provider"] for a in register["aliases"])) == expected_alias_counts

    event_keys = set()
    for index, event in enumerate(register["verified_events"]):
        assert event["target_season"] == register["target_season"]
        assert event["kickoff_utc"].endswith("Z")
        assert len(event["provider_observations"]) >= 2
        event_key = (event["target_competition"], event["kickoff_utc"], event["official_fixture_label"])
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
        assert alias["official_event_index"] in range(30)
        event = register["verified_events"][alias["official_event_index"]]
        assert event["target_competition"] == alias["competition"]
        assert event["kickoff_utc"] == alias["kickoff_utc"]
        assert alias["official_source_url"] == event["official_evidence"]["url"]
        assert alias["evidence_audit"] == "data/verification/official_fixture_audit_2026-11-26.json"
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
