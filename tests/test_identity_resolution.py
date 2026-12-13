from __future__ import annotations

import hashlib
import json

import pytest

from openfooty.fixture_verification import validate_records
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


def _build_validated(samples: list[dict], records: list[dict]):
    normalized_samples = [
        {**sample, "design_weight": sample.get("design_weight", 1.0)}
        for sample in samples
    ]
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "sample": normalized_samples,
    }
    validated = validate_records(manifest, records)
    normalized_records = [validated[str(record["event_id"])] for record in records]
    return build_identity_resolution_outputs(
        manifest,
        normalized_records,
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


def test_field_level_upstream_lineage_is_preserved_in_identity_evidence_refs():
    record = _record()
    record["field_results"]["kickoff_utc"]["evidence"][0].update({
        "upstream_family_id": "lfp-official",
        "upstream_lineage_status": "documented_shared_upstream",
        "upstream_lineage_basis_url": "https://www.lfp.fr/article/official-notice",
    })
    register, _, _ = _build([_sample()], [record])
    fixture = next(item for item in register["entities"] if item["entity_type"] == "fixture")
    evidence = next(
        item for item in fixture["evidence_refs"]
        if item.get("upstream_family_id") == "lfp-official"
    )
    assert evidence["upstream_lineage_status"] == "documented_shared_upstream"
    assert evidence["upstream_lineage_basis_url"].startswith("https://")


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


def test_nonstandard_england_code_is_held_for_explicit_crosswalk():
    sample = _sample()
    sample["country_alpha2"] = "EN"
    sample["country_name"] = "England"
    register, queue, _ = _build(
        [sample],
        [_record(country=("match", "England"))],
    )

    assert not any(item["entity_type"] == "country" for item in register["entities"])
    country = next(item for item in queue["items"] if item["entity_type"] == "country")
    assert country["source_native_id"] == "EN"
    assert country["resolution_status"] == "alias_review"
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


def _explicit_alias_evidence(
    value: str,
    sample: dict,
    *,
    canonical_name: str,
    alias_names: list[str],
    relationship: str = "documented_alias",
    context_status: str = "same_event",
) -> dict:
    evidence = _evidence(value)
    evidence["event_context"] = {
        "competition": sample["unique_tournament_name"],
        "home_team": sample["home_team_name"],
        "away_team": sample["away_team_name"],
        "kickoff_utc": sample["kickoff_utc"],
        "note": "Official source confirms the same fixture for identity-resolution testing.",
    }
    if context_status != "same_event":
        evidence["event_context"].pop("kickoff_utc")
    evidence["identity_resolution"] = {
        "relationship": relationship,
        "canonical_name": canonical_name,
        "alias_names": alias_names,
        "basis": "Official same-event evidence documents this exact name relationship.",
        "basis_url": "https://example.org/official-identity-notice",
    }
    return evidence


def test_explicit_sponsor_alias_resolves_competition_with_same_event_evidence():
    sample = _sample()
    sample["unique_tournament_name"] = "Vtora Liga"
    record = _record(competition=("alias_only", "Mr Bit Vtora Liga"))
    aliases = ["Mr Bit Vtora Liga", "Втора лига"]
    record["field_results"]["competition"]["evidence"] = [
        _explicit_alias_evidence(
            "Mr Bit Vtora Liga",
            sample,
            canonical_name="Vtora Liga",
            alias_names=aliases,
            relationship="sponsor_alias",
        ),
        _explicit_alias_evidence(
            "Втора лига",
            sample,
            canonical_name="Vtora Liga",
            alias_names=aliases,
            relationship="sponsor_alias",
        ),
    ]

    register, queue, _ = _build_validated([sample], [record])
    competition = next(
        item for item in register["entities"]
        if item["entity_type"] == "competition"
    )
    fixture = next(
        item for item in register["entities"]
        if item["entity_type"] == "fixture"
    )
    assert competition["resolution_status"] == "alias_resolved"
    assert competition["canonical_name"] == "Vtora Liga"
    assert set(competition["alias_names"]) >= set(aliases)
    assert competition["evidence_refs"][0]["identity_resolution"]["relationship"] == "sponsor_alias"
    assert fixture["resolution_status"] == "evidence_supported"
    assert not any(
        item["entity_type"] == "competition" for item in queue["items"]
    )


def test_explicit_alias_mapping_does_not_hide_undeclared_conflicting_name():
    first = _sample("100")
    second = _sample("101")
    first["unique_tournament_name"] = "Vtora Liga"
    second["unique_tournament_name"] = "Vtora Liga"
    first_record = _record("100", competition=("alias_only", "Mr Bit Vtora Liga"))
    second_record = _record("101", competition=("alias_only", "Vtora Liga 2"))
    claim_aliases = ["Mr Bit Vtora Liga"]
    first_record["field_results"]["competition"]["evidence"] = [
        _explicit_alias_evidence(
            "Mr Bit Vtora Liga",
            first,
            canonical_name="Vtora Liga",
            alias_names=claim_aliases,
            relationship="sponsor_alias",
        )
    ]
    second_record["field_results"]["competition"]["evidence"] = [
        _explicit_alias_evidence(
            "Vtora Liga 2",
            second,
            canonical_name="Vtora Liga",
            alias_names=claim_aliases,
            relationship="sponsor_alias",
        )
    ]

    register, queue, _ = _build_validated([first, second], [first_record, second_record])
    held = next(
        item for item in queue["items"]
        if item["entity_type"] == "competition"
    )
    assert held["resolution_status"] == "ambiguous"
    assert held["canonical_id"] is None
    assert not any(item["entity_type"] == "competition" for item in register["entities"])


def test_explicit_alias_mapping_is_rejected_without_same_event_context():
    sample = _sample()
    record = _record(competition=("alias_only", "Premier League sponsor"))
    record["field_results"]["competition"]["evidence"] = [
        _explicit_alias_evidence(
            "Premier League sponsor",
            sample,
            canonical_name="Premier League",
            alias_names=["Premier League sponsor"],
            relationship="sponsor_alias",
            context_status="insufficient_context",
        )
    ]

    with pytest.raises(ValueError, match="alias_only outcome is not allowed for event context insufficient_context"):
        _build_validated([sample], [record])


def _probe_state(tournament_id: str = "10") -> dict:
    return {
        "schema_version": 1,
        "source_id": "sportsapipro",
        "source_run_id": "44799888244",
        "frame_sha256": "a" * 64,
        "lineage_verified": True,
        "resolved_season_tournament_ids": [tournament_id],
        "season_metadata_by_tournament_id": {
            tournament_id: {
                "season_id": 2026,
                "season_name": "2026/27",
                "season_year": "2026",
                "tournament_id": tournament_id,
                "unique_tournament_id": 100,
                "event_id": "100",
                "retrieved_at_utc": "2026-11-21T11:45:00Z",
            }
        },
    }


def test_same_provider_probe_metadata_is_attached_without_canonical_resolution():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    register, queue, summary = build_identity_resolution_outputs(
        manifest,
        [_record()],
        probe_state=_probe_state(),
        generated_at_utc="2026-11-21T12:00:00Z",
    )

    season = next(
        item for item in queue["items"]
        if item["entity_type"] == "competition_season"
    )
    assert season["resolution_status"] == "source_metadata_observed_unmapped"
    assert season["canonical_id"] is None
    assert season["canonical_mapping_status"] == "unresolved"
    assert season["source_metadata"] == {
        "provenance_class": "same_provider_metadata",
        "source_id": "sportsapipro",
        "source_native_tournament_id": "10",
        "source_native_season_id": "2026",
        "season_name": "2026/27",
        "season_year": "2026",
        "unique_tournament_id": 100,
        "event_id": "100",
        "retrieved_at_utc": "2026-11-21T11:45:00Z",
    }
    assert not any(
        item["entity_type"] == "competition_season"
        for item in register["entities"]
    )
    assert summary["source_metadata_observed_competition_season_count"] == 1
    assert summary["provider_requests_attempted"] == 0
    assert queue["provider_requests_attempted"] == 0


def test_probe_metadata_from_wrong_source_is_rejected():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    state = _probe_state()
    state["source_id"] = "another-provider"

    with pytest.raises(ValueError, match="accepted only for source_id sportsapipro"):
        build_identity_resolution_outputs(manifest, [_record()], probe_state=state)


def test_probe_metadata_tournament_key_mismatch_is_rejected():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    state = _probe_state()
    state["season_metadata_by_tournament_id"]["10"]["tournament_id"] = "999"

    with pytest.raises(ValueError, match="does not match mapping key 10"):
        build_identity_resolution_outputs(manifest, [_record()], probe_state=state)


def test_probe_metadata_for_unknown_tournament_is_reported_not_joined():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    state = _probe_state("999")
    _, queue, summary = build_identity_resolution_outputs(
        manifest, [_record()], probe_state=state
    )

    season = next(
        item for item in queue["items"]
        if item["entity_type"] == "competition_season"
    )
    assert season["resolution_status"] == "missing_season_metadata"
    assert season["canonical_id"] is None
    assert summary["unmatched_probe_season_metadata"] == [
        {"tournament_id": "999", "season_id": 2026, "event_id": "100"}
    ]


def test_probe_metadata_rejects_source_run_mismatch():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    state = _probe_state()
    state["source_run_id"] = "different-run"

    with pytest.raises(ValueError, match="source_run_id does not match target manifest"):
        build_identity_resolution_outputs(manifest, [_record()], probe_state=state)


def test_probe_metadata_rejects_frame_mismatch():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    state = _probe_state()
    state["frame_sha256"] = "b" * 64

    with pytest.raises(ValueError, match="frame_sha256 does not match target manifest"):
        build_identity_resolution_outputs(manifest, [_record()], probe_state=state)


def test_probe_metadata_requires_verified_lineage():
    manifest = {
        "source_id": "sportsapipro",
        "frame_sha256": "a" * 64,
        "source_run_id": "44799888244",
        "sample": [_sample()],
    }
    state = _probe_state()
    state.pop("lineage_verified")

    with pytest.raises(ValueError, match="sample lineage has not been verified"):
        build_identity_resolution_outputs(manifest, [_record()], probe_state=state)


def _external_season_evidence() -> dict:
    return {
        "schema_version": 1,
        "evidence": [{
            "source_native_tournament_id": "10",
            "source_native_competition_id": "100",
            "source_native_tournament_name": "Premier League 2026/27",
            "source_native_competition_name": "Premier League",
            "canonical_competition_name": "Premier League",
            "competition_relationship": "exact_name",
            "country_alpha2": "GB",
            "season_label": "2026/27",
            "publisher_name": "Premier League",
            "publisher_type": "league",
            "source_family_id": "official:premierleague.com",
            "source_url": "https://www.premierleague.com/season/2026-27",
            "retrieved_at_utc": "2026-11-21T10:00:00Z",
            "official_source_verified": True,
            "review_status": "accepted",
            "reviewer": "human-review",
            "reviewed_at_utc": "2026-11-21T10:30:00Z",
            "evidence_note": "Official competition page explicitly identifies the 2026/27 season.",
        }],
    }


def test_external_official_season_evidence_resolves_only_with_canonical_competition():
    sample = _sample()
    sample["country_alpha2"] = "EN"
    packet = _external_season_evidence()
    packet["evidence"][0]["country_alpha2"] = "EN"
    register, queue, summary = build_identity_resolution_outputs(
        {
            "source_id": "sportsapipro",
            "frame_sha256": "a" * 64,
            "sample": [sample],
        },
        [_record()],
        generated_at_utc="2026-11-21T11:00:00Z",
        external_season_evidence=packet,
    )

    season = next(
        item for item in register["entities"]
        if item["entity_type"] == "competition_season"
    )
    competition = next(
        item for item in register["entities"]
        if item["entity_type"] == "competition" and item["source_native_id"] == "100"
    )
    assert competition["resolution_status"] == "evidence_supported"
    assert competition["canonical_name"] == "Premier League"
    assert season["resolution_status"] == "evidence_supported"
    assert season["canonical_name"] == "2026/27"
    assert season["canonical_id"].startswith("competition_season:")
    assert season["evidence_refs"][0]["independence_status"] == "unknown"
    assert season["source_metadata"]["provenance_class"] == "external_official_competition_season"
    assert not any(
        item["entity_type"] == "competition_season"
        for item in queue["items"]
    )
    assert summary["external_season_evidence_accepted_count"] == 1
    assert summary["provider_requests_attempted"] == 0


def test_external_season_evidence_cannot_be_joined_to_a_different_tournament():
    packet = _external_season_evidence()
    packet["evidence"][0]["source_native_tournament_id"] = "999"

    with pytest.raises(ValueError, match="outside the frozen sample"):
        build_identity_resolution_outputs(
            {
                "source_id": "sportsapipro",
                "frame_sha256": "a" * 64,
                "sample": [_sample()],
            },
            [_record()],
            external_season_evidence=packet,
        )


def test_external_season_evidence_does_not_override_competition_conflict():
    sample = _sample()
    sample["country_alpha2"] = "EN"
    packet = _external_season_evidence()
    packet["evidence"][0]["country_alpha2"] = "EN"
    register, queue, _ = build_identity_resolution_outputs(
        {
            "source_id": "sportsapipro",
            "frame_sha256": "a" * 64,
            "sample": [sample],
        },
        [_record(competition=("mismatch", "Different Competition"))],
        external_season_evidence=packet,
    )

    assert not any(
        item["entity_type"] == "competition" and item["source_native_id"] == "100"
        for item in register["entities"]
    )
    season = next(
        item for item in queue["items"]
        if item["entity_type"] == "competition_season"
    )
    assert season["resolution_status"] == "source_metadata_observed_unmapped"
    competition = next(
        item for item in queue["items"]
        if item["entity_type"] == "competition" and item["source_native_id"] == "100"
    )
    assert competition["resolution_status"] == "held_conflict"
