from __future__ import annotations

import hashlib
import json

import pytest

from openfooty.identity_resolution import (
    build_identity_resolution_outputs,
    normalize_identity_name,
)


def _evidence(value: str) -> dict[str, str]:
    return {
        "source_id": "official-association",
        "source_family_id": "unresolved:official-association",
        "url": "https://example.org/fixture",
        "independence_status": "unknown",
        "retrieved_at_utc": "2026-11-21T06:00:00Z",
        "observed_value": value,
        "observation_note": "Official schedule evidence.",
    }


def _field(outcome: str, value: str | None = None) -> dict:
    return {
        "outcome": outcome,
        "evidence": [_evidence(value)] if value is not None else [],
    }


def _sample(event_id: str = "100", home_id: int = 1) -> dict:
    return {
        "event_id": event_id,
        "home_team_id": home_id,
        "home_team_name": "Home FC",
        "away_team_id": 2,
        "away_team_name": "Away FC",
        "tournament_id": 10,
        "tournament_name": "Premier League 2026/27",
        "unique_tournament_id": 100,
        "unique_tournament_name": "Premier League",
        "country_alpha2": "GB",
        "country_name": "England",
        "kickoff_utc": "2026-11-21T12:00:00Z",
        "status": "notstarted",
    }


def _record(
    event_id: str = "100",
    *,
    home: tuple[str, str | None] = ("match", "Home FC"),
    away: tuple[str, str | None] = ("match", "Away FC"),
    competition: tuple[str, str | None] = ("match", "Premier League"),
    country: tuple[str, str | None] = ("match", "England"),
    kickoff: tuple[str, str | None] = ("match", "2026-11-21T12:00:00Z"),
    status: tuple[str, str | None] = ("match", "scheduled"),
) -> dict:
    return {
        "event_id": event_id,
        "field_results": {
            "home_team": _field(*home),
            "away_team": _field(*away),
            "competition": _field(*competition),
            "country": _field(*country),
            "kickoff_utc": _field(*kickoff),
            "status": _field(*status),
        },
    }


def _build(samples: list[dict], records: list[dict]):
    return build_identity_resolution_outputs(
        {
            "source_id": "sportsapipro",
            "frame_sha256": "a" * 64,
            "sample": samples,
        },
        records,
        generated_at_utc="2026-11-21T06:30:00Z",
    )


def test_exact_evidence_builds_canonical_register_and_keeps_season_open():
    register, queue, summary = _build([_sample()], [_record()])

    entity_types = [item["entity_type"] for item in register["entities"]]
    assert entity_types.count("team") == 2
    assert entity_types.count("competition") == 1
    assert entity_types.count("country") == 1
    assert entity_types.count("fixture") == 1
    assert all(item["canonical_id"] for item in register["entities"])
    assert all(item["evidence_refs"] for item in register["entities"])

    season_items = [
        item for item in queue["items"]
        if item["entity_type"] == "competition_season"
    ]
    assert len(season_items) == 1
    assert season_items[0]["resolution_status"] == "missing_season_metadata"
    assert summary["provider_requests_attempted"] == 0


def test_documented_alias_is_resolved_with_evidence_not_fuzzy_matching():
    register, queue, _ = _build(
        [_sample()],
        [_record(home=("alias_only", "Home Football Club"))],
    )

    home = next(
        item for item in register["entities"]
        if item["entity_type"] == "team" and item["source_native_id"] == "1"
    )
    fixture = next(item for item in register["entities"] if item["entity_type"] == "fixture")
    assert home["resolution_status"] == "alias_resolved"
    assert home["canonical_name"] == "Home Football Club"
    assert home["evidence_refs"][0]["url"] == "https://example.org/fixture"
    assert fixture["resolution_status"] == "evidence_supported"
    assert not any(
        item["entity_type"] == "team" and item["source_native_id"] == "1"
        for item in queue["items"]
    )


def test_conflicting_names_for_same_native_team_id_are_held_as_ambiguous():
    first = _sample("100")
    second = _sample("101")
    register, queue, _ = _build(
        [first, second],
        [
            _record("100", home=("match", "Home FC")),
            _record("101", home=("alias_only", "Home United")),
        ],
    )

    held = next(
        item for item in queue["items"]
        if item["entity_type"] == "team" and item["source_native_id"] == "1"
    )
    assert held["resolution_status"] == "ambiguous"
    assert held["canonical_id"] is None
    assert len(held["original_observations"]) == 2
    assert not any(
        item["entity_type"] == "team" and item["source_native_id"] == "1"
        for item in register["entities"]
    )


