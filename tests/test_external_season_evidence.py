from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfooty.external_season_evidence import (
    canonical_competition_season_id,
    validate_external_season_evidence,
)


def _record() -> dict:
    return {
        "source_native_tournament_id": "105646",
        "source_native_competition_id": "501",
        "source_native_tournament_name": "Isthmian League South East Division 2026/27",
        "source_native_competition_name": "Isthmian League South East Division",
        "canonical_competition_name": "Isthmian South East",
        "competition_relationship": "documented_alias",
        "competition_alias_basis": "The official 2026/27 allocation page uses the short competition label Isthmian South East.",
        "country_alpha2": "EN",
        "season_label": "2026/27",
        "publisher_name": "Isthmian Football League",
        "publisher_type": "league",
        "source_family_id": "official:isthmian.co.uk",
        "source_url": "https://www.isthmian.co.uk/season-2026-27",
        "retrieved_at_utc": "2026-11-21T10:00:00Z",
        "official_source_verified": True,
        "review_status": "accepted",
        "reviewer": "human-review",
        "reviewed_at_utc": "2026-11-21T10:30:00Z",
        "evidence_note": "Official league page explicitly identifies the 2026/27 season and South East Division.",
    }


def _scope() -> dict:
    return {
        "105646": {
            "country_alpha2": "EN",
            "competition_native_id": "501",
            "tournament_names": ["Isthmian League South East Division 2026/27"],
            "competition_names": ["Isthmian League South East Division"],
        }
    }


def test_accepts_reviewed_official_evidence_for_exact_frozen_tournament():
    packet = {"schema_version": 1, "evidence": [_record()]}
    accepted, digest = validate_external_season_evidence(
        packet, sample_tournaments=_scope()
    )

    assert list(accepted) == ["105646"]
    assert accepted["105646"]["season_label"] == "2026/27"
    assert accepted["105646"]["canonical_competition_name"] == "Isthmian South East"
    assert accepted["105646"]["competition_relationship"] == "documented_alias"
    assert accepted["105646"]["independence_status"] == "unknown"
    assert len(digest) == 64


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("country_alpha2", "TR", "country does not match"),
        ("source_native_competition_id", "999", "competition does not match"),
        ("source_native_tournament_name", "Isthmian Premier Division", "tournament name does not exactly match"),
        ("source_native_competition_name", "Isthmian Premier Division", "competition name does not exactly match"),
        ("source_native_tournament_id", "999999", "outside the frozen sample"),
        ("official_source_verified", False, "explicitly reviewed as official"),
        ("review_status", "pending", "Only manually accepted"),
        ("source_url", "http://example.org/season", "HTTPS URL"),
        ("retrieved_at_utc", "2026-11-21T10:00:00", "must include a timezone"),
    ],
)
def test_rejects_scope_or_provenance_failures(field, value, message):
    record = _record()
    record[field] = value
    with pytest.raises(ValueError, match=message):
        validate_external_season_evidence(
            {"schema_version": 1, "evidence": [record]},
            sample_tournaments=_scope(),
        )


def test_rejects_duplicate_records_for_same_provider_tournament():
    with pytest.raises(ValueError, match="Duplicate external season evidence"):
        validate_external_season_evidence(
            {"schema_version": 1, "evidence": [_record(), _record()]},
            sample_tournaments=_scope(),
        )


def test_canonical_season_id_is_stable_and_competition_scoped():
    first = canonical_competition_season_id("competition:abc", "2026/27")
    assert first == canonical_competition_season_id("competition:abc", "2026/27")
    assert first != canonical_competition_season_id("competition:def", "2026/27")
    assert first.startswith("competition_season:")


def test_exact_competition_name_relationship_requires_identical_names():
    record = _record()
    record["competition_relationship"] = "exact_name"
    record["canonical_competition_name"] = "Different Official Label"
    record.pop("competition_alias_basis")
    with pytest.raises(ValueError, match="identical names"):
        validate_external_season_evidence(
            {"schema_version": 1, "evidence": [record]},
            sample_tournaments=_scope(),
        )


def test_documented_competition_alias_requires_written_basis():
    record = _record()
    record.pop("competition_alias_basis")
    with pytest.raises(ValueError, match="requires competition_alias_basis"):
        validate_external_season_evidence(
            {"schema_version": 1, "evidence": [record]},
            sample_tournaments=_scope(),
        )


