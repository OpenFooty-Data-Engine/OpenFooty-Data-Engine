import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def test_second_fixture_audit_expansion_is_complete_and_provenance_backed():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/official_fixture_audit_expansion_2_2026-11-26.json"
        ).read_text(encoding="utf-8")
    )

    assert audit["schema_version"] == 1
    assert audit["target_season"] == "2026-27"
    assert audit["summary"]["additional_fixtures"] == 30
    assert audit["summary"]["additional_competitions"] == 5
    assert audit["summary"]["fixtures_per_competition"] == 6
    assert audit["summary"]["provider_observations"] == 39
    assert audit["summary"]["ordered_pairing_matches"] == 30
    assert audit["summary"]["exact_utc_kickoff_matches"] == 30
    assert audit["summary"]["kickoff_conflicts"] == 0
    assert audit["summary"]["canonical_ingestion_authorized"] is False
    assert audit["summary"]["source_promotion_authorized"] is False
    assert audit["summary"]["prediction_use_authorized"] is False

    sources = {row["source_id"]: row for row in audit["official_sources"]}
    manifest = {row["manifest_id"]: row for row in audit["response_manifest"]}
    counts = Counter(row["competition"] for row in audit["fixtures"])
    assert len(counts) == 5
    assert set(counts.values()) == {6}
    assert len(audit["fixtures"]) == 30
    assert len(manifest) == 10

    seen = set()
    observation_count = 0
    for fixture in audit["fixtures"]:
        source = sources[fixture["competition"]]
        utc = datetime.fromisoformat(fixture["kickoff_utc"].replace("Z", "+00:00"))
        local = utc.astimezone(ZoneInfo(source["timezone"]))
        assert local.strftime("%Y-%m-%d %H:%M") == fixture["official_local_kickoff"]

        key = (
            fixture["competition"],
            fixture["kickoff_utc"],
            fixture["official_home"],
            fixture["official_away"],
        )
        assert key not in seen
        seen.add(key)

        for observation in fixture["observations"]:
            observation_count += 1
            (
                provider,
                event_id,
                home_team_id,
                home_name,
                away_team_id,
                away_name,
                manifest_id,
            ) = observation
            assert all(
                (provider, event_id, home_team_id, home_name, away_team_id, away_name)
            )
            response = manifest[manifest_id]
            assert response["provider"] == provider
            assert response["source_url"].startswith("https://")
            assert response["retrieved_at_utc"].endswith("Z")
            assert len(response["response_sha256"]) == 64

    assert observation_count == 39
