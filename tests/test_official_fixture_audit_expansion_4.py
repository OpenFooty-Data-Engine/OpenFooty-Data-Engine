import json
from pathlib import Path


def test_official_fixture_audit_expansion_4_has_complete_fixture_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/official_fixture_audit_expansion_4_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )
    assert audit["decision"] == "PASS_OFFICIAL_FIXTURE_CONTEXT_ONLY"
    assert audit["summary"]["officially_verified_unique_fixtures"] == 25
    assert audit["summary"]["target_competitions"] == 7
    assert audit["summary"]["provider_observations"] == 50
    assert audit["summary"]["provider_observations_by_provider"] == {
        "datasportsapi": 4,
        "highlightly": 25,
        "football_data": 21,
    }
    assert audit["summary"]["provider_observations_with_raw_response_provenance"] == 50
    assert audit["summary"]["kickoff_conflicts"] == 0
    assert audit["summary"]["unmatched_selected_fixtures"] == 0
    assert audit["summary"]["automatic_fuzzy_links_created"] == 0
    assert audit["summary"]["canonical_team_ids_assigned"] == 0
    assert len(audit["raw_response_manifest"]) == 10
    assert len(audit["fixtures"]) == 25

    for fixture in audit["fixtures"]:
        assert fixture[3].endswith("Z")
        assert fixture[6] in range(len(audit["official_sources"]))
        assert len(fixture[7]) == 2
        for observation in fixture[7]:
            assert len(observation) == 9
            manifest = audit["raw_response_manifest"][observation[8]]
            assert manifest[0] == observation[0]
            assert manifest[1]
            assert manifest[2].startswith("https://")
            assert manifest[3].endswith("Z")
            assert len(manifest[4]) == 64
