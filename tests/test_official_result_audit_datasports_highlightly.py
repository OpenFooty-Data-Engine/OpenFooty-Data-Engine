import json
from collections import Counter
from pathlib import Path


def test_datasports_and_highlightly_official_result_audit_has_exact_scores_and_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/official_result_audit_datasports_highlightly_2026-11-27.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["schema_version"] == 1
    assert audit["target_season"] == "2026-27"
    assert audit["decision"] == "PASS_FOR_STRATIFIED_OFFICIAL_FINAL_SCORE_SAMPLE_ONLY"
    summary = audit["summary"]
    assert summary["officially_verified_unique_results"] == 30
    assert summary["target_competitions"] == 6
    assert summary["provider_observations"] == 60
    assert summary["provider_observations_by_provider"] == {
        "datasportsapi": 30,
        "highlightly": 30,
    }
    assert summary["provider_observations_with_raw_response_provenance"] == 60
    assert summary["lifecycle_finished_confirmed"] == 60
    assert summary["score_conflicts"] == 0

    sources = audit["official_sources"]
    manifest = audit["raw_response_manifest"]
    assert len(sources) == 6
    assert len(manifest) == 8
    for source in sources:
        assert source[2].startswith("https://")
    for item in manifest:
        assert item[0] in {"datasportsapi", "highlightly"}
        assert item[2].startswith("https://")
        assert item[3].endswith("Z")
        assert len(item[4]) == 64

    counts = Counter(row[0] for row in audit["fixtures"])
    assert len(counts) == 6
    assert sum(counts.values()) == 30
    seen = set()
    event_ids = {"datasportsapi": set(), "highlightly": set()}
    observations = 0
    for row in audit["fixtures"]:
        competition, date, kickoff, home, away, home_score, away_score, source_i, obs = row
        assert sources[source_i][0] == competition
        assert kickoff.endswith("Z")
        key = (competition, date, home, away)
        assert key not in seen
        seen.add(key)
        assert len(obs) == 2
        assert {item[0] for item in obs} == {"datasportsapi", "highlightly"}
        for item in obs:
            observations += 1
            assert len(item) == 12
            (
                provider, event_id, comp_id, season_id, home_id, home_name,
                away_id, away_name, provider_home_score, provider_away_score,
                lifecycle, manifest_i,
            ) = item
            assert event_id and comp_id and home_id and home_name and away_id and away_name
            assert event_id not in event_ids[provider]
            event_ids[provider].add(event_id)
            assert manifest[manifest_i][0] == provider
            assert provider_home_score == home_score
            assert provider_away_score == away_score
            if provider == "datasportsapi":
                assert lifecycle == "finished"
            else:
                assert lifecycle["description"] == "Finished"
    assert observations == 60
