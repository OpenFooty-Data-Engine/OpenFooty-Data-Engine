"""Project reviewed identity-registry links onto source-native team IDs.

The identity registry is the authority for canonical team identity. This module
does not review or promote anything; it only exposes the registry's existing
decisions in the shape the completion queue already consumes.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

OVERLAY_VERSION = "identity-overlay-v1"
APPROVED = "APPROVED"
UNREVIEWED = "UNREVIEWED"
DISPUTED = "DISPUTED"
RETIRED = "RETIRED"
CONFLICT = "CONFLICT"

class IdentityOverlayError(ValueError):
    """The identity registry snapshot cannot be projected safely."""


def _text(value: object) -> str:
    return str(value or "").strip()


def _team_status(team: Mapping[str, Any]) -> str:
    status = _text(team.get("identity_status"))
    if status == "evidence_reviewed":
        return APPROVED
    if status == "disputed":
        return DISPUTED
    if status == "retired":
        return RETIRED
    return UNREVIEWED


def build_identity_overlay(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Return a deterministic source-team -> identity-status projection."""
    if not isinstance(snapshot, Mapping):
        raise IdentityOverlayError("identity registry snapshot must be an object")
    teams = snapshot.get("canonical_teams")
    links = snapshot.get("source_links")
    if not isinstance(teams, list) or not isinstance(links, list):
        raise IdentityOverlayError("snapshot must contain canonical_teams and source_links lists")

    teams_by_id: dict[str, Mapping[str, Any]] = {}
    for team in teams:
        if not isinstance(team, Mapping):
            raise IdentityOverlayError("canonical_teams entries must be objects")
        team_id = _text(team.get("canonical_team_id"))
        if not team_id:
            raise IdentityOverlayError("canonical team is missing canonical_team_id")
        teams_by_id[team_id] = team

    resolutions: dict[str, str] = {}
    canonical_ids: dict[str, str] = {}
    for link in links:
        if not isinstance(link, Mapping):
            raise IdentityOverlayError("source_links entries must be objects")
        if _text(link.get("link_status")) != "approved":
            continue
        source_team_id = _text(link.get("source_team_id"))
        canonical_team_id = _text(link.get("canonical_team_id"))
        if not source_team_id or not canonical_team_id:
            continue
        team = teams_by_id.get(canonical_team_id)
        if team is None:
            raise IdentityOverlayError(
                f"approved link references unknown canonical team {canonical_team_id}"
            )
        status = _team_status(team)
        previous = resolutions.get(source_team_id)
        if previous is not None and previous != status:
            resolutions[source_team_id] = CONFLICT
            canonical_ids.pop(source_team_id, None)
            continue
        resolutions[source_team_id] = status
        canonical_ids[source_team_id] = canonical_team_id

    counts = Counter(resolutions.values())
    return {
        "overlay_version": OVERLAY_VERSION,
        "registry_generated_at_utc": _text(snapshot.get("generated_at_utc")),
        "team_resolution": dict(sorted(resolutions.items())),
        "canonical_team_id_by_source_team_id": dict(sorted(canonical_ids.items())),
        "summary": {
            "source_links_projected": len(resolutions),
            "approved": counts.get(APPROVED, 0),
            "unreviewed": counts.get(UNREVIEWED, 0),
            "disputed": counts.get(DISPUTED, 0),
            "retired": counts.get(RETIRED, 0),
            "conflict": counts.get(CONFLICT, 0),
        },
    }


def load_identity_overlay(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return build_identity_overlay(payload)
