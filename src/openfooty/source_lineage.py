"""Validate field-scoped relationships between public fixture evidence sources."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_RELATIONSHIPS = {"secondary_republication", "reported_attribution"}
VALID_REVIEW_STATUSES = {"verified", "lead_only"}
VALID_PROVIDER_INDEPENDENCE = {"unknown", "probable_shared_upstream"}



def _validate_provider_lineage_observations(
    packet: dict[str, Any],
    registry: dict[str, Any],
    source_families: dict[str, str],
    source_urls: dict[str, set[str]],
    provider_map: dict[str, str],
    provider_artifact_dir: Path | None,
) -> int:
    observations = registry.get("provider_lineage_observations", [])
    if not isinstance(observations, list):
        raise ValueError("provider_lineage_observations must be a list")
    if observations and provider_artifact_dir is None:
        raise ValueError("provider_artifact_dir is required for provider lineage observations")
    if not observations:
        if "probable_shared_upstream" in provider_map.values():
            raise ValueError("probable_shared_upstream requires provider-specific lineage evidence")
        return 0

    root = provider_artifact_dir.resolve()
    report_path = root / "qualification_report.json"
    if not report_path.is_file():
        raise ValueError("provider artifact is missing qualification_report.json")
    qualification_report = json.loads(report_path.read_text(encoding="utf-8"))
    if qualification_report.get("source_id") != registry.get("target_provider", {}).get("source_id"):
        raise ValueError("provider qualification artifact belongs to the wrong source")
    report_results = {
        row.get("name"): row for row in qualification_report.get("results", [])
    }
    target_provider_id = registry.get("target_provider", {}).get("source_id")
    observation_ids: set[str] = set()
    supported_families: set[str] = set()

    for observation in observations:
        observation_id = observation.get("observation_id")
        if (
            not isinstance(observation_id, str)
            or not observation_id.strip()
            or observation_id in observation_ids
        ):
            raise ValueError("provider lineage observation IDs must be unique non-empty strings")
        observation_ids.add(observation_id)
        if observation.get("relationship") != "probable_shared_namespace":
            raise ValueError("unsupported provider lineage relationship")
        if observation.get("review_status") != "probable" or observation.get("confidence") != "high":
            raise ValueError("provider namespace fingerprints must be high-confidence probable findings")
        if observation.get("provider_source_id") != target_provider_id:
            raise ValueError("provider lineage observation targets the wrong provider")

        public_source_id = observation.get("public_source_id")
        public_family_id = observation.get("public_source_family_id")
        if public_source_id not in source_families:
            raise ValueError("provider lineage observation references an unknown public source")
        if source_families[public_source_id] != public_family_id:
            raise ValueError("provider lineage public source family does not match evidence")
        if observation.get("provider_independence_status") != "probable_shared_upstream":
            raise ValueError("provider lineage observation must be marked probable_shared_upstream")
        if provider_map.get(public_family_id) != "probable_shared_upstream":
            raise ValueError("probable shared-upstream family status lacks matching provider evidence")

        request_name = observation.get("provider_request_name")
        request_url = observation.get("provider_request_url")
        raw_file = observation.get("provider_raw_file")
        expected_hash = observation.get("provider_raw_sha256")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (request_name, request_url, raw_file, expected_hash)
        ):
            raise ValueError("provider lineage observation needs request name, URL, raw file and SHA-256")
        report_row = report_results.get(request_name)
        if (
            not report_row
            or report_row.get("url") != request_url
            or report_row.get("raw_file") != raw_file
        ):
            raise ValueError("provider lineage request does not match qualification report")
        if (
            report_row.get("http_status") != 200
            or report_row.get("transport_error") is not None
            or report_row.get("validation", {}).get("valid") is not True
        ):
            raise ValueError("provider lineage source response was not a successful validated HTTP response")
        if report_row.get("sha256") != expected_hash:
            raise ValueError("provider lineage SHA-256 does not match qualification report")

        raw_path = (root / raw_file).resolve()
        if raw_path.parent != root or not raw_path.is_file():
            raise ValueError("provider lineage raw file is missing or outside provider artifact directory")
        actual_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError("provider lineage raw file SHA-256 mismatch")
        response = json.loads(raw_path.read_text(encoding="utf-8"))
        event_id = observation.get("provider_event_id")
        matching_events = [
            event for event in response.get("events", []) if event.get("id") == event_id
        ]
        if len(matching_events) != 1:
            raise ValueError("provider lineage event ID is not unique in archived response")
        event = matching_events[0]

        if event.get("customId") != observation.get("provider_custom_id"):
            raise ValueError("provider customId does not match recorded fingerprint")
        tournament = event.get("tournament", {})
        unique_tournament = tournament.get("uniqueTournament", {})
        unique_tournament_id = unique_tournament.get("id")
        if tournament.get("name") != observation.get("provider_tournament_name"):
            raise ValueError("provider tournament name does not match fingerprint")
        if unique_tournament.get("name") != observation.get("provider_unique_tournament_name"):
            raise ValueError("provider uniqueTournament name does not match fingerprint")
        if unique_tournament_id != observation.get("provider_unique_tournament_id"):
            raise ValueError("provider uniqueTournament ID does not match recorded fingerprint")
        if event.get("homeTeam", {}).get("name") != observation.get("home_team_name"):
            raise ValueError("provider lineage home team does not match fixture evidence")
        if event.get("awayTeam", {}).get("name") != observation.get("away_team_name"):
            raise ValueError("provider lineage away team does not match fixture evidence")
        if event.get("startTimestamp") != observation.get("provider_start_timestamp"):
            raise ValueError("provider lineage start timestamp does not match fingerprint")
        actual_kickoff = datetime.fromtimestamp(
            event["startTimestamp"], tz=timezone.utc
        ).isoformat().replace("+00:00", "Z")
        if actual_kickoff != observation.get("expected_kickoff_utc"):
            raise ValueError("provider lineage UTC kickoff does not match expected instant")
        if event.get("roundInfo", {}).get("round") != observation.get("provider_round"):
            raise ValueError("provider lineage round does not match fingerprint")
        required_keys = observation.get("required_provider_event_keys", [])
        if any(key not in event for key in required_keys):
            raise ValueError("provider event is missing required SofaScore-compatible schema keys")

        public_url = observation.get("public_source_url")
        if public_url not in source_urls[public_source_id]:
            raise ValueError("public source URL is not present in matched evidence packet")
        public_custom_id = observation.get("public_source_custom_id")
        if public_url.rstrip("/").split("/")[-1] != public_custom_id:
            raise ValueError("public source URL does not carry the recorded customId")
        if public_custom_id != observation.get("provider_custom_id"):
            raise ValueError("public and provider customIds do not match")
        if observation.get("public_unique_tournament_id") != unique_tournament_id:
            raise ValueError("public and provider uniqueTournament IDs do not match")

        note_fragments = observation.get("required_public_note_fragments", [])
        matched_notes = [
            item.get("observation_note", "")
            for case in packet.get("cases", [])
            for result in case.get("field_results", {}).values()
            for item in result.get("evidence", [])
            if item.get("source_id") == public_source_id and item.get("url") == public_url
        ]
        if not matched_notes or any(
            not any(fragment in note for note in matched_notes)
            for fragment in note_fragments
        ):
            raise ValueError("public source observation notes do not support provider fingerprint")
        evidence_urls = observation.get("evidence_urls", [])
        if request_url not in evidence_urls or public_url not in evidence_urls:
            raise ValueError("provider lineage evidence URLs must include both provider and public source")
        supported_families.add(public_family_id)

    probable_families = {
        family_id
        for family_id, status in provider_map.items()
        if status == "probable_shared_upstream"
    }
    if probable_families != supported_families:
        raise ValueError("probable shared-upstream statuses and provider lineage evidence differ")
    return len(supported_families)


def validate_source_lineage_registry(
    packet: dict[str, Any],
    registry: dict[str, Any],
    provider_artifact_dir: Path | None = None,
) -> dict[str, Any]:
    """Validate public-source relationships and provider-specific fingerprints.

    Probable shared namespaces are not upgraded to verified direct feeds.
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

    probable_shared_upstream_count = _validate_provider_lineage_observations(
        packet, registry, source_families, source_urls, provider_map, provider_artifact_dir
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
        "probable_shared_upstream_count": probable_shared_upstream_count,
        "verified_independent_from_provider_count": 0,
        "provider_independence_status": (
            "mixed_probable_shared_upstream_and_unknown"
            if probable_shared_upstream_count
            else "unknown_for_all_observed_families"
        ),
    }
