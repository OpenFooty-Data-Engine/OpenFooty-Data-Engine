import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def test_official_fixture_audit_sample_is_complete_and_provenance_backed():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (root / "data/verification/official_fixture_audit_2026-11-26.json").read_text(
            encoding="utf-8"
        )
    )

    assert audit["schema_version"] == 1
    assert audit["target_season"] == "2026-27"
    assert audit["decision"] == "PASS_FOR_STRATIFIED_OFFICIAL_FIXTURE_CORROBORATION_SAMPLE_ONLY"
    assert audit["summary"]["officially_verified_unique_fixtures"] == 30
    assert audit["summary"]["target_competitions"] == 5
    assert audit["summary"]["fixtures_per_competition"] == 6
    assert audit["summary"]["provider_observations"] == 78
    assert audit["summary"]["provider_observations_with_raw_response_provenance"] == 78
    assert audit["summary"]["kickoff_conflicts"] == 0
    assert audit["summary"]["automatic_fuzzy_links_created"] == 0
    assert audit["summary"]["canonical_team_ids_assigned"] == 0

    sources = audit["official_sources"]
    source_index = {row[0]: i for i, row in enumerate(sources)}
    manifest = audit["raw_response_manifest"]
    assert len(manifest) == len({row[1] for row in manifest})

    counts = Counter(row[0] for row in audit["fixtures"])
    assert len(counts) == 5
    assert set(counts.values()) == {6}

    seen = set()
    observation_count = 0
    for fixture in audit["fixtures"]:
        competition, date, local_kickoff, kickoff, home, away, source_i, observations = fixture
        assert source_i == source_index[competition]
        source = sources[source_i]
        utc = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        local = utc.astimezone(ZoneInfo(source[3]))
        assert local.strftime("%Y-%m-%d") == date
        assert local.strftime("%H:%M") == local_kickoff
        assert source[2].startswith("https://")

        key = (competition, kickoff, home, away)
        assert key not in seen
        seen.add(key)
        assert len(observations) >= 1

        for observation in observations:
            observation_count += 1
            assert len(observation) == 9
            (
                provider,
                event_id,
                competition_id,
                season_id,
                home_id,
                home_name,
                away_id,
                away_name,
                manifest_i,
            ) = observation
            assert all((provider, event_id, competition_id, home_id, home_name, away_id, away_name))
            response = manifest[manifest_i]
            assert response[0] == provider
            assert response[2].startswith("https://")
            assert response[3].endswith("Z")
            assert len(response[4]) == 64

    assert observation_count == 78
