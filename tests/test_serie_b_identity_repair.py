from __future__ import annotations

import json

from openfooty.csv_store import CsvStore
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION
from openfooty.serie_b_identity_repair import build_serie_b_identity_repair


def _empty_registry() -> dict:
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": "2026-12-19T00:00:00Z",
        "canonical_teams": [],
        "source_links": [],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }


def test_history_team_is_bound_to_official_name_without_fuzzy_matching(tmp_path):
    store = CsvStore(tmp_path / "data")
    store.write("fixtures", [])
    store.write("teams", [])
    observations = tmp_path / "observations"
    (observations / "observations").mkdir(parents=True)
    envelope = {
        "competition_id": "it-serie-b",
        "season_id": "it-serie-b:2025-26",
        "source_url": "https://github.com/openfootball/football.json",
        "payload_sha256": "a" * 64,
        "normalized_records": {
            "teams": [
                {
                    "team_id": "openfootball:team:avellino",
                    "source_id": "openfootball_football_json",
                    "name": "US Avellino",
                    "country": "Italy",
                    "record_hash": "b" * 64,
                }
            ],
            "fixtures": [
                {
                    "fixture_id": "openfootball:fixture:1",
                    "home_team_id": "openfootball:team:avellino",
                    "away_team_id": "openfootball:team:other",
                }
            ],
        },
    }
    (observations / "observations" / "it-serie-b-2025-26.json").write_text(
        json.dumps(envelope), encoding="utf-8"
    )

    result = build_serie_b_identity_repair(
        _empty_registry(),
        observations_dir=observations,
        data_dir=tmp_path / "data",
        now_utc="2026-12-19T00:00:00Z",
    )

    report = result["report"]
    assert report["summary"]["canonical_teams_created"] == 1
    assert report["summary"]["source_links_created"] == 1
    assert report["summary"]["memberships_created"] == 1
    team = report["created"]["canonical_teams"][0]
    assert team["canonical_name"] == "Avellino"
    link = report["created"]["source_links"][0]
    assert link["observed_team_name"] == "US Avellino"
    assert link["link_status"] == "approved"
    assert link["canonical_team_id"] == team["canonical_team_id"]
