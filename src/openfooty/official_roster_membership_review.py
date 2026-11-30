"""Evidence-based review of OpenFootball 2026/27 competition memberships.

This workflow confirms season membership only. It deliberately does not approve
canonical team identities, source links, aliases, or provider crosswalks.
"""
from __future__ import annotations

from copy import deepcopy
from uuid import NAMESPACE_DNS, uuid5
from typing import Any

from .identity_registry import validate_identity_registry_snapshot


REVIEW_VERSION = "openfooty-official-roster-membership-review-v1"
REVIEWER_CONTEXT = (
    "Assistant technical review performed under the project owner's explicit "
    "instruction to complete technical layers on 30 November 2026; this is not "
    "represented as a user-authored decision."
)
LIMITATIONS = [
    "This review confirms only season-scoped competition membership; it did not itself approve canonical team identities, source links, aliases or provider crosswalks.",
    "This membership review did not itself approve canonical identities, source links, aliases or provider crosswalks.",
    "A separate 30 November official club-profile review evidence-reviewed seven sporting-club identities and approved only their exact OpenFootball and official-profile links; see official_club_profile_decisions.v1.json.",
    "149 of 156 canonical identities remain source_seeded_unreviewed; 53 still lack a matched official profile reference and full identity/scope review.",
    "Association scope remains null for the seven reviewed profiles; provider upstream lineage remains not assessed.",
]


