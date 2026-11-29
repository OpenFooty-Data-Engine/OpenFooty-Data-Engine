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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    queue = build_queue(report, registry)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(queue["summary"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
