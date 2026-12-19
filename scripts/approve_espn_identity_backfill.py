#!/usr/bin/env python3
"""Approve ESPN team links established by matched canonical fixtures."""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from openfooty.identity_registry import validate_identity_registry_snapshot

NAMESPACE = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _link_id(team_id: str, competition_id: str, season_id: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"espn|{team_id}|{competition_id}|{season_id}"))


def _event_id(link_id: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"event|{link_id}"))


def approve(
    candidates_path: str | Path,
    registry_path: str | Path,
    output_path: str | Path,
    *,
    approver_id: str,
) -> dict:
    candidates = json.loads(Path(candidates_path).read_text(encoding="utf-8"))["candidates"]
    registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    now = _now()

    id_to_uuid = {}
    for team in registry["canonical_teams"]:
        id_to_uuid[team["canonical_team_id"]] = team["canonical_team_id"]
    existing = set()
    for link in registry["source_links"]:
        if link.get("link_status") == "approved":
            id_to_uuid[link["source_team_id"]] = link["canonical_team_id"]
            existing.add((
                link["source_id"], link["source_team_id"],
                link.get("source_competition_id") or "",
                link.get("source_season_id") or "",
            ))

    added = []
    skipped = []
    for candidate in candidates:
        competition_id = candidate["canonical_competition_id"]
        season_id = f"{competition_id}:{candidate['season_label']}"
        for side in ("home", "away"):
            source_team_id = str(candidate[f"{side}_team_id"])
            canonical_source_id = str(candidate[f"canonical_{side}_team_id"])
            canonical_team_id = id_to_uuid.get(canonical_source_id)
            if not canonical_team_id:
                skipped.append({
                    "source_team_id": source_team_id,
                    "canonical_source_id": canonical_source_id,
                    "reason": "CANONICAL_TEAM_UNRESOLVED",
                })
                continue
            key = ("espn", source_team_id, competition_id, season_id)
            if key in existing:
                continue
            link_id = _link_id(source_team_id, competition_id, season_id)
            evidence = [
                f"espn_scoreboard_url:{candidate['source_url']}",
                f"espn_scoreboard_cache_sha256:{candidate['cache_sha256']}",
                f"canonical_fixture:{candidate['canonical_fixture_id']}",
                f"canonical_team_id:{canonical_team_id}",
                f"owner_approval:{approver_id}",
                "owner_decision:2026-12-19_ALL_FIVE_APPROVED",
            ]
            link = {
                "link_id": link_id,
                "source_id": "espn",
                "source_team_id": source_team_id,
                "source_competition_id": competition_id,
                "source_season_id": season_id,
                "canonical_team_id": canonical_team_id,
                "observed_team_name": candidate[f"{side}_team"],
                "link_status": "approved",
                "decision_basis": (
                    "Owner-approved fixture-context identity: the ESPN event matched exactly one "
                    "canonical fixture by competition, season, adjacent UTC date and approved "
                    "canonical team aliases."
                ),
                "evidence_refs": evidence,
                "created_at_utc": now,
                "created_by": "espn_history_backfill",
                "reviewer_id": approver_id,
                "decided_at_utc": now,
            }
            registry["source_links"].append(link)
            registry["identity_events"].append({
                "event_id": _event_id(link_id),
                "entity_type": "team",
                "entity_id": canonical_team_id,
                "event_type": "source_link_approved",
                "previous_status": None,
                "new_status": "approved",
                "reason": link["decision_basis"],
                "evidence_refs": evidence,
                "actor_id": approver_id,
                "occurred_at_utc": now,
            })
            existing.add(key)
            added.append(link)

    registry["generated_at_utc"] = now
    validate_identity_registry_snapshot(registry)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {
        "added_link_count": len(added),
        "skipped_count": len(skipped),
        "skipped": skipped,
        "output": str(output),
        "source_link_count": len(registry["source_links"]),
        "identity_event_count": len(registry["identity_events"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--approver", required=True)
    args = parser.parse_args()
    print(json.dumps(approve(
        args.candidates, args.registry, args.output, approver_id=args.approver
    ), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