def review_official_competition_memberships(
    snapshot: dict[str, Any],
    catalog: dict[str, Any],
    *,
    reviewed_at_utc: str,
    reviewer_id: str,
    catalog_path: str,
    catalog_git_blob_sha1: str,
    source_artifact_id: str,
    source_artifact_sha256: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Confirm exact or explicitly mapped official roster memberships only."""
    if not reviewed_at_utc.endswith("Z") or not reviewer_id.strip():
        raise ValueError("A UTC review timestamp and reviewer ID are required.")
    updated = deepcopy(snapshot)
    teams = {row["canonical_team_id"]: row for row in updated["canonical_teams"]}
    links_by_team: dict[str, list[dict[str, Any]]] = {}
    for link in updated["source_links"]:
        links_by_team.setdefault(link["canonical_team_id"], []).append(link)

    official_targets: set[tuple[str, str]] = set()
    decisions: list[dict[str, Any]] = []
    events_by_id = {row["event_id"] for row in updated["identity_events"]}
    exact_count = 0
    variant_count = 0
    changed = False

    for membership in updated["team_competition_memberships"]:
        team_id = membership["canonical_team_id"]
        team = teams.get(team_id)
        if team is None:
            raise ValueError(f"Unknown canonical team: {team_id}")
        links = [
            row for row in links_by_team.get(team_id, [])
            if row["source_id"] == "openfootball_football_json"
            and row["source_competition_id"] == membership["competition_id"]
            and row["source_season_id"] == membership["season_id"]
        ]
        if len(links) != 1:
            raise ValueError(f"Expected one scoped OpenFootball source link for {team_id}")
        link = links[0]
        competition_id = membership["competition_id"]
        competition = catalog["competitions"].get(competition_id)
        if competition is None or competition.get("season_id") != membership["season_id"]:
            raise ValueError(f"Missing official competition-season evidence: {competition_id}")

        observed_name = team["canonical_name"]
        team_names = competition["team_names"]
        if observed_name in team_names:
            official_name = observed_name
            match_basis = "exact"
            exact_count += 1
        else:
            official_name = catalog.get("explicit_name_variants", {}).get(
                competition_id, {}
            ).get(observed_name)
            if not official_name or official_name not in team_names:
                raise ValueError(
                    f"No exact or explicit official roster mapping for {competition_id}: {observed_name}"
                )
            match_basis = "explicit_variant"
            variant_count += 1

        target_key = (competition_id, official_name)
        if target_key in official_targets:
            raise ValueError(f"Duplicate official roster target: {target_key}")
        official_targets.add(target_key)

        evidence_refs = [
            f"official_catalog_path:{catalog_path}",
            f"official_catalog_git_blob_sha1:{catalog_git_blob_sha1}",
            f"source_artifact_id:{source_artifact_id}",
            f"source_artifact_sha256:{source_artifact_sha256}",
            f"official_competition_authority:{competition['authority']}",
            f"official_competition_title:{competition['title']}",
            f"official_team_name:{official_name}",
            f"official_name_match_basis:{match_basis}",
            *[
                f"official_competition_url:{url}"
                for url in competition["urls"]
            ],
        ]
        existing_refs = membership.get("evidence_refs", [])
        merged_refs = list(dict.fromkeys([*existing_refs, *evidence_refs]))
        if merged_refs != existing_refs:
            membership["evidence_refs"] = merged_refs
            changed = True
        if membership["membership_status"] == "candidate":
            membership["membership_status"] = "confirmed"
            membership["reviewer_id"] = reviewer_id
            membership["decided_at_utc"] = reviewed_at_utc
            changed = True
        elif not (
            membership["membership_status"] == "confirmed"
            and membership["reviewer_id"] == reviewer_id
            and membership["decided_at_utc"] == reviewed_at_utc
        ):
            raise ValueError(
                f"Membership has a different prior decision: {membership['membership_id']}"
            )

        reason = (
            f"Confirmed {membership['season_id']} competition membership against "
            f"the official {competition['authority']} team list. The OpenFootball "
            f"source name maps by "
            f"{'exact match' if match_basis == 'exact' else 'explicit one-to-one official name variant'} "
            f"to '{official_name}'. No fuzzy matching; team identity and provider links remain pending."
        )
        event_id = str(uuid5(
            NAMESPACE_DNS,
            f"openfooty:identity-event:membership-approved:{membership['membership_id']}:{reviewed_at_utc}",
        ))
        if event_id not in events_by_id:
            updated["identity_events"].append({
                "event_id": event_id,
                "entity_type": "membership",
                "entity_id": membership["membership_id"],
                "event_type": "approved",
                "occurred_at_utc": reviewed_at_utc,
                "actor_id": reviewer_id,
                "reason": reason,
                "evidence_refs": evidence_refs,
                "previous_status": "candidate",
                "new_status": "confirmed",
            })
            events_by_id.add(event_id)
            changed = True

        decisions.append({
            "canonical_team_id": team_id,
            "source_id": link["source_id"],
            "source_team_id": link["source_team_id"],
            "observed_team_name": link["observed_team_name"],
            "competition_id": competition_id,
            "season_id": membership["season_id"],
            "official_team_name": official_name,
            "name_match_basis": match_basis,
            "membership_id": membership["membership_id"],
            "decision": "confirmed",
            "reviewer_id": reviewer_id,
            "decided_at_utc": reviewed_at_utc,
            "evidence_refs": evidence_refs,
        })

    if changed:
        updated["generated_at_utc"] = reviewed_at_utc
    validation = validate_identity_registry_snapshot(updated)
    report = {
        "review_version": REVIEW_VERSION,
        "generated_at_utc": reviewed_at_utc,
        "reviewer_id": reviewer_id,
        "reviewer_context": REVIEWER_CONTEXT,
        "source_artifact_id": source_artifact_id,
        "source_artifact_sha256": source_artifact_sha256,
        "official_catalog_path": catalog_path,
        "official_catalog_git_blob_sha1": catalog_git_blob_sha1,
        "decision_rule": (
            "Confirm only season-scoped exact official roster matches or explicit "
            "one-to-one name variants recorded in the retained official catalog. "
            "No fuzzy matching, alias acceptance, team identity approval or provider-link approval."
        ),
        "summary": {
            "membership_candidates": len(decisions),
            "memberships_confirmed": len(decisions),
            "exact_name_matches": exact_count,
            "explicit_variant_matches": variant_count,
            "unmatched": 0,
            "duplicate_official_targets": 0,
            "identity_decisions_made": 0,
            "source_links_approved": 0,
            "aliases_accepted": 0,
        },
        "limitations": LIMITATIONS,
        "decisions": decisions,
    }
    if not validation["valid"]:
        raise ValueError("Updated identity registry failed validation.")
    return updated, report
