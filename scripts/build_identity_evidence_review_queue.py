"""Build a conservative evidence-review queue from the persisted OpenFootball seed.

This is an offline triage artifact, not an identity verification process. It
records exactly what the retained single-source evidence can and cannot prove.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

REVIEW_VERSION = "openfooty-team-identity-review-queue-v1"
REQUIRED_OFFICIAL_EVIDENCE = [
    "official_competition_or_association_team_list_for_the_exact_season",
    "official_club_identity_page_or_association_club_register",
    "evidence_that_senior_reserve_youth_and_womens_scope_is_correct",
]


def build_queue(report: dict[str, Any], registry: dict[str, Any]) -> dict[str, Any]:
    candidates = report.get("seed_candidates")
    teams = registry.get("canonical_teams")
    links = registry.get("source_links")
    memberships = registry.get("team_competition_memberships")
    if not all(isinstance(x, list) for x in (candidates, teams, links, memberships)):
        raise ValueError("report and registry must contain expected collections")
    if len(candidates) != 156 or len(teams) != 156 or len(links) != 156 or len(memberships) != 156:
        raise ValueError("unexpected seed snapshot size; explicit audit required")
    by_name = {x["canonical_name"]: x for x in teams}
    if len(by_name) != len(teams):
        raise ValueError("duplicate canonical names in seed registry")
    rows = []
    for candidate in candidates:
        team = by_name.get(candidate["team_name_exact"])
        if team is None:
            raise ValueError(f"registry team missing for {candidate['legacy_team_id']}")
        if team["identity_status"] != "source_seeded_unreviewed":
            raise ValueError("expected all seed records to remain unreviewed")
        contexts = candidate.get("fixture_contexts_observed", [])
        if len(contexts) != 1:
            raise ValueError(f"ambiguous competition context: {candidate['legacy_team_id']}")
        context = contexts[0]
        rows.append({
            "canonical_team_id": team["canonical_team_id"],
            "legacy_team_id": candidate["legacy_team_id"],
            "team_name_exact": candidate["team_name_exact"],
            "source_country_exact": candidate["source_country_exact"],
            "source_id": candidate["source_id"],
            "source_url": candidate["source_url"],
            "source_record_id": candidate["source_record_id"],
            "source_record_hash": candidate["source_record_hash"],
            "retrieved_at_utc": candidate["retrieved_at_utc"],
            "competition_id": context["competition_id"],
            "season_id": context["season_id"],
            "fixture_appearances": candidate["fixture_appearances"],
            "gender_source_value": candidate["gender_source_value"],
            "age_group_source_value": candidate["age_group_source_value"],
            "identity_review_status": "evidence_pending",
            "identity_decision": "not_reviewed",
            "official_evidence_refs": [],
            "official_evidence_source_count": 0,
            "independent_source_families": [],
            "country_alpha2_decision": "not_reviewed",
            "association_scope_decision": "not_reviewed",
            "gender_decision": "unknown_pending_evidence",
            "age_group_decision": "unknown_pending_evidence",
            "team_scope_decision": "unknown_pending_evidence",
            "membership_decision": "candidate_fixture_participation_only",
            "alias_decision": "not_reviewed",
            "reviewer_id": None,
            "reviewed_at_utc": None,
            "hold_reasons": [
                "only_one_source_family_in_retained_team_evidence",
                "source_record_id_is_blank",
                "no_independent_official_identity_evidence_attached",
                "gender_and_age_group_are_blank_in_source",
                "fixture_participation_does_not_confirm_official_membership",
            ],
            "required_official_evidence": REQUIRED_OFFICIAL_EVIDENCE,
            "provider_link_creation_allowed": False,
            "membership_confirmation_allowed": False,
            "alias_acceptance_allowed": False,
        })
    counts = Counter(x["competition_id"] for x in rows)
    return {
        "review_queue_version": REVIEW_VERSION,
        "source_artifact_id": report["source_snapshot"]["artifact_id"],
        "source_artifact_sha256": report["source_snapshot"]["artifact_sha256"],
        "registry_version": registry["registry_version"],
        "generated_at_utc": registry["generated_at_utc"],
        "decision": "triage_only_no_identity_decisions",
        "summary": {
            "candidate_rows": len(rows),
            "evidence_pending": len(rows),
            "identity_decisions_made": 0,
            "official_evidence_refs_attached": 0,
            "cross_provider_links_approved": 0,
            "memberships_confirmed": 0,
            "aliases_accepted": 0,
            "provider_link_creation_allowed": 0,
            "membership_confirmation_allowed": 0,
            "alias_acceptance_allowed": 0,
            "competition_counts": dict(sorted(counts.items())),
        },
        "review_policy": {
            "minimum_independent_official_evidence_families": 1,
            "source_family_independence_must_be_documented": True,
            "do_not_treat_fixture_participation_as_official_membership": True,
            "do_not_infer_blank_scope_fields": True,
            "never_change_persisted_canonical_uuid_allocations": True,
            "never_rewrite_schema_v6_legacy_ids_or_fixture_references": True,
        },
        "rows": rows,
    }



def attach_official_profile_evidence(
    queue: dict[str, Any],
    evidence_packet: dict[str, Any],
    *,
    evidence_packet_path: str,
) -> dict[str, Any]:
    """Attach retained official profile evidence without making identity decisions."""
    rows = evidence_packet.get("rows")
    candidates = queue.get("rows")
    if not isinstance(rows, list) or not isinstance(candidates, list):
        raise ValueError("evidence packet and review queue must contain row lists")
    by_legacy_id = {row["legacy_team_id"]: row for row in candidates}
    if len(by_legacy_id) != len(candidates):
        raise ValueError("duplicate legacy team IDs in review queue")
    attached = set()
    authority_domains = {"legaseriea.it", "ligaportugal.pt", "laliga.com"}
    from urllib.parse import urlparse

    for packet_row in rows:
        legacy_id = packet_row.get("legacy_team_id")
        candidate = by_legacy_id.get(legacy_id)
        if candidate is None:
            raise ValueError(f"official evidence references unknown candidate: {legacy_id}")
        if legacy_id in attached:
            raise ValueError(f"duplicate official evidence candidate: {legacy_id}")
        expected_scope = (
            candidate["canonical_team_id"] == packet_row.get("canonical_team_id")
            and candidate["competition_id"] == packet_row.get("competition_id")
            and candidate["season_id"] == packet_row.get("season_id")
            and candidate["team_name_exact"] == packet_row.get("candidate_name")
        )
        if not expected_scope:
            raise ValueError(f"official evidence scope mismatch for {legacy_id}")
        if packet_row.get("decision") != "pending_manual_reviewer_confirmation":
            raise ValueError(f"official evidence row is not pending review: {legacy_id}")
        details = packet_row.get("official_evidence")
        if not isinstance(details, list) or not details:
            raise ValueError(f"official evidence list is empty for {legacy_id}")

        families = set()
        refs = [f"evidence-packet:{evidence_packet_path}#legacy_team_id={legacy_id}"]
        for item in details:
            url = item.get("url", "")
            host = urlparse(url).hostname
            if not url.startswith("https://") or not host:
                raise ValueError(f"invalid official evidence URL for {legacy_id}")
            host = host.lower()
            authority = next(
                (domain for domain in authority_domains if host == domain or host.endswith("." + domain)),
                None,
            )
            family = f"competition_authority:{authority}" if authority else f"club_official:{host}"
            families.add(family)
            refs.append(f"url:{url}")

        candidate["official_evidence_refs"] = refs
        candidate["official_evidence_source_count"] = len(families)
        candidate["independent_source_families"] = sorted(families)
        candidate["official_display_name"] = packet_row["official_competition_name"]
        candidate["official_evidence_details"] = details
        candidate["official_identity_assessment"] = packet_row["identity_assessment"]
        candidate["official_evidence_review_status"] = "pending_manual_reviewer_confirmation"
        candidate["hold_reasons"] = [
            reason for reason in candidate["hold_reasons"]
            if reason != "no_independent_official_identity_evidence_attached"
        ]
        if "manual_reviewer_confirmation_required_for_official_profile_evidence" not in candidate["hold_reasons"]:
            candidate["hold_reasons"].append(
                "manual_reviewer_confirmation_required_for_official_profile_evidence"
            )
        attached.add(legacy_id)

    queue["summary"]["official_evidence_refs_attached"] = len(attached)
    queue["summary"]["official_evidence_candidates_attached"] = len(attached)
    queue["official_evidence_packet"] = evidence_packet_path
    queue["official_evidence_integration"] = {
        "candidate_rows_attached": len(attached),
        "identity_decisions_made": 0,
        "aliases_accepted": 0,
        "memberships_confirmed": 0,
        "provider_links_created": 0,
    }
    return queue



def attach_official_profile_reference_index(
    queue: dict[str, Any],
    reference_index: dict[str, Any],
    *,
    reference_index_path: str,
) -> dict[str, Any]:
    """Attach extracted official club-profile URLs as review references only.

    These index entries are navigation/evidence references, not identity
    decisions or independent-source approvals. They never change the existing
    official_evidence_source_count, source-family set, memberships, aliases or
    provider-link permissions.
    """
    profiles = reference_index.get("profiles")
    queue_rows = queue.get("rows")
    if not isinstance(profiles, list) or not isinstance(queue_rows, list):
        raise ValueError("profile reference index and review queue must contain row lists")
    by_legacy_id = {row["legacy_team_id"]: row for row in queue_rows}
    if len(by_legacy_id) != len(queue_rows):
        raise ValueError("duplicate legacy team IDs in review queue")

    attached_urls = 0
    covered_legacy_ids: set[str] = set()
    unmatched: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    from urllib.parse import urlparse

    for profile in profiles:
        candidates = profile.get("candidate_matches")
        if profile.get("match_status") != "unique_candidate_match" or not isinstance(candidates, list) or len(candidates) != 1:
            unmatched.append({
                "official_profile_url": profile.get("official_profile_url"),
                "official_profile_slug": profile.get("official_profile_slug"),
                "official_profile_name_hint": profile.get("official_profile_name_hint"),
                "match_status": profile.get("match_status"),
                "candidate_match_count": len(candidates) if isinstance(candidates, list) else None,
            })
            continue

        candidate = candidates[0]
        legacy_id = candidate.get("legacy_team_id")
        row = by_legacy_id.get(legacy_id)
        if row is None:
            raise ValueError(f"official profile references unknown candidate: {legacy_id}")
        expected_scope = (
            row["canonical_team_id"] == candidate.get("canonical_team_id")
            and row["competition_id"] == candidate.get("competition_id")
            and row["season_id"] == candidate.get("season_id")
            and row["team_name_exact"] == candidate.get("candidate_name")
        )
        if not expected_scope:
            raise ValueError(f"official profile reference scope mismatch for {legacy_id}")

        url = profile.get("official_profile_url")
        parsed = urlparse(url or "")
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(f"invalid official profile URL for {legacy_id}")
        if url in seen_urls:
            raise ValueError(f"duplicate official profile URL: {url}")
        seen_urls.add(url)

        reference = {
            "official_profile_url": url,
            "official_profile_slug": profile.get("official_profile_slug"),
            "official_profile_name_hint": profile.get("official_profile_name_hint"),
            "match_status": "unique_candidate_match",
            "evidence_status": profile.get("evidence_status"),
            "reference_index": reference_index_path,
        }
        row.setdefault("official_profile_references", []).append(reference)
        row["official_profile_reference_count"] = len(row["official_profile_references"])
        row["official_profile_reference_status"] = "pending_manual_identity_and_scope_review"
        covered_legacy_ids.add(legacy_id)
        attached_urls += 1

    uncovered = len(queue_rows) - len(covered_legacy_ids)
    summary = queue.setdefault("summary", {})
    summary.update({
        "official_profile_urls_discovered": reference_index.get("official_profile_urls_discovered"),
        "official_profile_pages_extracted": reference_index.get("official_profile_pages_extracted"),
        "official_profile_reference_urls_attached": attached_urls,
        "official_profile_reference_teams_covered": len(covered_legacy_ids),
        "official_profile_reference_teams_uncovered": uncovered,
        "official_profile_reference_unmatched_or_ambiguous": len(unmatched),
    })
    queue["official_profile_reference_index"] = reference_index_path
    queue["official_profile_reference_integration"] = {
        "profile_pages_extracted": reference_index.get("official_profile_pages_extracted"),
        "candidate_references_attached": attached_urls,
        "distinct_candidate_teams_covered": len(covered_legacy_ids),
        "candidate_teams_without_profile_reference": uncovered,
        "unmatched_or_ambiguous_profiles": unmatched,
        "identity_decisions_made": 0,
        "aliases_accepted": 0,
        "memberships_confirmed": 0,
        "provider_links_created": 0,
        "official_evidence_source_counts_changed": False,
        "independent_source_families_changed": False,
    }

    # Cross-check the published index aggregates without treating them as
    # approvals or relaxing any row-level review permissions.
    if reference_index.get("profile_url_matches") != attached_urls:
        raise ValueError("profile reference count does not match index summary")
    if reference_index.get("unique_candidate_teams_covered") != len(covered_legacy_ids):
        raise ValueError("distinct covered-team count does not match index summary")
    if len(reference_index.get("unmatched_or_ambiguous", [])) != len(unmatched):
        raise ValueError("unmatched profile count does not match index summary")
    if any(
        row.get("identity_decision") != "not_reviewed"
        or row.get("provider_link_creation_allowed") is not False
        or row.get("membership_confirmation_allowed") is not False
        or row.get("alias_acceptance_allowed") is not False
        for row in queue_rows
    ):
        raise ValueError("profile references cannot change identity decisions or review permissions")
    return queue


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--official-evidence", help="Optional retained official club-profile evidence JSON")
    parser.add_argument("--official-profile-index", help="Optional extracted official club-profile reference index JSON")
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    queue = build_queue(report, registry)
    if args.official_evidence:
        evidence_packet = json.loads(Path(args.official_evidence).read_text(encoding="utf-8"))
        attach_official_profile_evidence(queue, evidence_packet, evidence_packet_path=args.official_evidence)
    if args.official_profile_index:
        reference_index = json.loads(Path(args.official_profile_index).read_text(encoding="utf-8"))
        attach_official_profile_reference_index(
            queue, reference_index, reference_index_path=args.official_profile_index
        )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(queue["summary"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
