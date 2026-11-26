import json
from pathlib import Path


def test_manual_alias_candidate_review_is_evidence_scoped_and_non_linking():
    root = Path(__file__).parents[1]
    report = json.loads(
        (
            root
            / "data/identity/manual_alias_candidate_review_2026-11-26.json"
        ).read_text(encoding="utf-8")
    )
    register = json.loads(
        (root / "data/identity/team_aliases_2026-27.json").read_text(
            encoding="utf-8"
        )
    )

    assert report["schema_version"] == 1
    assert report["scope"]["target_season"] == "2026-27"
    assert report["scope"]["candidates_are_suggestions_only"] is True
    assert report["scope"]["automatic_fuzzy_linking_authorized"] is False
    assert report["summary"]["candidate_pairs"] == 68
    assert report["summary"]["official_context_confirmed"] == 26
    assert report["summary"]["pending_official_event_evidence"] == 42
    assert report["summary"]["confirmed_unique_event_contexts"] == 21
    assert report["summary"]["automatic_links_created"] == 0
    assert report["summary"]["canonical_ids_assigned"] == 0
    assert len(report["candidate_pairs"]) == 68

    confirmed = 0
    pending = 0
    for candidate in report["candidate_pairs"]:
        assert candidate["linked_or_merged"] is False
        assert candidate["left"]["event_id"]
        assert candidate["right"]["event_id"]

        if candidate["status"] == "OFFICIAL_CONTEXT_CONFIRMED_SEASON_SCOPED_REGISTER_ONLY":
            confirmed += 1
            index = candidate["official_event_index"]
            event = register["verified_events"][index]
            assert event["target_competition"] == candidate["competition"]
            assert event["kickoff_utc"] == candidate["kickoff_utc"]
            observed = {
                (row["provider"], row["provider_event_id"])
                for row in event["provider_observations"]
            }
            assert (
                candidate["left"]["provider"],
                candidate["left"]["event_id"],
            ) in observed
            assert (
                candidate["right"]["provider"],
                candidate["right"]["event_id"],
            ) in observed
            assert candidate["official_source_url"] == event["official_evidence"]["url"]
            assert candidate["evidence_audit"]
        else:
            assert candidate["status"] == "PENDING_OFFICIAL_EVENT_EVIDENCE"
            pending += 1
            assert candidate["official_event_index"] is None
            assert candidate["official_source_url"] is None

    assert confirmed == 26
    assert pending == 42
