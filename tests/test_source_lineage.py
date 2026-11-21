import hashlib
import json

import pytest

from openfooty.source_lineage import validate_source_lineage_registry


def packet():
    return {
        "cases": [
            {
                "fixture": {"home_team_name": "Home", "away_team_name": "Away"},
                "field_results": {
                    "status": {
                        "outcome": "match",
                        "evidence": [
                            {
                                "source_id": "secondary",
                                "source_family_id": "family-secondary",
                                "url": "https://secondary.example/event",
                            },
                            {
                                "source_id": "primary",
                                "source_family_id": "family-primary",
                                "url": "https://primary.example/event",
                            },
                        ],
                    }
                },
            }
        ]
    }


def registry():
    return {
        "source_family_splits": [],
        "source_relationships": [
            {
                "relationship_id": "secondary-primary",
                "child_source_id": "secondary",
                "child_source_family_id": "family-secondary",
                "parent_source_id": "primary",
                "parent_source_family_id": "family-primary",
                "relationship": "secondary_republication",
                "review_status": "verified",
                "scope_fields": ["status"],
                "evidence_urls": [
                    "https://secondary.example/event",
                    "https://primary.example/event",
                ],
                "basis": "The secondary source explicitly reproduces the primary source.",
            }
        ],
        "provider_independence": [
            {"source_family_id": "family-secondary", "status": "unknown"},
            {"source_family_id": "family-primary", "status": "unknown"},
        ],
        "scope": {
            "matched_case_count": 1,
            "evidence_observation_count": 2,
            "source_family_count": 2,
            "source_id_count": 2,
            "multi_source_case_count": 1,
        },
    }


def test_validates_field_scoped_secondary_republication_without_provider_promotion():
    result = validate_source_lineage_registry(packet(), registry())
    assert result["valid"] is True
    assert result["verified_public_source_relationship_count"] == 1
    assert result["verified_independent_from_provider_count"] == 0
    assert result["provider_independence_status"] == "unknown_for_all_observed_families"


def test_rejects_verified_relationship_without_parent_evidence_url():
    invalid = registry()
    invalid["source_relationships"][0]["evidence_urls"] = [
        "https://secondary.example/event"
    ]
    with pytest.raises(ValueError, match="parent-source URL"):
        validate_source_lineage_registry(packet(), invalid)


def test_rejects_provider_independence_promotion_without_provider_evidence():
    invalid = registry()
    invalid["provider_independence"][0]["status"] = "verified_independent"
    with pytest.raises(ValueError, match="cannot be promoted"):
        validate_source_lineage_registry(packet(), invalid)


def test_rejects_source_id_split_across_families():
    invalid_packet = packet()
    invalid_packet["cases"][0]["field_results"]["status"]["evidence"][1]["source_id"] = (
        "secondary"
    )
    with pytest.raises(ValueError, match="multiple source families"):
        validate_source_lineage_registry(invalid_packet, registry())


def test_rejects_scope_that_is_not_present_on_parent_source():
    invalid = registry()
    invalid["source_relationships"][0]["scope_fields"] = ["kickoff_utc"]
    with pytest.raises(ValueError, match="scope_fields"):
        validate_source_lineage_registry(packet(), invalid)


def test_multiple_source_ids_in_one_family_do_not_count_as_independent_families():
    current = packet()
    current["cases"][0]["field_results"]["status"]["evidence"][1]["source_family_id"] = (
        "family-secondary"
    )
    current["cases"][0]["field_results"]["status"]["evidence"][1]["source_id"] = (
        "secondary-alias"
    )
    current_registry = registry()
    current_registry["source_relationships"] = []
    current_registry["provider_independence"] = [
        {"source_family_id": "family-secondary", "status": "unknown"}
    ]
    current_registry["scope"]["source_family_count"] = 1
    current_registry["scope"]["source_id_count"] = 2
    current_registry["scope"]["multi_source_case_count"] = 0
    result = validate_source_lineage_registry(current, current_registry)
    assert result["multi_source_case_count"] == 0


