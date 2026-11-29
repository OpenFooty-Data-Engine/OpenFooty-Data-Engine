from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from seed_identity_registry_snapshot import (  # noqa: E402
    build_registry,
    initialize_seed_map,
    validate_seed_map,
)

SCHEMA = json.loads((ROOT / "contracts" / "identity-registry.v1.schema.json").read_text())
NOW = "2026-11-29T03:17:30Z"


def report(count: int = 156):
    candidates = []
    for i in range(count):
        candidates.append({
            "legacy_team_id": f"openfootball:team:{i:020x}",
            "team_name_exact": f"Test Club {i}",
            "source_country_exact": "England",
            "source_id": "openfootball_football_json",
            "source_url": "https://example.invalid/league.json",
            "retrieved_at_utc": NOW,
            "parser_version": "2",
            "source_record_id": "",
            "source_record_hash": f"{i:064x}",
            "fixture_contexts_observed": [{
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
            }],
            "fixture_appearances": 38,
        })
    return {
        "decision": "offline_seed_candidate_report_only",
        "source_snapshot": {
            "artifact_id": 123,
            "artifact_sha256": "a" * 64,
            "run_id": "456",
            "manifest_file_hashes": {"teams.csv": "b" * 64},
        },
        "summary": {
            "seed_candidate_rows": count,
            "registry_writes_performed": 0,
        },
        "quality_checks": {
            key: True for key in (
                "team_ids_match_openfootball_legacy_pattern",
                "team_record_hashes_are_sha256",
                "team_ids_unique",
                "fixture_ids_unique",
                "all_fixture_team_references_resolve",
                "no_fixture_has_same_home_and_away_team",
                "every_team_has_one_fixture_context",
            )
        },
        "seed_candidates": candidates,
    }


def test_seeded_registry_passes_schema_and_relational_validation():
    source = report()
    allocation = initialize_seed_map(source)
    snapshot = build_registry(source, allocation, "2026-11-29T12:23:00Z")
    Draft202012Validator(SCHEMA, format_checker=FormatChecker()).validate(snapshot)
    assert len(snapshot["canonical_teams"]) == 156
    assert len(snapshot["source_links"]) == 156
    assert len(snapshot["team_competition_memberships"]) == 156
    assert snapshot["alias_evidence"] == []
    assert all(x["identity_status"] == "source_seeded_unreviewed" for x in snapshot["canonical_teams"])
    assert all(x["link_status"] == "candidate" for x in snapshot["source_links"])
    assert all(x["membership_status"] == "candidate" for x in snapshot["team_competition_memberships"])


def test_rebuild_reuses_persisted_uuid_allocations_exactly():
    source = report()
    allocation = initialize_seed_map(source)
    first = build_registry(source, allocation, "2026-11-29T12:23:00Z")
    second = build_registry(source, copy.deepcopy(allocation), "2026-11-29T12:23:00Z")
    assert first == second


def test_seed_map_rejects_changed_source_row_hash():
    source = report()
    allocation = initialize_seed_map(source)
    source["seed_candidates"][0]["source_record_hash"] = "f" * 64
    with pytest.raises(ValueError, match="source record hash changed"):
        validate_seed_map(source, allocation)


def test_seed_map_rejects_missing_or_extra_identity_keys():
    source = report()
    allocation = initialize_seed_map(source)
    allocation["records"].pop(next(iter(allocation["records"])))
    with pytest.raises(ValueError, match="keys do not exactly match"):
        validate_seed_map(source, allocation)


def test_seed_map_refuses_duplicate_uuid_allocations():
    source = report()
    allocation = initialize_seed_map(source)
    first = next(iter(allocation["records"].values()))
    second = list(allocation["records"].values())[1]
    second["canonical_team_id"] = first["canonical_team_id"]
    with pytest.raises(ValueError, match="duplicate UUID"):
        validate_seed_map(source, allocation)


def test_ambiguous_fixture_context_fails_closed():
    source = report()
    allocation = initialize_seed_map(source)
    source["seed_candidates"][0]["fixture_contexts_observed"].append({
        "competition_id": "eng-championship",
        "season_id": "eng-championship:2026-27",
    })
    with pytest.raises(ValueError, match="ambiguous fixture context held"):
        build_registry(source, allocation, "2026-11-29T12:23:00Z")


def test_seed_map_is_bound_to_exact_retained_artifact():
    source = report()
    allocation = initialize_seed_map(source)
    source["source_snapshot"]["artifact_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="source_snapshot_sha256"):
        validate_seed_map(source, allocation)
