"""Build a deterministic, non-approving human review queue from an identity snapshot."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

from openfooty.identity_registry import validate_identity_registry_snapshot

REVIEW_QUEUE_VERSION = "openfooty-team-identity-review-queue-v1"


class IdentityReviewQueueError(ValueError):
    """The identity snapshot cannot safely produce a review queue."""


def build_identity_review_queue(
    snapshot: Mapping[str, Any],
    *,
    generated_at_utc: str,
) -> dict[str, Any]:
    """Project candidate links for human review without approving or mutating them."""
    if not isinstance(generated_at_utc, str) or not generated_at_utc.endswith("Z"):
        raise IdentityReviewQueueError("generated_at_utc must be an explicit UTC timestamp ending in Z")
    validate_identity_registry_snapshot(snapshot)
    teams = {
        row["canonical_team_id"]: row
        for row in snapshot["canonical_teams"]
    }
    records: list[dict[str, Any]] = []
    groups: Counter[tuple[str, str, str]] = Counter()
    for link in snapshot["source_links"]:
        if link["link_status"] != "candidate":
            continue
        team = teams.get(link["canonical_team_id"])
        if team is None:
            raise IdentityReviewQueueError("candidate source link references an unknown canonical team")
        if team["identity_status"] != "source_seeded_unreviewed":
            raise IdentityReviewQueueError(
                "candidate source link must reference a source_seeded_unreviewed canonical team"
            )
        if link.get("reviewer_id") is not None or link.get("decided_at_utc") is not None:
            raise IdentityReviewQueueError("candidate source link must not carry a review decision")
        source_id = str(link["source_id"]).strip()
        competition_id = str(link["source_competition_id"] or "").strip()
        season_id = str(link["source_season_id"] or "").strip()
        source_team_id = str(link["source_team_id"]).strip()
        if not all((source_id, competition_id, season_id, source_team_id)):
            raise IdentityReviewQueueError("candidate source link requires exact source, competition, season and team scope")
        groups[(source_id, competition_id, season_id)] += 1
        records.append({
            "candidate_id": link["link_id"],
            "canonical_team_id": team["canonical_team_id"],
            "canonical_team_name": team["canonical_name"],
            "team_identity_status": team["identity_status"],
            "source_id": source_id,
            "source_team_id": source_team_id,
            "source_competition_id": competition_id,
            "source_season_id": season_id,
            "observed_team_name": link["observed_team_name"],
            "link_status": "candidate",
            "decision_basis": link["decision_basis"],
            "source_link_evidence_refs": list(link["evidence_refs"]),
            "canonical_team_evidence_refs": list(team["identity_evidence_refs"]),
            "review_status": "pending_human_review",
            "reviewer_id": None,
            "decided_at_utc": None,
        })
    records.sort(
        key=lambda row: (
            row["source_id"], row["source_competition_id"],
            row["source_season_id"], row["observed_team_name"].casefold(),
            row["candidate_id"],
        )
    )
    group_rows = [
        {
            "source_id": source_id,
            "competition_id": competition_id,
            "season_id": season_id,
            "candidate_count": count,
        }
        for (source_id, competition_id, season_id), count in sorted(groups.items())
    ]
    return {
        "review_queue_version": REVIEW_QUEUE_VERSION,
        "generated_at_utc": generated_at_utc,
        "source_registry_version": snapshot["registry_version"],
        "source_registry_generated_at_utc": snapshot["generated_at_utc"],
        "summary": {
            "candidate_count": len(records),
            "source_scope_group_count": len(group_rows),
            "review_decisions_made": 0,
            "identity_approvals_made": 0,
            "groups": group_rows,
        },
        "records": records,
        "guardrails": {
            "source_registry_mutated": False,
            "candidate_links_promoted": False,
            "canonical_identity_status_changed": False,
            "provider_requests_performed": 0,
            "natural_collection_performed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    queue = build_identity_review_queue(snapshot, generated_at_utc=args.generated_at_utc)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(queue["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
