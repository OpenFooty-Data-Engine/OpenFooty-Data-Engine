from __future__ import annotations

import hashlib
import io
import json
import tomllib
import urllib.error
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from openfooty.openfootapi_probe import (
    build_fixture_query,
    map_target_competitions,
    request_json,
    summarize_fixture_response,
    summarize_payload,
)


def _controls(path: Path) -> Path:
    permissions = {
        "discovery": True,
        "technical_evaluation": True,
        "quarantine_retention": False,
        "collection_retention": False,
        "canonical_ingestion": False,
        "analytics": False,
        "training": False,
        "evaluation": False,
        "prediction": False,
        "redistribution": False,
        "commercial_use": False,
    }
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "openfootapi": {
                "enabled": True,
                "status": "TECHNICAL_TEST_ONLY",
                "rights_status": "SYNTHETIC_TEST_SCOPE",
                "approved_use_scope": "Synthetic unit test technical evaluation only.",
                "activity_permissions": permissions,
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }), encoding="utf-8")
    return path


def test_summarize_payload_preserves_available_provenance_fields() -> None:
    payload = {
        "data": [{
            "id": "comp_example",
            "name": "Example League",
            "season": "2026/27",
            "license": "CC0-1.0",
            "capabilities": {"fixtures": True},
        }],
        "meta": {
            "count": 1,
            "sources": [{"name": "Example Source", "license": "CC0-1.0"}],
            "scope": {"window": {"from": "2026-11-20", "to": "2026-11-26"}},
        },
    }
    summary = summarize_payload(payload)
    assert summary["data_count"] == 1
    assert summary["sample_records"][0]["license"] == "CC0-1.0"
    assert summary["meta"]["sources"][0]["name"] == "Example Source"
    assert summary["meta"]["scope"]["window"]["from"] == "2026-11-20"


def test_map_target_competitions_requires_name_and_region_match() -> None:
    targets = [
        {"competition_id": "eng-premier-league", "name": "Premier League", "region": "England"},
        {"competition_id": "sco-premiership", "name": "Premiership", "region": "Scotland"},
        {"competition_id": "afcon", "name": "Africa Cup of Nations", "region": "Africa"},
    ]
    catalogue = [
        {"id": "comp_premier_league_eng", "name": "Premier League", "country": "England",
         "source": {"name": "FotMob", "license": "Unlicensed-Beta"}},
        {"id": "comp_premier_league_sau", "name": "Premier League", "country": "Saudi Arabia"},
        {"id": "comp_scottish_prem_sco", "name": "Scottish Premiership", "country": "Scotland"},
    ]
    mapped = map_target_competitions(targets, catalogue)
    assert mapped[0]["provider_competition_id"] == "comp_premier_league_eng"
    assert mapped[0]["mapping_status"] == "matched"
    assert mapped[1]["provider_competition_id"] == "comp_scottish_prem_sco"
    assert mapped[1]["mapping_status"] == "matched"
    assert mapped[2]["mapping_status"] == "not_in_provider_catalogue"


def test_map_target_competitions_marks_ambiguous_matches() -> None:
    target = [{"competition_id": "x", "name": "Premier League", "region": "England"}]
    catalogue = [
        {"id": "one", "name": "Premier League", "country": "England"},
        {"id": "two", "name": "Premier League", "country": "England"},
    ]
    result = map_target_competitions(target, catalogue)
    assert result[0]["mapping_status"] == "ambiguous_provider_catalogue_match"
    assert result[0]["candidate_provider_ids"] == ["one", "two"]


def test_build_fixture_query_uses_documented_competition_and_status_filters() -> None:
    path = build_fixture_query("comp_premier_league_eng")
    params = parse_qs(urlparse(path).query)
    assert params == {
        "competition": ["comp_premier_league_eng"],
        "status": ["scheduled"],
    }


def test_summarize_fixture_response_records_window_caps_and_source_fields() -> None:
    payload = {
        "data": [{
            "id": "match_1",
            "competitionId": "comp_example",
            "status": "scheduled",
            "kickoffAt": "2026-11-24T19:00:00.000Z",
            "homeTeam": {"id": "home", "name": "Home", "sourceRefs": [{"source": "fotmob"}]},
            "awayTeam": {"id": "away", "name": "Away", "sourceRefs": [{"source": "fotmob"}]},
        }],
        "meta": {
            "count": 1,
            "total_count": 9,
            "preview_limit": 5,
            "pagination": {"next_cursor": "next"},
            "scope": {"window": {"from": "2026-11-20", "to": "2026-11-26"}},
            "sources": [{"name": "FotMob", "license": "Unlicensed-Beta"}],
        },
    }
    summary = summarize_fixture_response(payload)
    assert summary["data_count"] == 1
    assert summary["total_count"] == 9
    assert summary["sample_limited_or_paginated"] is True
    assert summary["status_counts"] == {"scheduled": 1}
    assert summary["row_level_source_fields_present"] == 0
    assert summary["team_source_refs_present"] == 1
    assert summary["sample_matches"][0]["home_team"]["name"] == "Home"


def test_request_json_archives_http_error_body_without_losing_status(
    tmp_path: Path, monkeypatch
) -> None:
    body = b'{"error":{"code":"quota_exceeded","message":"slow down"}}'
    headers = {"Content-Type": "application/json", "Date": "Wed, 18 Nov 2026 00:00:00 GMT"}

    def fake_urlopen(*args, **kwargs):
        raise urllib.error.HTTPError(
            "https://openfootapi.com/v1/matches",
            429,
            "Too Many Requests",
            headers,
            io.BytesIO(body),
        )

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    controls = _controls(tmp_path / "controls.json")
    result = request_json(
        "/v1/matches?competition=comp_example&status=scheduled",
        tmp_path,
        control_path=controls,
    )
    raw = tmp_path / result["raw_body_file"]
    assert result["http_status"] == 429
    assert result["json_valid"] is True
    assert result["source_permissions"]["activity_permissions"]["technical_evaluation"] is True
    assert result["source_permissions"]["activity_permissions"]["training"] is False
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == result["body_sha256"]
    assert json.loads(raw.read_text())["error"]["code"] == "quota_exceeded"
    assert result["_parsed_payload"]["error"]["code"] == "quota_exceeded"


def test_target_competitions_config_has_twenty_targets() -> None:
    path = Path(__file__).resolve().parents[1] / "config" / "target_competitions.toml"
    config = tomllib.loads(path.read_text(encoding="utf-8"))
    assert config["target_count"] == 20
    assert len(config["competitions"]) == 20


def test_probe_writes_skip_report_when_manual_switch_is_off(
    tmp_path: Path, monkeypatch
) -> None:
    from openfooty import openfootapi_probe

    monkeypatch.setenv("OPENFOOTAPI_AUDIT_DIR", str(tmp_path))
    monkeypatch.setattr(
        "openfooty.source_control.operation_is_allowed", lambda *args, **kwargs: False
    )
    assert openfootapi_probe.main() == 0
    report = json.loads((tmp_path / "qualification_report.json").read_text())
    assert report["decision"] == "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_BLOCKED"
    assert report["requests_attempted"] == 0
