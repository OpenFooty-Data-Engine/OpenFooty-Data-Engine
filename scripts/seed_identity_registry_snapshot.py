"""Create an offline, unreviewed identity-registry seed from retained OpenFootball evidence.

UUIDs are generated once with UUIDv4 and persisted in a seed map. Rebuilds must
reuse that map; this script never derives canonical IDs from source identifiers.
No provider calls or production database writes are performed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from openfooty.identity_registry import validate_identity_registry_snapshot

SEED_MAP_VERSION = "openfooty-identity-seed-map-v1"
CREATED_BY = "offline-openfootball-seed-v1"


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def _uuid4() -> str:
    return str(uuid4())


def initialize_seed_map(report: dict[str, Any]) -> dict[str, Any]:
    """Mint a one-time UUIDv4 allocation for each exact source row."""
    candidates = report.get("seed_candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("report must contain non-empty seed_candidates")
    records: dict[str, Any] = {}
    allocated: set[str] = set()
    for row in candidates:
        source_id = row["source_id"]
        legacy_id = row["legacy_team_id"]
        key = f"{source_id}|{legacy_id}"
        if key in records:
            raise ValueError(f"duplicate source seed key: {key}")
        ids = {}
        for field in ("canonical_team_id", "source_link_id", "membership_id", "created_event_id"):
            value = _uuid4()
            while value in allocated:
                value = _uuid4()
            parsed = UUID(value)
            if parsed.version != 4:
                raise ValueError("seed identifiers must be UUIDv4")
            allocated.add(value)
            ids[field] = value
        records[key] = {
            "source_id": source_id,
            "legacy_team_id": legacy_id,
            "source_record_hash": row["source_record_hash"],
            **ids,
        }
    if len(allocated) != len(candidates) * 4:
        raise ValueError("UUID allocation is not unique")
    source = report["source_snapshot"]
    return {
        "seed_map_version": SEED_MAP_VERSION,
        "source_snapshot_artifact_id": source["artifact_id"],
        "source_snapshot_sha256": source["artifact_sha256"],
        "source_run_id": source["run_id"],
        "mapping_policy": (
            "UUIDv4 values are generated once and persisted here; reruns must reuse "
            "these values. Never derive canonical IDs from names, countries, legacy IDs, "
            "provider IDs, or hashes."
        ),
        "records": records,
    }


def validate_seed_map(report: dict[str, Any], seed_map: dict[str, Any]) -> None:
    if seed_map.get("seed_map_version") != SEED_MAP_VERSION:
        raise ValueError("unsupported seed-map version")
    source = report["source_snapshot"]
    expected = {
        "source_snapshot_artifact_id": source["artifact_id"],
        "source_snapshot_sha256": source["artifact_sha256"],
        "source_run_id": source["run_id"],
    }
    for field, value in expected.items():
        if seed_map.get(field) != value:
            raise ValueError(f"seed map {field} does not match the retained source snapshot")
    candidates = report.get("seed_candidates")
    records = seed_map.get("records")
    if not isinstance(candidates, list) or not isinstance(records, dict):
        raise ValueError("report candidates and seed-map records must be valid collections")
    expected_keys = {f'{r["source_id"]}|{r["legacy_team_id"]}' for r in candidates}
    if len(expected_keys) != len(candidates):
        raise ValueError("duplicate source identity key in candidate report")
    if set(records) != expected_keys:
        raise ValueError("seed map keys do not exactly match candidate source rows")
    all_ids: list[str] = []
    for row in candidates:
        key = f'{row["source_id"]}|{row["legacy_team_id"]}'
        record = records[key]
        if record.get("source_id") != row["source_id"] or record.get("legacy_team_id") != row["legacy_team_id"]:
            raise ValueError(f"seed map identity mismatch for {key}")
        if record.get("source_record_hash") != row["source_record_hash"]:
            raise ValueError(f"source record hash changed for {key}")
        for field in ("canonical_team_id", "source_link_id", "membership_id", "created_event_id"):
            value = str(UUID(record[field]))
            if value != record[field] or UUID(value).version != 4:
                raise ValueError(f"{field} must be a canonical UUIDv4 for {key}")
            all_ids.append(value)
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("seed map contains duplicate UUID allocations")


def build_registry(
    report: dict[str, Any], seed_map: dict[str, Any], generated_at_utc: str
) -> dict[str, Any]:
    """Build a deterministic snapshot using only already-persisted UUID allocations."""
    if not generated_at_utc.endswith("Z"):
        raise ValueError("generated_at_utc must be UTC and end in Z")
    if report.get("decision") != "offline_seed_candidate_report_only":
        raise ValueError("candidate report decision is not eligible for source-only staging")
    summary = report.get("summary", {})
    if summary.get("seed_candidate_rows") != 156:
        raise ValueError("unexpected candidate count; explicit audit is required")
    if summary.get("registry_writes_performed") != 0:
        raise ValueError("candidate report must document zero registry writes")
    checks = report.get("quality_checks", {})
    required_checks = (
        "team_ids_match_openfootball_legacy_pattern",
        "team_record_hashes_are_sha256",
        "team_ids_unique",
        "fixture_ids_unique",
        "all_fixture_team_references_resolve",
        "no_fixture_has_same_home_and_away_team",
        "every_team_has_one_fixture_context",
    )
    if any(checks.get(name) is not True for name in required_checks):
        raise ValueError("candidate report does not pass all required source integrity checks")
    validate_seed_map(report, seed_map)
    source = report["source_snapshot"]
    snapshot = {
        "registry_version": "openfooty-team-identity-registry-v1",
        "generated_at_utc": generated_at_utc,
        "canonical_teams": [],
        "source_links": [],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }
    for row in report["seed_candidates"]:
        key = f'{row["source_id"]}|{row["legacy_team_id"]}'
        ids = seed_map["records"][key]
        contexts = row.get("fixture_contexts_observed", [])
        if len(contexts) != 1:
            raise ValueError(f"ambiguous fixture context held: {row['legacy_team_id']}")
        context = contexts[0]
        evidence = [
            f'artifact:{source["artifact_id"]}#teams.csv',
            f'sha256:teams.csv:{source["manifest_file_hashes"]["teams.csv"]}',
            f'source-row-sha256:{row["source_record_hash"]}',
            f'source-url:{row["source_url"]}',
        ]
        canonical_id = ids["canonical_team_id"]
        snapshot["canonical_teams"].append({
            "canonical_team_id": canonical_id,
            "canonical_name": row["team_name_exact"],
            "country_alpha2": None,
            "association_scope": None,
            "gender": "unknown",
            "age_group": "unknown",
            "team_scope": "unknown",
            "canonical_club_id": None,
            "identity_status": "source_seeded_unreviewed",
            "created_at_utc": row["retrieved_at_utc"],
            "created_by": CREATED_BY,
            "identity_evidence_refs": evidence,
            "reviewed_at_utc": None,
            "reviewer_id": None,
        })
        snapshot["source_links"].append({
            "link_id": ids["source_link_id"],
            "source_id": row["source_id"],
            "source_team_id": row["legacy_team_id"],
            "source_competition_id": context["competition_id"],
            "source_season_id": context["season_id"],
            "canonical_team_id": canonical_id,
            "observed_team_name": row["team_name_exact"],
            "link_status": "candidate",
            "decision_basis": (
                "Same retained OpenFootball source row only; candidate source crosswalk, "
                "not an independently corroborated identity decision."
            ),
            "evidence_refs": evidence,
            "created_at_utc": row["retrieved_at_utc"],
            "created_by": CREATED_BY,
            "reviewer_id": None,
            "decided_at_utc": None,
        })
        snapshot["team_competition_memberships"].append({
            "membership_id": ids["membership_id"],
            "canonical_team_id": canonical_id,
            "competition_id": context["competition_id"],
            "season_id": context["season_id"],
            "membership_status": "candidate",
            "source_id": row["source_id"],
            "evidence_refs": [
                f'artifact:{source["artifact_id"]}#fixtures.csv',
                f'fixture-participation:{context["competition_id"]}:{context["season_id"]}:{row["fixture_appearances"]}-appearances',
                f'source-row-sha256:{row["source_record_hash"]}',
            ],
            "created_at_utc": row["retrieved_at_utc"],
            "created_by": CREATED_BY,
            "reviewer_id": None,
            "decided_at_utc": None,
        })
        snapshot["identity_events"].append({
            "event_id": ids["created_event_id"],
            "entity_type": "team",
            "entity_id": canonical_id,
            "event_type": "created",
            "occurred_at_utc": row["retrieved_at_utc"],
            "actor_id": CREATED_BY,
            "reason": (
                "Source-seeded unreviewed candidate created from one retained OpenFootball "
                "team row; no cross-provider equivalence or official membership is asserted."
            ),
            "evidence_refs": evidence,
            "previous_status": None,
            "new_status": "source_seeded_unreviewed",
        })
    result = validate_identity_registry_snapshot(snapshot)
    if result["canonical_team_count"] != 156 or result["source_link_count"] != 156:
        raise ValueError("unexpected registry collection counts")
    if result["membership_count"] != 156 or result["identity_event_count"] != 156:
        raise ValueError("unexpected registry collection counts")
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    parser.add_argument("--seed-map", required=True)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--initialize-seed-map", action="store_true")
    args = parser.parse_args()
    report_path, map_path, snapshot_path = map(Path, (args.report, args.seed_map, args.snapshot))
    report = _json(report_path)
    if args.initialize_seed_map:
        if map_path.exists():
            raise ValueError("refusing to replace an existing persisted UUID seed map")
        seed_map = initialize_seed_map(report)
        map_path.parent.mkdir(parents=True, exist_ok=True)
        map_path.write_text(json.dumps(seed_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        if not map_path.is_file():
            raise ValueError("seed map is missing; initialize it explicitly before snapshot generation")
        seed_map = _json(map_path)
    snapshot = build_registry(report, seed_map, args.generated_at_utc)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "valid": True,
        "canonical_teams": len(snapshot["canonical_teams"]),
        "candidate_source_links": len(snapshot["source_links"]),
        "candidate_memberships": len(snapshot["team_competition_memberships"]),
        "aliases": len(snapshot["alias_evidence"]),
        "identity_events": len(snapshot["identity_events"]),
        "writes_performed": 0,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
