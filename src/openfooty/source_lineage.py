"""Validate field-scoped relationships between public fixture evidence sources."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

VALID_RELATIONSHIPS = {"secondary_republication", "reported_attribution"}
VALID_REVIEW_STATUSES = {"verified", "lead_only"}
VALID_PROVIDER_INDEPENDENCE = {"unknown"}


def validate_source_lineage_registry(
    packet: dict[str, Any], registry: dict[str, Any]
) -> dict[str, Any]:
    """Validate source-family assignments and evidence-backed lineage edges.

    This registry describes relationships among public evidence sources. It does
    not infer whether any source is independent of the target API provider.
    """
    cases = packet.get("cases")
    if not isinstance(cases, list):
        raise ValueError("evidence packet cases must be a list")

    source_families: dict[str, str] = {}
    source_urls: dict[str, set[str]] = defaultdict(set)
    source_fields: dict[str, set[str]] = defaultdict(set)
    family_ids: set[str] = set()
    multi_source_case_count = 0
    observation_count = 0

    for case in cases:
        field_results = case.get("field_results")
        if not isinstance(field_results, dict):
            raise ValueError("each evidence case needs field_results")
        case_families: set[str] = set()
        for field_name, result in field_results.items():
            evidence = result.get("evidence", [])
            if not isinstance(evidence, list):
                raise ValueError(f"{field_name}.evidence must be a list")
            for item in evidence:
                observation_count += 1
                source_id = item.get("source_id")
                family_id = item.get("source_family_id")
                url = item.get("url")
                if not all(
                    isinstance(value, str) and value.strip()
                    for value in (source_id, family_id, url)
                ):
                    raise ValueError("evidence rows need source_id, source_family_id and url")
                previous = source_families.setdefault(source_id, family_id)
                if previous != family_id:
                    raise ValueError(
                        f"source_id {source_id!r} is assigned to multiple source families"
                    )
                source_urls[source_id].add(url)
                source_fields[source_id].add(field_name)
                family_ids.add(family_id)
                case_families.add(family_id)
        if len(case_families) > 1:
            multi_source_case_count += 1

    split_rows = registry.get("source_family_splits", [])
    if not isinstance(split_rows, list):
        raise ValueError("source_family_splits must be a list")
    for split in split_rows:
        source_id = split.get("source_id")
        from_family = split.get("from_family_id")
        to_family = split.get("to_family_id")
        if source_id not in source_families:
            raise ValueError(f"source-family split references unknown source_id {source_id!r}")
        if source_families[source_id] != to_family:
            raise ValueError(
                f"source-family split for {source_id!r} expected {to_family!r}, "
                f"found {source_families[source_id]!r}"
            )
        if from_family == to_family:
            raise ValueError(f"source-family split for {source_id!r} does not change the family")
        if not isinstance(split.get("reason"), str) or not split["reason"].strip():
            raise ValueError(f"source-family split for {source_id!r} needs a reason")

    relationships = registry.get("source_relationships", [])
    if not isinstance(relationships, list):
        raise ValueError("source_relationships must be a list")
    relationship_ids: set[str] = set()
    verified_relationship_count = 0
    lead_count = 0
    for relation in relationships:
        relation_id = relation.get("relationship_id")
        if (
            not isinstance(relation_id, str)
            or not relation_id.strip()
            or relation_id in relationship_ids
        ):
            raise ValueError("source relationship IDs must be unique non-empty strings")
        relationship_ids.add(relation_id)
        relationship_type = relation.get("relationship")
        review_status = relation.get("review_status")
        if relationship_type not in VALID_RELATIONSHIPS:
            raise ValueError(f"invalid source relationship type {relationship_type!r}")
        if review_status not in VALID_REVIEW_STATUSES:
            raise ValueError(f"invalid source relationship review status {review_status!r}")

        child_id = relation.get("child_source_id")
        child_family = relation.get("child_source_family_id")
        parent_id = relation.get("parent_source_id")
        parent_family = relation.get("parent_source_family_id")
        if child_id not in source_families:
            raise ValueError(f"relationship {relation_id!r} references unknown child source")
        if source_families[child_id] != child_family:
            raise ValueError(f"relationship {relation_id!r} child family does not match evidence")
        if (
            not isinstance(parent_id, str)
            or not parent_id.strip()
            or not isinstance(parent_family, str)
            or not parent_family.strip()
        ):
            raise ValueError(f"relationship {relation_id!r} needs parent source identity")
        fields = relation.get("scope_fields")
        if (
            not isinstance(fields, list)
            or not fields
            or any(field not in source_fields[child_id] for field in fields)
        ):
            raise ValueError(
                f"relationship {relation_id!r} scope_fields are not present for child source"
            )
        urls = relation.get("evidence_urls")
        if not isinstance(urls, list) or not urls or any(
            not isinstance(url, str) or not url.startswith("https://") for url in urls
        ):
            raise ValueError(f"relationship {relation_id!r} needs HTTPS evidence_urls")
        if not isinstance(relation.get("basis"), str) or not relation["basis"].strip():
            raise ValueError(f"relationship {relation_id!r} needs a written basis")

        if review_status == "verified":
            if relationship_type != "secondary_republication":
                raise ValueError(
                    "only secondary_republication edges may currently be marked verified"
                )
            if parent_id not in source_families:
                raise ValueError(
                    f"verified relationship {relation_id!r} parent source is not in packet"
                )
            if source_families[parent_id] != parent_family:
                raise ValueError(
                    f"verified relationship {relation_id!r} parent family does not match evidence"
                )
            if any(field not in source_fields[parent_id] for field in fields):
                raise ValueError(
                    f"verified relationship {relation_id!r} scope is not present for parent source"
                )
            if not source_urls[child_id].intersection(urls):
                raise ValueError(
                    f"verified relationship {relation_id!r} lacks child-source URL evidence"
                )
            if not source_urls[parent_id].intersection(urls):
                raise ValueError(
                    f"verified relationship {relation_id!r} lacks parent-source URL evidence"
                )
            verified_relationship_count += 1
        else:
            if relationship_type != "reported_attribution":
                raise ValueError("lead_only relationships must be reported_attribution")
            if not source_urls[child_id].intersection(urls):
                raise ValueError(
                    f"lead-only relationship {relation_id!r} lacks child-source URL evidence"
                )
            lead_count += 1

    provider_rows = registry.get("provider_independence", [])
    if not isinstance(provider_rows, list):
        raise ValueError("provider_independence must be a list")
    provider_map: dict[str, str] = {}
    for row in provider_rows:
        family_id = row.get("source_family_id")
        status = row.get("status")
        if family_id in provider_map:
            raise ValueError(f"duplicate provider-independence row for {family_id!r}")
        if status not in VALID_PROVIDER_INDEPENDENCE:
            raise ValueError(
                "provider independence cannot be promoted without provider-specific "
                "upstream evidence"
            )
        provider_map[family_id] = status
    if not family_ids.issubset(provider_map):
        raise ValueError("provider_independence must cover every observed source family")

    inventory = registry.get("source_family_inventory")
    if inventory is not None:
        if not isinstance(inventory, list):
            raise ValueError("source_family_inventory must be a list")
        inventory_ids: set[str] = set()
        inventory_source_ids: dict[str, str] = {}
        for row in inventory:
            family_id = row.get("source_family_id")
            source_ids = row.get("source_ids")
            count = row.get("observation_count")
            if (
                not isinstance(family_id, str)
                or not family_id.strip()
                or family_id in inventory_ids
            ):
                raise ValueError("source_family_inventory needs unique family IDs")
            if not isinstance(source_ids, list) or not source_ids:
                raise ValueError(f"source_family_inventory {family_id!r} needs source_ids")
            if not isinstance(count, int) or count < 0:
                raise ValueError(
                    f"source_family_inventory {family_id!r} has invalid observation_count"
                )
            inventory_ids.add(family_id)
            for source_id in source_ids:
                previous = inventory_source_ids.setdefault(source_id, family_id)
                if previous != family_id:
                    raise ValueError(
                        f"inventory source_id {source_id!r} belongs to multiple families"
                    )
        if inventory_ids != set(provider_map):
            raise ValueError(
                "source_family_inventory and provider_independence family sets differ"
            )
        for source_id, family_id in source_families.items():
            if inventory_source_ids.get(source_id) != family_id:
                raise ValueError(
                    f"source_family_inventory family mismatch for {source_id!r}"
                )

    scope = registry.get("scope", {})
    if inventory is not None and scope.get("full_packet_source_family_count") != len(inventory):
        raise ValueError("full_packet_source_family_count does not match inventory")
    if scope.get("matched_case_count") != len(cases):
        raise ValueError("registry matched_case_count does not match packet")
    if scope.get("evidence_observation_count") != observation_count:
        raise ValueError("registry evidence_observation_count does not match packet")
    if scope.get("source_family_count") != len(family_ids):
        raise ValueError("registry source_family_count does not match packet")
    if scope.get("source_id_count") != len(source_families):
        raise ValueError("registry source_id_count does not match packet")
    if scope.get("multi_source_case_count") != multi_source_case_count:
        raise ValueError("registry multi_source_case_count does not match packet")

    return {
        "schema_version": 1,
        "valid": True,
        "matched_case_count": len(cases),
        "evidence_observation_count": observation_count,
        "source_family_count": len(family_ids),
        "source_id_count": len(source_families),
        "multi_source_case_count": multi_source_case_count,
        "verified_public_source_relationship_count": verified_relationship_count,
        "reported_attribution_lead_count": lead_count,
        "verified_independent_from_provider_count": 0,
        "provider_independence_status": "unknown_for_all_observed_families",
    }