def test_uncertain_kickoff_holds_fixture_identity():
    register, queue, _ = _build(
        [_sample()],
        [_record(kickoff=("uncertain", None))],
    )

    assert not any(item["entity_type"] == "fixture" for item in register["entities"])
    fixture = next(item for item in queue["items"] if item["entity_type"] == "fixture")
    assert fixture["resolution_status"] == "held_uncertain"
    assert fixture["canonical_id"] is None


def test_iso_country_code_resolves_name_variants_and_retains_aliases():
    first = _sample("100")
    second = _sample("101")
    first["country_alpha2"] = "BA"
    first["country_name"] = "Bosnia & Herzegovina"
    second["country_alpha2"] = "BA"
    second["country_name"] = "Bosnia and Herzegovina"
    records = [
        _record("100", country=("match", "Bosnia & Herzegovina")),
        _record("101", country=("match", "Bosnia and Herzegovina")),
    ]

    register, queue, summary = _build([first, second], records)
    country = next(
        item for item in register["entities"]
        if item["entity_type"] == "country"
    )
    assert country["source_native_id"] == "BA"
    assert country["canonical_id"] == "country:BA"
    assert country["resolution_status"] == "evidence_supported"
    assert set(country["alias_names"]) >= {
        "Bosnia & Herzegovina",
        "Bosnia and Herzegovina",
    }
    assert summary["register_counts_by_entity_type"]["country"] == 1
    assert not any(item["entity_type"] == "country" for item in queue["items"])


def test_england_code_maps_to_gb_eng_with_official_evidence():
    sample = _sample()
    sample["country_alpha2"] = "EN"
    sample["country_name"] = "England"
    register, queue, _ = _build(
        [sample],
        [_record(country=("match", "England"))],
    )

    country = next(
        item for item in register["entities"]
        if item["entity_type"] == "country"
    )
    assert country["source_native_id"] == "EN"
    assert country["canonical_id"] == "country:GB-ENG"
    assert country["resolution_status"] == "evidence_supported"
    assert country["evidence_refs"]
    home_team = next(
        item for item in register["entities"]
        if item["entity_type"] == "team" and item["source_native_id"] == "1"
    )
    assert home_team["canonical_country_scope"] == "GB-ENG"
    assert not any(item["entity_type"] == "country" for item in queue["items"])


def test_england_code_without_evidence_remains_unverified():
    sample = _sample()
    sample["country_alpha2"] = "EN"
    sample["country_name"] = "England"
    register, queue, _ = _build(
        [sample],
        [_record(country=("not_checked", None))],
    )

    assert not any(item["entity_type"] == "country" for item in register["entities"])
    country = next(item for item in queue["items"] if item["entity_type"] == "country")
    assert country["resolution_status"] == "unverified"
    assert country["canonical_id"] is None


def test_fixture_queue_includes_field_level_outcomes():
    register, queue, _ = _build(
        [_sample()],
        [_record(kickoff=("uncertain", None))],
    )
    fixture = next(item for item in queue["items"] if item["entity_type"] == "fixture")
    assert fixture["kickoff_verification_outcome"] == "uncertain"
    assert fixture["identity_field_outcomes"] == {
        "home_team": "match",
        "away_team": "match",
        "competition": "match",
        "country": "match",
    }


def test_original_fixture_observation_is_preserved_and_hashed():
    sample = _sample()
    _, queue, _ = _build([sample], [_record()])
    season = next(item for item in queue["items"] if item["entity_type"] == "competition_season")
    expected = hashlib.sha256(
        json.dumps(
            [sample], ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    assert season["original_observation_sha256"] == expected
    assert season["original_observations"] == [sample]


def test_record_ids_must_cover_exact_manifest_sample():
    with pytest.raises(ValueError, match="exact manifest sample"):
        _build([_sample()], [])


def test_unicode_names_are_preserved_in_normalization():
    assert normalize_identity_name("Лудогорец 1945 II") == "лудогорец 1945 ii"
    assert normalize_identity_name("Bayern München") == "bayern munchen"
