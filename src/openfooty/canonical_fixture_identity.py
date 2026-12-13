"""Read-only canonical fixture identity projection over retained v6 fixtures.

This module never promotes candidate team links, mints fixture IDs, mutates v6
rows, calls providers, or writes canonical datasets. Canonical fixture IDs are
accepted only from a separately persisted, evidence-reviewed fixture registry.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any
from uuid import UUID

from .identity_registry import (
    IDENTITY_REGISTRY_VERSION,
    validate_identity_registry_snapshot,
)

FIXTURE_IDENTITY_REGISTRY_VERSION = "openfooty-fixture-identity-registry-v1"
FIXTURE_PROJECTION_VERSION = "openfooty-canonical-fixture-projection-v1"


class FixtureIdentityError(ValueError):
    """Fixture identity inputs are structurally inconsistent."""


def _required_text(row: dict[str, Any], field: str, context: str) -> str:
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise FixtureIdentityError(f"{context}.{field} must be a non-empty string")
    return value.strip()


def _canonical_uuid(value: Any, context: str, field: str) -> str:
    if not isinstance(value, str):
        raise FixtureIdentityError(f"{context}.{field} must be a canonical UUID")
    try:
        parsed = str(UUID(value))
    except (ValueError, AttributeError) as error:
        raise FixtureIdentityError(f"{context}.{field} must be a canonical UUID") from error
    if parsed != value:
        raise FixtureIdentityError(f"{context}.{field} must use lowercase canonical UUID form")
    return value


def validate_fixture_identity_registry(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Validate reviewed fixture identity assignments without performing writes."""
    if not isinstance(snapshot, dict):
        raise FixtureIdentityError("fixture identity registry snapshot must be an object")
    if snapshot.get("registry_version") != FIXTURE_IDENTITY_REGISTRY_VERSION:
        raise FixtureIdentityError(
            f"registry_version must be {FIXTURE_IDENTITY_REGISTRY_VERSION!r}"
        )
    generated = _required_text(snapshot, "generated_at_utc", "snapshot")
    if not generated.endswith("Z"):
        raise FixtureIdentityError("generated_at_utc must be UTC and end in Z")
    records = snapshot.get("canonical_fixtures")
    if not isinstance(records, list):
        raise FixtureIdentityError("canonical_fixtures must be an array")

    fixture_ids: set[str] = set()
    source_keys: set[tuple[str, str]] = set()
    for index, row in enumerate(records):
        context = f"canonical_fixtures[{index}]"
        if not isinstance(row, dict):
            raise FixtureIdentityError(f"{context} must be an object")
        required = (
            "canonical_fixture_id", "source_id", "source_fixture_id",
            "source_record_hash", "competition_id", "season_id",
            "home_canonical_team_id", "away_canonical_team_id",
            "identity_status", "evidence_refs", "created_at_utc", "created_by",
            "reviewer_id", "reviewed_at_utc",
        )
        missing = [field for field in required if field not in row]
        if missing:
            raise FixtureIdentityError(f"{context} missing required fields: {', '.join(missing)}")
        fixture_id = _canonical_uuid(row["canonical_fixture_id"], context, "canonical_fixture_id")
        home_id = _canonical_uuid(row["home_canonical_team_id"], context, "home_canonical_team_id")
        away_id = _canonical_uuid(row["away_canonical_team_id"], context, "away_canonical_team_id")
        if home_id == away_id:
            raise FixtureIdentityError(f"{context} home and away canonical teams must differ")
        fixture_ids.add(fixture_id)
        source_keys.add((
            _required_text(row, "source_id", context),
            _required_text(row, "source_fixture_id", context),
        ))
        digest = _required_text(row, "source_record_hash", context)
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise FixtureIdentityError(f"{context}.source_record_hash must be lowercase SHA-256")
        _required_text(row, "competition_id", context)
        _required_text(row, "season_id", context)
        status = _required_text(row, "identity_status", context)
        if status not in {"evidence_reviewed", "disputed", "retired"}:
            raise FixtureIdentityError(f"{context}.identity_status is unsupported")
        evidence = row["evidence_refs"]
        if not isinstance(evidence, list) or not evidence or any(
            not isinstance(item, str) or not item.strip() for item in evidence
        ):
            raise FixtureIdentityError(f"{context}.evidence_refs requires non-empty evidence")
        if len(evidence) != len(set(evidence)):
            raise FixtureIdentityError(f"{context}.evidence_refs must not contain duplicates")
        _required_text(row, "created_at_utc", context)
        _required_text(row, "created_by", context)
        reviewer = _required_text(row, "reviewer_id", context)
        reviewed_at = _required_text(row, "reviewed_at_utc", context)
        if not reviewed_at.endswith("Z"):
            raise FixtureIdentityError(f"{context}.reviewed_at_utc must be UTC and end in Z")
        if not reviewer:
            raise FixtureIdentityError(f"{context}.reviewer_id is required")
    if len(source_keys) != len(records):
        raise FixtureIdentityError("duplicate source fixture identity key")
    if len(fixture_ids) != len(records):
        raise FixtureIdentityError("duplicate canonical_fixture_id")
    return {
        "valid": True,
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "canonical_fixture_count": len(records),
        "writes_performed": 0,
    }


def _approved_team_links(team_registry: dict[str, Any]) -> dict[tuple[str, str, str, str], list[str]]:
    validate_identity_registry_snapshot(team_registry)
    teams = {
        row["canonical_team_id"]: row
        for row in team_registry["canonical_teams"]
    }
    links: dict[tuple[str, str, str, str], list[str]] = defaultdict(list)
    for link in team_registry["source_links"]:
        team = teams.get(link.get("canonical_team_id"))
        if link.get("link_status") != "approved" or not team:
            continue
        if team.get("identity_status") != "evidence_reviewed":
            continue
        key = (
            str(link.get("source_id") or "").strip(),
            str(link.get("source_team_id") or "").strip(),
            str(link.get("source_competition_id") or "").strip(),
            str(link.get("source_season_id") or "").strip(),
        )
        links[key].append(link["canonical_team_id"])
    return links


