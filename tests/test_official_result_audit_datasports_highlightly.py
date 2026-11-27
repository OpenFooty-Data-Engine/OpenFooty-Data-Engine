import json
from collections import Counter
from pathlib import Path


def test_datasports_and_highlightly_official_result_audit_has_exact_scores_and_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/official_result_audit_datasports_highlightly_2026-11-27.json").read_text(encoding="utf-8")
    )
    assert audit["schema_version"] == 1
    assert audit["target_season"] == "2026-27"
    assert audit["decision"] == "PASS_FOR_STRATIFIED_OFFICIAL_FINAL_SCORE_SAMPLE_ONLY"
    summary = audit["summary"]
    assert summary["officially_verified_unique_results"] == 30
    assert summary["target_competitions"] == 6
    assert summary["provider_observations"] == 60
    assert summary["provider_observations_by_provider"] == {"datasportsapi": 30, "highlightly": 30}
    assert summary["provider_observations_with_raw_response_provenance"] == 60
    assert summary["lifecycle_finished_confirmed"] == 60
    assert summary["score_conflicts"] == 0

    sources, manifest = audit["official_sources"], audit["raw_response_manifest"]
    assert len(sources) == 6
    assert len(manifest) == 8
    assert all(source[2].startswith("https://") for source in sources)
    assert all(item[0] in {"datasportsapi", "highlightly"} and item[2].startswith("https://")
               and item[3].endswith("Z") and len(item[4]) == 64 for item in manifest)

    counts = Counter(row[0] for row in audit["fixtures"])
    assert len(counts) == 6 and sum(counts.values()) == 30
    seen, event_ids, observations = set(), {"datasportsapi": set(), "highlightly": set()}, 0
    for row in audit["fixtures"]:
        competition, date, kickoff, home, away, home_score, away_score, source_i, obs = row
        assert sources[source_i][0] == competition and kickoff.endswith("Z")
        key = (competition, date, home, away)
        assert key not in seen
        seen.add(key)
        assert len(obs) == 2 and {item[0] for item in obs} == {"datasportsapi", "highlightly"}
        for item in obs:
            observations += 1
            assert len(item) == 10
            provider, event_id, comp_id, season_id, home_id, away_id, p_home, p_away, lifecycle, manifest_i = item
            assert event_id and comp_id and home_id and away_id
            assert event_id not in event_ids[provider]
            event_ids[provider].add(event_id)
            assert manifest[manifest_i][0] == provider
            assert (p_home, p_away) == (home_score, away_score)
            assert lifecycle == ("finished" if provider == "datasportsapi" else "Finished")
    assert observations == 60
