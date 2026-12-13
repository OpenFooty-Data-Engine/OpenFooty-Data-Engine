import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def test_turkiye_super_lig_fixture_audit_has_official_provenance():
    root = Path(__file__).parents[1]
    audit = json.loads(
        (
            root
            / "data/verification/official_fixture_audit_turkey_2026-11-26.json"
        ).read_text(encoding="utf-8")
    )

    assert audit["target_season"] == "2026-27"
    assert audit["summary"]["additional_fixtures"] == 6
    assert audit["summary"]["additional_competitions"] == 1
    assert audit["summary"]["provider_observations"] == 9
    assert audit["summary"]["ordered_pairing_matches"] == 6
    assert audit["summary"]["exact_utc_kickoff_matches"] == 6
    assert audit["summary"]["kickoff_conflicts"] == 0
    assert audit["summary"]["canonical_ingestion_authorized"] is False
    assert audit["summary"]["source_promotion_authorized"] is False
    assert audit["summary"]["prediction_use_authorized"] is False

    source = audit["official_sources"][0]
    assert source["source_id"] == "Süper Lig"
    assert source["timezone"] == "Europe/Istanbul"
    manifest = {row["manifest_id"]: row for row in audit["response_manifest"]}
    assert len(audit["fixtures"]) == 6

    for fixture in audit["fixtures"]:
        assert fixture["competition"] == "Süper Lig"
        assert fixture["region"] == "Türkiye"
        utc = datetime.fromisoformat(fixture["kickoff_utc"].replace("Z", "+00:00"))
        local = utc.astimezone(ZoneInfo(source["timezone"]))
        assert local.strftime("%Y-%m-%d %H:%M") == fixture["official_local_kickoff"]

        for observation in fixture["observations"]:
            provider, event_id, home_id, home_name, away_id, away_name, manifest_id = observation
            assert all((provider, event_id, home_id, home_name, away_id, away_name))
            response = manifest[manifest_id]
            assert response["provider"] == provider
            assert response["source_url"].startswith("https://")
            assert response["retrieved_at_utc"].endswith("Z")
            assert len(response["response_sha256"]) == 64
