import json
from collections import Counter
from pathlib import Path


def test_official_result_audit_has_exact_score_and_raw_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/official_result_audit_2026-11-26.json").read_text(
            encoding="utf-8"
        )
    )
    assert audit["schema_version"] == 1
    assert audit["target_season"] == "2026-27"
    assert audit["decision"] == "PASS_FOR_STRATIFIED_OFFICIAL_FINAL_SCORE_SAMPLE_ONLY"
    assert audit["summary"]["officially_verified_unique_results"] == 30
    assert audit["summary"]["target_competitions"] == 5
    assert audit["summary"]["results_per_competition"] == 6
    assert audit["summary"]["provider_observations"] == 30
    assert audit["summary"]["provider_observations_with_raw_response_provenance"] == 30
    assert audit["summary"]["score_conflicts"] == 0

    sources = audit["official_sources"]
    manifest = audit["raw_response_manifest"]
    assert len(manifest) == 1
    assert manifest[0][0] == "football_data"
    assert manifest[0][2].startswith("https://")
    assert manifest[0][3].endswith("Z")
    assert len(manifest[0][4]) == 64

    counts = Counter(row[0] for row in audit["fixtures"])
    assert len(counts) == 5
    assert set(counts.values()) == {6}
    seen = set()
    observations = 0
    for row in audit["fixtures"]:
        competition, date, kickoff, home, away, home_score, away_score, source_i, obs = row
        assert sources[source_i][0] == competition
        assert sources[source_i][2].startswith("https://")
        key = (competition, date, home, away)
        assert key not in seen
        seen.add(key)
        assert len(obs) >= 1
        for item in obs:
            observations += 1
            assert len(item) == 11
            (
                provider,
                event_id,
                comp_id,
                season_id,
                home_id,
                home_name,
                away_id,
                away_name,
                provider_home_score,
                provider_away_score,
                manifest_i,
            ) = item
            assert provider == "football_data"
            assert event_id and comp_id and home_id and home_name and away_id and away_name
            assert manifest_i == 0
            assert provider_home_score == home_score
            assert provider_away_score == away_score
    assert observations == 30
