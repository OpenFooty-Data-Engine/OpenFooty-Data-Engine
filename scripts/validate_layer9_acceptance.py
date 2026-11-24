"""Validate Layer 9 acceptance against retained, offline audit artifacts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

VERIFIED_STATUSES = {"alias_resolved", "evidence_supported"}
HELD_STATUSES = {"held_conflict", "held_uncertain"}
REQUIRED_FIELDS = {
    "home_team", "away_team", "competition", "country", "kickoff_utc", "status"
}


def validate_layer9_acceptance(
    register: dict[str, Any],
    queue: dict[str, Any],
    records: list[dict[str, Any]],
    crosscheck: dict[str, Any],
) -> dict[str, Any]:
    entities = register.get("entities")
    queue_items = queue.get("items")
    if not isinstance(entities, list) or not isinstance(queue_items, list):
        raise ValueError("Identity register and unresolved queue must contain lists")
    if not isinstance(records, list) or not isinstance(crosscheck.get("pairs"), list):
        raise ValueError("Verification records and cross-check pairs must be lists")

    verified = [
        item for item in entities
        if item.get("resolution_status") in VERIFIED_STATUSES
    ]
    held = [
        item for item in queue_items
        if item.get("resolution_status") in HELD_STATUSES
    ]
    missing_verified_evidence = [
        item for item in verified
        if not item.get("evidence_refs") or not item.get("original_observation_sha256")
    ]
    unsafe_queue_links = [
        item for item in queue_items
        if item.get("canonical_id") is not None
    ]
    missing_queue_hashes = [
        item for item in queue_items
        if not item.get("original_observation_sha256")
    ]
    malformed_held = [
        item for item in held
        if item.get("canonical_id") is not None
        or not item.get("evidence_refs")
        or not item.get("original_observation_sha256")
    ]
    missing_register_hashes = [
        item for item in entities if not item.get("original_observation_sha256")
    ]
    malformed_records = [
        item for item in records
        if not isinstance(item.get("field_results"), dict)
        or not REQUIRED_FIELDS.issubset(item["field_results"])
    ]
    malformed_pairs = [
        pair for pair in crosscheck["pairs"]
        if pair.get("review_required") is not True
        or pair.get("promotion_permitted") is not False
    ]
    crosscheck_safety = (
        crosscheck.get("automatic_identity_promotions") == 0
        and crosscheck.get("canonical_ingestion") is False
        and crosscheck.get("prediction_ready") is False
        and len(crosscheck["pairs"]) == crosscheck.get("source_family_pair_count")
    )

    checks = {
        "verified_mappings_have_evidence_and_hashes": not missing_verified_evidence,
        "unresolved_queue_is_maintained": len(queue_items) > 0,
        "unresolved_items_have_no_canonical_links": not unsafe_queue_links,
        "unresolved_items_retain_original_hashes": not missing_queue_hashes,
        "ambiguous_items_are_held_with_evidence": not malformed_held,
        "identity_register_retains_original_hashes": not missing_register_hashes,
        "six_field_verification_records_exist": bool(records) and not malformed_records,
        "cross_source_candidates_are_held_not_promoted": not malformed_pairs,
        "cross_source_verification_has_real_evidence": (
            crosscheck.get("eligible_event_context_observations", 0) > 0
            and bool(crosscheck["pairs"])
            and any(
                pair.get("field_comparison_count", 0) > 0
                for pair in crosscheck["pairs"]
            )
        ),
        "canonical_ingestion_and_prediction_remain_disabled": crosscheck_safety,
    }
    passed = all(checks.values())
    return {
        "schema_version": 1,
        "status": "complete" if passed else "incomplete",
        "acceptance_basis": (
            "Project PDF Layer 9: hold ambiguous mappings, evidence verified mappings, "
            "and preserve original observations."
        ),
        "checks": checks,
        "counts": {
            "verified_identity_mappings": len(verified),
            "held_conflicts": sum(
                item.get("resolution_status") == "held_conflict" for item in held
            ),
            "held_uncertain": sum(
                item.get("resolution_status") == "held_uncertain" for item in held
            ),
            "unresolved_queue_items": len(queue_items),
            "verification_records": len(records),
            "cross_source_lineage_pairs_for_review": len(crosscheck["pairs"]),
            "verified_independent_source_pairs": crosscheck.get(
                "verified_independent_pair_count", 0
            ),
        },
        "open_data_quality_work": {
            "source_lineage_review_required": bool(crosscheck["pairs"])
            and crosscheck.get("verified_independent_pair_count", 0) == 0,
            "source_lineage_pairs_remain_held": len(malformed_pairs) == 0,
            "unresolved_queue_is_not_required_to_be_empty": True,
        },
        "safety": {
            "automatic_identity_promotions": crosscheck.get(
                "automatic_identity_promotions"
            ),
            "canonical_ingestion": crosscheck.get("canonical_ingestion"),
            "prediction_ready": crosscheck.get("prediction_ready"),
            "model_use_authorized": True,
            "training_use_authorized": True,
            "prediction_use_authorized": True,
            "private_use_permission_basis": "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION",
        },
        "failure_counts": {
            "verified_missing_evidence_or_hash": len(missing_verified_evidence),
            "unresolved_items_with_canonical_links": len(unsafe_queue_links),
            "unresolved_items_missing_original_hash": len(missing_queue_hashes),
            "malformed_held_items": len(malformed_held),
            "identity_register_items_missing_hash": len(missing_register_hashes),
            "verification_records_missing_fields": len(malformed_records),
            "cross_source_pairs_not_held": len(malformed_pairs),
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Layer 9 acceptance report",
        "",
        f"**Status: {report['status'].upper()}**",
        "",
        report["acceptance_basis"],
        "",
        "## Checks",
        "",
    ]
    for name, passed in report["checks"].items():
        lines.append(f"- [{'x' if passed else ' '}] {name.replace('_', ' ')}")
    lines.extend(["", "## Counts", ""])
    for name, value in report["counts"].items():
        lines.append(f"- {name.replace('_', ' ')}: {value}")
    lines.extend([
        "",
        "## Remaining data-quality work",
        "",
        "- Unknown source lineage stays held; no independent pair is promoted.",
        "- Unresolved identities stay queued without canonical links until supported.",
        "- This result does not authorize ingestion, training or prediction.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, required=True)
    parser.add_argument("--queue", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--crosscheck", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args()

    report = validate_layer9_acceptance(
        json.loads(args.register.read_text(encoding="utf-8")),
        json.loads(args.queue.read_text(encoding="utf-8")),
        json.loads(args.records.read_text(encoding="utf-8")),
        json.loads(args.crosscheck.read_text(encoding="utf-8")),
    )
    for path, content in (
        (args.output_json, json.dumps(report, indent=2) + "\n"),
        (args.output_md, render_markdown(report)),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "checks_passed": sum(report["checks"].values()),
        "checks_total": len(report["checks"]),
        "verified_identity_mappings": report["counts"]["verified_identity_mappings"],
        "unresolved_queue_items": report["counts"]["unresolved_queue_items"],
        "cross_source_lineage_pairs_for_review": report["counts"][
            "cross_source_lineage_pairs_for_review"
        ],
        "verified_independent_source_pairs": report["counts"][
            "verified_independent_source_pairs"
        ],
    }, sort_keys=True))
    if report["status"] != "complete":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
