from __future__ import annotations

import json
from pathlib import Path

from openfooty.football_charts_api_discovery import audit_discovery, render_markdown


def test_discovery_maps_exact_names_countries_and_seasons(tmp_path: Path) -> None:
    leagues = {
        "leagues": [
            {
                "code": "premier",
                "name": "Premier League",
                "country": "England",
                "seasons": ["2025-2026", "2026-2027"],
            },
            {
                "code": "cha",
                "name": "Championship",
                "country": "England",
                "seasons": ["2025-2026"],
            },
            {
                "code": "serie-b",
                "name": "Serie B",
                "country": "Italy",
                "seasons": ["2025-2026", "2026-2027"],
            },
        ]
    }
    openapi = {
        "openapi": "3.0.0",
        "paths": {
            "/api/v1/leagues/": {},
            "/api/v1/leagues/{league}/table/": {},
            "/api/v1/leagues/{league}/results/": {},
            "/api/v1/leagues/{league}/fixtures/": {},
        },
    }
    leagues_path = tmp_path / "leagues.json"
    openapi_path = tmp_path / "openapi.json"
    leagues_path.write_text(json.dumps(leagues), encoding="utf-8")
    openapi_path.write_text(json.dumps(openapi), encoding="utf-8")

    report = audit_discovery(leagues_path, openapi_path, retrieved_at_utc="2026-11-26T00:00:00Z")
    assert report["catalogue"]["record_count"] == 3
    assert report["target_competition_coverage"]["Premier League"]["current_season_available"] is True
    assert report["target_competition_coverage"]["Championship"]["current_season_available"] is False
    assert report["target_competition_coverage"]["Serie B"]["covered"] is True
    assert report["summary"]["targets_found"] == 3
    assert report["source"]["request_count"] == 2
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    assert "CANDIDATE_ONLY" in render_markdown(report)


def test_discovery_marks_name_only_and_ambiguous_matches(tmp_path: Path) -> None:
    leagues = [
        {"code": "one", "name": "Premier League", "seasons": ["2026-2027"]},
        {"code": "two", "name": "Premier League", "seasons": ["2026-2027"]},
    ]
    openapi = {"paths": {}}
    leagues_path = tmp_path / "leagues.json"
    openapi_path = tmp_path / "openapi.json"
    leagues_path.write_text(json.dumps(leagues), encoding="utf-8")
    openapi_path.write_text(json.dumps(openapi), encoding="utf-8")

    report = audit_discovery(leagues_path, openapi_path)
    target = report["target_competition_coverage"]["Premier League"]
    assert target["mapping_status"] == "NAME_ONLY_COUNTRY_UNVERIFIED"
    assert target["ambiguous"] is True
    assert target["covered"] is True


def test_discovery_does_not_invent_unsupported_competitions(tmp_path: Path) -> None:
    leagues_path = tmp_path / "leagues.json"
    openapi_path = tmp_path / "openapi.json"
    leagues_path.write_text(json.dumps({"leagues": []}), encoding="utf-8")
    openapi_path.write_text(json.dumps({"paths": {}}), encoding="utf-8")

    report = audit_discovery(leagues_path, openapi_path)
    assert report["catalogue"]["schema_recognised"] is False
    assert report["qualification"]["status"] == "UNAVAILABLE_OR_UNKNOWN_SCHEMA"
    assert report["summary"]["targets_found"] == 0
    assert all(not value["covered"] for value in report["target_competition_coverage"].values())
