import json
import re
from pathlib import Path


def test_datasports_highlightly_result_audit_expansion_has_official_score_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/official_result_audit_expansion_datasports_highlightly_2026-11-27.json"
        ).read_text(encoding="utf-8")
    )
    summary = audit["summary"]
    assert audit["decision"] == "PASS_FOR_STRATIFIED_OFFICIAL_FINAL_SCORE_SAMPLE_ONLY"
    assert summary["officially_verified_unique_results"] == 6
    assert summary["target_competitions"] == 2
    assert summary["provider_observations"] == 12
    assert summary["provider_observations_by_provider"] == {
        "datasportsapi": 6,
        "highlightly": 6,
    }
    assert summary["provider_observations_with_raw_response_provenance"] == 12
    assert summary["provider_observations_with_raw_record_hashes"] == 12
    assert summary["score_conflicts"] == 0
    assert summary["official_score_agreement_rate"] == 1.0
    assert len(audit["fixtures"]) == 6
    assert len(audit["raw_response_manifest"]) == 5
    assert len(audit["official_sources"]) == 5

    seen = set()
    provider_counts = {"datasportsapi": 0, "highlightly": 0}
    for fixture in audit["fixtures"]:
        (
            competition,
            date,
            official_time_display,
            kickoff_utc,
            official_home,
            official_away,
            official_home_score,
            official_away_score,
            score_source_index,
            time_source_index,
            observations,
        ) = fixture
        assert date == kickoff_utc[:10]
        assert kickoff_utc.endswith("Z")
        assert official_home and official_away and official_time_display
        assert score_source_index in range(len(audit["official_sources"]))
        assert time_source_index in range(len(audit["official_sources"]))
        assert len(observations) == 2
        key = (competition, kickoff_utc, official_home, official_away)
        assert key not in seen
        seen.add(key)

        for observation in observations:
            assert len(observation) == 13
            (
                provider,
                event_id,
                competition_id,
                season_id,
                home_id,
                home_name,
                away_id,
                away_name,
                home_score,
                away_score,
                manifest_index,
                lifecycle,
                row_hash,
            ) = observation
            assert provider in provider_counts
            assert event_id and competition_id and home_id and home_name and away_id and away_name
            assert home_score == official_home_score
            assert away_score == official_away_score
            assert manifest_index in range(len(audit["raw_response_manifest"]))
            manifest = audit["raw_response_manifest"][manifest_index]
            assert manifest[0] == provider
            assert manifest[2].startswith("https://")
            assert manifest[3].endswith("Z")
            assert re.fullmatch(r"[0-9a-f]{64}", manifest[4])
            assert re.fullmatch(r"[0-9a-f]{64}", row_hash)
            if provider == "datasportsapi":
                assert lifecycle == "finished"
            else:
                assert lifecycle["description"] == "Finished"
            provider_counts[provider] += 1
    assert provider_counts == {"datasportsapi": 6, "highlightly": 6}