def _provider_fingerprint_fixture(tmp_path):
    public_url = (
        "https://www.sofascore.com/es/football/match/"
        "agaverosc-femenil-mineros-de-zacatecas-femenil/HXwksMXwk"
    )
    request_url = "https://v2.football.sportsapipro.com/api/schedule/2026-11-21?page=26"
    raw = {
        "success": True,
        "events": [
            {
                "id": 17495499,
                "customId": "HXwksMXwk",
                "tournament": {"name": "Grupo 4", "uniqueTournament": {"name": "Liga TDP Femenil", "id": 39648}},
                "homeTeam": {"name": "Mineros de Zacatecas Femenil"},
                "awayTeam": {"name": "Agaveros F.C. Femenil"},
                "startTimestamp": 1795298400,
                "roundInfo": {"round": 10},
                "crowdsourcingEnabled": True,
                "eventFilters": {"category": ["club"]},
            }
        ],
    }
    raw_bytes = json.dumps(raw, separators=(",", ":")).encode("utf-8")
    raw_hash = hashlib.sha256(raw_bytes).hexdigest()
    (tmp_path / "sportsapipro_next_day_schedule_page_26.raw").write_bytes(raw_bytes)
    qualification_report = {
        "source_id": "sportsapipro",
        "results": [
            {
                "name": "next_day_schedule_page_26",
                "url": request_url,
                "http_status": 200,
                "raw_file": "sportsapipro_next_day_schedule_page_26.raw",
                "sha256": raw_hash,
                "validation": {"valid": True},
                "transport_error": None,
            }
        ],
    }
    (tmp_path / "qualification_report.json").write_text(
        json.dumps(qualification_report), encoding="utf-8"
    )
    evidence_note = (
        "Sofascore Schema.org startDate 2026-11-21T22:00:00.000Z; "
        "the page exposes the provider-matching tournament identifier 39648 and Jornada 10."
    )
    provider_packet = {
        "cases": [
            {
                "fixture": {
                    "home_team_name": "Mineros de Zacatecas Femenil",
                    "away_team_name": "Agaveros F.C. Femenil",
                },
                "field_results": {
                    "competition": {
                        "evidence": [
                            {
                                "source_id": "sofascore",
                                "source_family_id": "family-sofascore",
                                "url": public_url,
                                "observation_note": evidence_note,
                            }
                        ]
                    },
                    "kickoff_utc": {
                        "evidence": [
                            {
                                "source_id": "sofascore",
                                "source_family_id": "family-sofascore",
                                "url": public_url,
                                "observation_note": evidence_note,
                            }
                        ]
                    },
                },
            }
        ]
    }
    provider_registry = {
        "target_provider": {"source_id": "sportsapipro"},
        "source_family_splits": [],
        "source_relationships": [],
        "provider_lineage_observations": [
            {
                "observation_id": "sportsapipro-sofascore-mineros-20261121",
                "provider_source_id": "sportsapipro",
                "provider_request_name": "next_day_schedule_page_26",
                "provider_request_url": request_url,
                "provider_raw_file": "sportsapipro_next_day_schedule_page_26.raw",
                "provider_raw_sha256": raw_hash,
                "provider_event_id": 17495499,
                "provider_custom_id": "HXwksMXwk",
                "provider_unique_tournament_id": 39648,
                "provider_tournament_name": "Grupo 4",
                "provider_unique_tournament_name": "Liga TDP Femenil",
                "provider_start_timestamp": 1795298400,
                "expected_kickoff_utc": "2026-11-21T22:00:00Z",
                "provider_round": 10,
                "home_team_name": "Mineros de Zacatecas Femenil",
                "away_team_name": "Agaveros F.C. Femenil",
                "required_provider_event_keys": [
                    "customId",
                    "roundInfo",
                    "crowdsourcingEnabled",
                    "eventFilters",
                ],
                "public_source_id": "sofascore",
                "public_source_family_id": "family-sofascore",
                "public_source_url": public_url,
                "public_source_custom_id": "HXwksMXwk",
                "public_unique_tournament_id": 39648,
                "required_public_note_fragments": [
                    "39648",
                    "2026-11-21T22:00:00.000Z",
                    "Jornada 10",
                ],
                "evidence_urls": [request_url, public_url],
                "relationship": "probable_shared_namespace",
                "review_status": "probable",
                "confidence": "high",
                "provider_independence_status": "probable_shared_upstream",
            }
        ],
        "provider_independence": [
            {"source_family_id": "family-sofascore", "status": "probable_shared_upstream"}
        ],
        "scope": {
            "matched_case_count": 1,
            "evidence_observation_count": 2,
            "source_family_count": 1,
            "source_id_count": 1,
            "multi_source_case_count": 0,
        },
    }
    return provider_packet, provider_registry


def test_validates_probable_sofascore_shared_namespace_from_archived_provider_response(tmp_path):
    provider_packet, provider_registry = _provider_fingerprint_fixture(tmp_path)
    result = validate_source_lineage_registry(
        provider_packet, provider_registry, provider_artifact_dir=tmp_path
    )
    assert result["probable_shared_upstream_count"] == 1
    assert result["verified_independent_from_provider_count"] == 0
    assert result["provider_independence_status"] == "mixed_probable_shared_upstream_and_unknown"


def test_rejects_probable_shared_upstream_without_provider_lineage_evidence():
    provider_packet = {
        "cases": [
            {
                "field_results": {
                    "competition": {
                        "evidence": [
                            {
                                "source_id": "sofascore",
                                "source_family_id": "family-sofascore",
                                "url": "https://www.sofascore.com/event/HXwksMXwk",
                            }
                        ]
                    }
                }
            }
        ]
    }
    invalid_registry = {
        "provider_independence": [
            {"source_family_id": "family-sofascore", "status": "probable_shared_upstream"}
        ],
        "scope": {
            "matched_case_count": 1,
            "evidence_observation_count": 1,
            "source_family_count": 1,
            "source_id_count": 1,
            "multi_source_case_count": 0,
        },
    }
    with pytest.raises(ValueError, match="requires provider-specific lineage evidence"):
        validate_source_lineage_registry(provider_packet, invalid_registry)


def test_rejects_provider_custom_id_mismatch_even_when_archive_hash_is_valid(tmp_path):
    provider_packet, provider_registry = _provider_fingerprint_fixture(tmp_path)
    provider_registry["provider_lineage_observations"][0]["provider_custom_id"] = "wrong-id"
    with pytest.raises(ValueError, match="customId"):
        validate_source_lineage_registry(
            provider_packet, provider_registry, provider_artifact_dir=tmp_path
        )