def test_conflicting_canonical_competition_references_are_rejected():
    first = _record()
    second = _record()
    second["source_native_tournament_id"] = "105647"
    second["source_native_tournament_name"] = "Isthmian League South East Division 2026/27"
    second["canonical_competition_name"] = "Different Competition"
    second["competition_alias_basis"] = "Contradictory official mapping."
    scope = _scope()
    scope["105647"] = dict(scope["105646"])
    with pytest.raises(ValueError, match="Conflicting canonical competition references"):
        validate_external_season_evidence(
            {"schema_version": 1, "evidence": [first, second]},
            sample_tournaments=scope,
        )


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_committed_official_season_packet_matches_replicated_sample_scope():
    packet_path = REPO_ROOT / "data" / "public_evidence" / "external_competition_season_evidence.json"
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    sample_scope = {
        "179025": {
            "country_alpha2": "TR",
            "competition_native_id": "33726",
            "tournament_names": ["U17 Gelişim Ligi, 2. Grup"],
            "competition_names": ["U17 Gelişim Ligi"],
        },
        "105646": {
            "country_alpha2": "EN",
            "competition_native_id": "19126",
            "tournament_names": ["Isthmian League, South East Division"],
            "competition_names": ["Isthmian League, South East Division"],
        },
        "21602": {
            "country_alpha2": "DE",
            "competition_native_id": "1089",
            "tournament_names": ["Bayernliga North"],
            "competition_names": ["Bayernliga Nord"],
        },
        "17654": {
            "country_alpha2": "KE",
            "competition_native_id": "1644",
            "tournament_names": ["Premier League"],
            "competition_names": ["FKF Kenyan Premier League"],
        },
        "1060": {
            "country_alpha2": "CH",
            "competition_native_id": "215",
            "tournament_names": ["Swiss Super League"],
            "competition_names": ["Swiss Super League"],
        },
        "54": {
            "country_alpha2": "SX",
            "competition_native_id": "36",
            "tournament_names": ["Scottish Premiership"],
            "competition_names": ["Scottish Premiership"],
        },
        "5": {
            "country_alpha2": "NO",
            "competition_native_id": "20",
            "tournament_names": ["Eliteserien"],
            "competition_names": ["Eliteserien"],
        },
        "24": {
            "country_alpha2": "SE",
            "competition_native_id": "40",
            "tournament_names": ["Allsvenskan"],
            "competition_names": ["Allsvenskan"],
        },
        "219": {
            "country_alpha2": "RO",
            "competition_native_id": "152",
            "tournament_names": ["Superliga"],
            "competition_names": ["SuperLiga României"],
        },
        "207": {
            "country_alpha2": "PT",
            "competition_native_id": "336",
            "tournament_names": ["Taça de Portugal"],
            "competition_names": ["Taça de Portugal"],
        },
        "1107": {
            "country_alpha2": "RS",
            "competition_native_id": "210",
            "tournament_names": ["Mozzart Bet Superliga"],
            "competition_names": ["Mozzart Bet Superliga"],
        },
        "883": {
            "country_alpha2": "NX",
            "competition_native_id": "200",
            "tournament_names": ["Premiership"],
            "competition_names": ["NIFL Premiership"],
        },
        "9949": {
            "country_alpha2": "GH",
            "competition_native_id": "1191",
            "tournament_names": ["Premier League"],
            "competition_names": ["Ghana Premier League"],
        },
        "11259": {
            "country_alpha2": "ME",
            "competition_native_id": "717",
            "tournament_names": ["2. CFL"],
            "competition_names": ["Meridianbet 2. CFL"],
        },
        "46601": {
            "country_alpha2": "GE",
            "competition_native_id": "726",
            "tournament_names": ["Erovnuli Liga 2"],
            "competition_names": ["Erovnuli Liga 2"],
        },
        "38566": {
            "country_alpha2": "IN",
            "competition_native_id": "1900",
            "tournament_names": ["Super League"],
            "competition_names": ["Indian Super League"],
        },
        "17034": {
            "country_alpha2": "HN",
            "competition_native_id": "11613",
            "tournament_names": ["Liga Nacional, Apertura"],
            "competition_names": ["Liga Hondubet, Apertura"],
        },
        "4429": {
            "country_alpha2": "UZ",
            "competition_native_id": "772",
            "tournament_names": ["Super League"],
            "competition_names": ["Uzbekistan Super League"],
        },
        "193725": {
            "country_alpha2": "MY",
            "competition_native_id": "36439",
            "tournament_names": ["Liga A2, Zone Two"],
            "competition_names": ["Liga A2"],
        },
    }

    accepted, digest = validate_external_season_evidence(
        packet, sample_tournaments=sample_scope
    )

    assert set(accepted) == set(sample_scope)
    assert len(digest) == 64
    expected_seasons = {
        "179025": "2026/27",
        "105646": "2026/27",
        "21602": "2026/27",
        "17654": "2026/27",
        "1060": "2026/27",
        "54": "2026/27",
        "5": "2026",
        "24": "2026",
        "219": "2026/27",
        "207": "2026/27",
        "1107": "2026/27",
        "883": "2026/27",
        "9949": "2026/27",
        "11259": "2026/27",
        "46601": "2026",
        "38566": "2026/27",
        "17034": "Apertura 2026",
        "4429": "2026",
        "193725": "2026/27",
    }
    assert {
        tournament_id: item["season_label"]
        for tournament_id, item in accepted.items()
    } == expected_seasons
    assert all(item["independence_status"] == "unknown" for item in accepted.values())


def test_committed_packet_is_rejected_outside_its_frozen_sample_scope():
    packet_path = REPO_ROOT / "data" / "public_evidence" / "external_competition_season_evidence.json"
    packet = json.loads(packet_path.read_text(encoding="utf-8"))

    with pytest.raises(ValueError, match="outside the frozen sample"):
        validate_external_season_evidence(packet, sample_tournaments={})
