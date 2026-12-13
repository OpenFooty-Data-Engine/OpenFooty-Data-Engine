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
    assert register["scope"]["reviewed_fixture_count"] == 122
    assert register["scope"]["alias_count"] == 363
    assert register["scope"]["provider_observation_count"] == 255
    assert register["scope"]["official_audit_count"] == 6
    assert len(register["verified_events"]) == 122
    assert len(register["aliases"]) == 363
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
        "datasportsapi": 145,
        "highlightly": 109,
        "football_data": 109,
    }
    assert register["scope"]["alias_counts_by_provider"] == expected_alias_counts
    assert dict(Counter(a["provider"] for a in register["aliases"])) == expected_alias_counts
    assert register["scope"]["manual_review_candidate_pairs_total"] == 93
    assert register["scope"]["manual_review_candidate_pairs_with_official_context"] == 93
    assert register["scope"]["manual_review_candidate_pairs_remaining"] == 0
    assert register["scope"]["manual_review_candidate_pairs_confirmed_unique_event_contexts"] == 68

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

    assert observation_count == 255

    alias_keys = set()
    for alias in register["aliases"]:
        index = alias["official_event_index"]
        assert index in range(122)
        event = register["verified_events"][index]
        assert alias["competition"] == event["target_competition"]
        assert alias["region"] == event["region"]
        assert alias["kickoff_utc"] == event["kickoff_utc"]
        assert alias["event_id"] in {
            row["provider_event_id"]
            for row in event["provider_observations"]
            if row["provider"] == alias["provider"]
        }

        if alias["evidence_audit"] == "data/verification/official_fixture_audit_expansion_4_2026-11-27.json":
            expected_audit = "data/verification/official_fixture_audit_expansion_4_2026-11-27.json"
        elif index < 30:
            expected_audit = "data/verification/official_fixture_audit_2026-11-26.json"
        elif index < 60:
            expected_audit = "data/verification/official_fixture_audit_expansion_2026-11-26.json"
        elif index < 90:
            expected_audit = "data/verification/official_fixture_audit_expansion_2_2026-11-26.json"
        elif index < 96:
            expected_audit = "data/verification/official_fixture_audit_turkey_2026-11-26.json"
        elif index < 110:
            expected_audit = "data/verification/official_fixture_audit_expansion_3_2026-11-27.json"
        else:
            expected_audit = "data/verification/official_fixture_audit_expansion_4_2026-11-27.json"
        assert alias["evidence_audit"] == expected_audit

        key = (alias["competition"], alias["provider"], alias["provider_team_id"])
        assert key not in alias_keys
        alias_keys.add(key)

    assert register["scope"]["engine_consumption"] == "NOT_YET_IMPLEMENTED"



def test_manual_alias_candidate_review_matches_expanded_official_register():
    root = Path(__file__).parents[1]
    register = json.loads(
        (root / "data/identity/team_aliases_2026-27.json").read_text(
            encoding="utf-8"
        )
    )
    review = json.loads(
        (
            root
            / "data/identity/manual_alias_candidate_review_2026-11-26.json"
        ).read_text(encoding="utf-8")
    )

    assert review["summary"]["candidate_pairs"] == 68
    assert review["summary"]["official_context_confirmed"] == 68
    assert review["summary"]["pending_official_event_evidence"] == 0
    assert review["summary"]["confirmed_unique_event_contexts"] == 51
    assert review["reassessment"]["official_event_contexts_reviewed"] == 110
    assert review["reassessment"]["no_new_provider_requests"] is True

    confirmed = [
        row
        for row in review["candidate_pairs"]
        if row["status"] == "OFFICIAL_CONTEXT_CONFIRMED_SEASON_SCOPED_REGISTER_ONLY"
    ]
    pending = [
        row
        for row in review["candidate_pairs"]
        if row["status"] == "PENDING_OFFICIAL_EVENT_EVIDENCE"
    ]
    assert len(confirmed) == 68
    assert len(pending) == 0
    assert len({row["official_event_index"] for row in confirmed}) == 51

    for row in confirmed:
        index = row["official_event_index"]
        assert 0 <= index < len(register["verified_events"])
        event = register["verified_events"][index]
        assert event["target_competition"] == row["competition"]
        assert event["kickoff_utc"] == row["kickoff_utc"]
        assert event["official_fixture_label"] == row["official_fixture_label"]
        assert event["official_evidence"]["url"] == row["official_source_url"]
        event_observations = {
            (observation["provider"], observation["provider_event_id"])
            for observation in event["provider_observations"]
        }
        assert (row["left"]["provider"], row["left"]["event_id"]) in event_observations
        assert (row["right"]["provider"], row["right"]["event_id"]) in event_observations
        assert row["linked_or_merged"] is False

    for row in pending:
        assert row["official_event_index"] is None
        assert row["official_fixture_label"] is None
        assert row["official_source_url"] is None
        assert row["linked_or_merged"] is False



def test_final_candidate_resolution_audit_has_complete_raw_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/official_fixture_audit_expansion_3_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )

    assert audit["summary"]["officially_verified_unique_fixtures"] == 14
    assert audit["summary"]["target_competitions"] == 6
    assert audit["summary"]["provider_observations"] == 31
    assert audit["summary"]["provider_observations_with_raw_response_provenance"] == 31
    assert audit["summary"]["kickoff_conflicts"] == 0
    assert audit["summary"]["unmatched_selected_fixtures"] == 0
    assert audit["summary"]["automatic_fuzzy_links_created"] == 0
    assert audit["summary"]["canonical_team_ids_assigned"] == 0
    assert len(audit["raw_response_manifest"]) == 5

    for fixture in audit["fixtures"]:
        assert fixture[3].endswith("Z")
        assert fixture[6] in range(len(audit["official_sources"]))
        assert len(fixture[7]) >= 2
        for observation in fixture[7]:
            manifest_index = observation[8]
            assert manifest_index in range(len(audit["raw_response_manifest"]))
            manifest = audit["raw_response_manifest"][manifest_index]
            assert manifest[0] == observation[0]
            assert manifest[1]
            assert manifest[2].startswith("https://")
            assert manifest[3].endswith("Z")
            assert len(manifest[4]) == 64