def build_canonical_fixture_projection(
    fixtures: list[dict[str, Any]],
    *,
    team_registry: dict[str, Any],
    fixture_identity_registry: dict[str, Any],
    generated_at_utc: str,
) -> dict[str, Any]:
    """Project source fixtures without guessing identities or promoting candidates."""
    if not isinstance(generated_at_utc, str) or not generated_at_utc.endswith("Z"):
        raise FixtureIdentityError("generated_at_utc must be UTC and end in Z")
    validate_fixture_identity_registry(fixture_identity_registry)
    team_links = _approved_team_links(team_registry)
    fixture_records = {
        (row["source_id"], row["source_fixture_id"]): row
        for row in fixture_identity_registry["canonical_fixtures"]
    }
    output: list[dict[str, Any]] = []
    seen_source_fixtures: set[tuple[str, str]] = set()

    for index, fixture in enumerate(fixtures):
        context = f"fixtures[{index}]"
        source_id = _required_text(fixture, "source_id", context)
        source_fixture_id = _required_text(fixture, "fixture_id", context)
        competition_id = _required_text(fixture, "competition_id", context)
        season_id = _required_text(fixture, "season_id", context)
        source_hash = _required_text(fixture, "record_hash", context)
        if len(source_hash) != 64 or any(char not in "0123456789abcdef" for char in source_hash):
            raise FixtureIdentityError(f"{context}.record_hash must be lowercase SHA-256")
        home_source_id = _required_text(fixture, "home_team_id", context)
        away_source_id = _required_text(fixture, "away_team_id", context)
        if home_source_id == away_source_id:
            raise FixtureIdentityError(f"{context} home and away source team IDs must differ")
        source_key = (source_id, source_fixture_id)
        if source_key in seen_source_fixtures:
            raise FixtureIdentityError(f"duplicate source fixture row: {source_key}")
        seen_source_fixtures.add(source_key)

        def resolve(source_team_id: str) -> tuple[str | None, str]:
            key = (source_id, source_team_id, competition_id, season_id)
            matches = team_links.get(key, [])
            if len(matches) == 1:
                return matches[0], "resolved"
            if len(matches) > 1:
                return None, "ambiguous"
            return None, "unresolved_or_unreviewed"

        home_id, home_status = resolve(home_source_id)
        away_id, away_status = resolve(away_source_id)
        canonical_fixture_id = None
        identity_status = "identity_unresolved"
        blockers: list[str] = []
        if home_status != "resolved":
            blockers.append(f"home_team_identity_{home_status}")
        if away_status != "resolved":
            blockers.append(f"away_team_identity_{away_status}")

        registered = fixture_records.get(source_key)
        if home_id and away_id:
            if registered is None:
                identity_status = "fixture_identity_unassigned"
                blockers.append("reviewed_canonical_fixture_identity_missing")
            else:
                expected = {
                    "source_record_hash": source_hash,
                    "competition_id": competition_id,
                    "season_id": season_id,
                    "home_canonical_team_id": home_id,
                    "away_canonical_team_id": away_id,
                }
                mismatches = [
                    field for field, value in expected.items()
                    if registered.get(field) != value
                ]
                if mismatches:
                    identity_status = "identity_conflict"
                    blockers.extend(f"fixture_identity_{field}_mismatch" for field in mismatches)
                elif registered["identity_status"] != "evidence_reviewed":
                    identity_status = registered["identity_status"]
                    blockers.append(f"fixture_identity_{identity_status}")
                else:
                    canonical_fixture_id = registered["canonical_fixture_id"]
                    identity_status = "evidence_reviewed"
        output.append({
            "canonical_fixture_id": canonical_fixture_id,
            "source_id": source_id,
            "source_fixture_id": source_fixture_id,
            "source_record_hash": source_hash,
            "competition_id": competition_id,
            "season_id": season_id,
            "source_home_team_id": home_source_id,
            "source_away_team_id": away_source_id,
            "canonical_home_team_id": home_id,
            "canonical_away_team_id": away_id,
            "home_identity_status": home_status,
            "away_identity_status": away_status,
            "identity_status": identity_status,
            "blockers": blockers,
        })

    return {
        "projection_version": FIXTURE_PROJECTION_VERSION,
        "generated_at_utc": generated_at_utc,
        "team_identity_registry_version": IDENTITY_REGISTRY_VERSION,
        "fixture_identity_registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "records": output,
        "summary": {
            "source_fixture_count": len(output),
            "evidence_reviewed_fixture_count": sum(
                row["identity_status"] == "evidence_reviewed" for row in output
            ),
            "unresolved_or_unassigned_fixture_count": sum(
                row["canonical_fixture_id"] is None for row in output
            ),
            "writes_performed": 0,
            "provider_requests_performed": 0,
            "schema_v6_mutated": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", default="data/processed/fixtures.csv")
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--fixture-registry", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    with Path(args.fixtures).open("r", encoding="utf-8-sig", newline="") as handle:
        fixtures = list(csv.DictReader(handle))
    team_registry = json.loads(Path(args.team_registry).read_text(encoding="utf-8"))
    fixture_registry = json.loads(Path(args.fixture_registry).read_text(encoding="utf-8"))
    projection = build_canonical_fixture_projection(
        fixtures,
        team_registry=team_registry,
        fixture_identity_registry=fixture_registry,
        generated_at_utc=args.generated_at_utc,
    )
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(
        json.dumps(projection, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(projection["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
