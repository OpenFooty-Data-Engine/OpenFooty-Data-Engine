import json
from pathlib import Path


def test_27_nov_candidate_review_is_official_context_only_and_non_linking():
    root = Path(__file__).parents[1]
    report = json.loads(
        (
            root
            / "data/identity/manual_alias_candidate_review_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )
    register = json.loads(
        (root / "data/identity/team_aliases_2026-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert report["summary"]["candidate_pairs"] == 25
    assert report["summary"]["official_context_confirmed"] == 25
    assert report["summary"]["pending_official_event_evidence"] == 0
    assert report["summary"]["confirmed_unique_event_contexts"] == 25
    assert report["summary"]["automatic_links_created"] == 0
    assert report["summary"]["canonical_ids_assigned"] == 0
    assert report["scope"]["current_run_candidate_pair_rows"] == 81
    assert report["scope"]["exact_pair_rows_already_in_previous_review"] == 56
    assert report["scope"]["new_unique_candidate_pairs"] == 25
    assert len(report["candidate_pairs"]) == 25

    for candidate in report["candidate_pairs"]:
        assert candidate["status"] == "OFFICIAL_CONTEXT_CONFIRMED_SEASON_SCOPED_REGISTER_ONLY"
        assert candidate["linked_or_merged"] is False
        index = candidate["official_event_index"]
        event = register["verified_events"][index]
        assert event["target_competition"] == candidate["competition"]
        assert event["kickoff_utc"] == candidate["kickoff_utc"]
        assert event["official_fixture_label"] == candidate["official_fixture_label"]
        observations = {
            (row["provider"], row["provider_event_id"])
            for row in event["provider_observations"]
        }
        assert (candidate["left"]["provider"], candidate["left"]["event_id"]) in observations
        assert (candidate["right"]["provider"], candidate["right"]["event_id"]) in observations
        valid_sources = {event["official_evidence"]["url"]} | {\n            row["url"] for row in event.get("supplemental_evidence", [])\n        }\n        assert candidate["official_source_url"] in valid_sources
        assert candidate["evidence_audit"] == "data/verification/official_fixture_audit_expansion_4_2026-11-27.json"
