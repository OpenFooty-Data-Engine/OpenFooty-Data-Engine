"""Build a fixture-focused identity review queue from retained Layer 9 artifacts.

This module is offline-only. It does not resolve identities, create mappings,
or modify the source register or unresolved queue.
"""
from __future__ import annotations

import math
from collections import Counter
from typing import Any

RESOLVED_STATUSES = {"evidence_supported", "alias_resolved"}
HIGH_STATUSES = {"ambiguous", "held_conflict", "held_uncertain"}
MEDIUM_STATUSES = {
    "alias_review",
    "missing_source_identifier",
    "missing_season_metadata",
    "source_metadata_observed_unmapped",
}


def _key(value: object) -> str:
    return str(value).strip() if value not in (None, "") else ""


def _index_entities(
    register: dict[str, Any],
    queue: dict[str, Any],
    entity_type: str,
) -> dict[tuple[str, str, str], dict[str, Any]]:
    """Index one identity type by source, native ID and country scope."""
    indexed: dict[tuple[str, str, str], dict[str, Any]] = {}
    for collection, is_resolved in (
        (register.get("entities", []), True),
        (queue.get("items", []), False),
    ):
        for entry in collection:
            if entry.get("entity_type") != entity_type:
                continue
            native_id = _key(entry.get("source_native_id"))
            source_id = _key(entry.get("source_id"))
            country = entry.get("country_scope")
            country_key = _key(country) if not isinstance(country, list) else "|".join(sorted(map(str, country)))
            if not native_id or not source_id:
                continue
            key = (source_id, native_id, country_key)
            if key in indexed:
                raise ValueError(f"duplicate {entity_type} identity entry for {key}")
            indexed[key] = {
                **entry,
                "_in_register": is_resolved,
            }
    return indexed


def _lookup(
    index: dict[tuple[str, str, str], dict[str, Any]],
    *,
    source_id: str,
    native_id: object,
    country_scope: object = "",
) -> dict[str, Any]:
    native_key = _key(native_id)
    country_key = _key(country_scope)
    if not native_key:
        return {
            "source_native_id": None,
            "resolution_status": "missing_source_identifier",
            "canonical_id": None,
            "reason": "The fixture observation does not contain this source-native identifier.",
        }
    exact = index.get((source_id, native_key, country_key))
    if exact is None:
        # Preserve a held multi-country identity entry when the requested fixture
        # country is one of its explicitly retained candidate scopes.
        candidates = [
            value for (candidate_source, candidate_id, candidate_scope), value in index.items()
            if candidate_source == source_id
            and candidate_id == native_key
            and (
                not candidate_scope
                or not country_key
                or country_key in candidate_scope.split("|")
            )
        ]
        if len(candidates) == 1:
            exact = candidates[0]
        elif len(candidates) > 1:
            return {
                "source_native_id": native_key,
                "resolution_status": "ambiguous",
                "canonical_id": None,
                "reason": "Multiple country-scoped identity entries match this source-native identifier.",
            }
    if exact is None:
        return {
            "source_native_id": native_key,
            "resolution_status": "unverified",
            "canonical_id": None,
            "reason": "No matching identity-register or unresolved-queue entry exists.",
        }
    return {
        "source_native_id": native_key,
        "resolution_status": exact.get("resolution_status", "unverified"),
        "canonical_id": exact.get("canonical_id"),
        "canonical_name": exact.get("canonical_name"),
        "reason": exact.get("reason"),
    }


def _priority(statuses: list[str], gate_ready: bool) -> str:
    if not gate_ready or any(status in HIGH_STATUSES for status in statuses):
        return "high"
    if any(status in MEDIUM_STATUSES for status in statuses):
        return "medium"
    return "low"


def build_fixture_identity_review_queue(
    register: dict[str, Any],
    unresolved_queue: dict[str, Any],
    *,
    generated_at_utc: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Create one fixture-level review record for every retained sampled fixture."""
    if not isinstance(register, dict) or not isinstance(unresolved_queue, dict):
        raise ValueError("identity register and unresolved queue must be JSON objects")
    for field in ("source_id", "frame_sha256", "sample_size"):
        if register.get(field) != unresolved_queue.get(field):
            raise ValueError(f"register and queue {field} values do not match")
    if not isinstance(register.get("entities"), list) or not isinstance(unresolved_queue.get("items"), list):
        raise ValueError("identity register entities and unresolved queue items must be arrays")

    source_id = _key(register.get("source_id"))
    team_index = _index_entities(register, unresolved_queue, "team")
    competition_index = _index_entities(register, unresolved_queue, "competition")
    country_index = _index_entities(register, unresolved_queue, "country")

    status_by_event: dict[str, dict[str, Any]] = {}
    for item in unresolved_queue["items"]:
        if item.get("entity_type") != "fixture_status":
            continue
        event_id = _key(item.get("source_native_id"))
        if not event_id or event_id in status_by_event:
            raise ValueError(f"missing or duplicate fixture-status event ID: {event_id}")
        status_by_event[event_id] = item

    fixtures: list[dict[str, Any]] = []
    seen_event_ids: set[str] = set()
    sources = (
        (register["entities"], "resolved"),
        (unresolved_queue["items"], "unresolved"),
    )
    for collection, source_state in sources:
        for entry in collection:
            if entry.get("entity_type") != "fixture":
                continue
            event_id = _key(entry.get("source_native_id"))
            if not event_id or event_id in seen_event_ids:
                raise ValueError(f"missing or duplicate fixture event ID: {event_id}")
            seen_event_ids.add(event_id)
            original = entry.get("original_observation")
            if not isinstance(original, dict):
                raise ValueError(f"fixture {event_id} is missing its original observation")

            country_id = original.get("country_alpha2") or entry.get("country_scope")
            home = _lookup(
                team_index,
                source_id=source_id,
                native_id=original.get("home_team_id"),
                country_scope=country_id,
            )
            away = _lookup(
                team_index,
                source_id=source_id,
                native_id=original.get("away_team_id"),
                country_scope=country_id,
            )
            competition = _lookup(
                competition_index,
                source_id=source_id,
                native_id=original.get("unique_tournament_id"),
                country_scope=country_id,
            )
            country = _lookup(
                country_index,
                source_id=source_id,
                native_id=country_id,
                country_scope=country_id,
            )
            identity_gate = {
                "home_team": home,
                "away_team": away,
                "competition": competition,
                "country": country,
            }
            gate_ready = all(
                value["resolution_status"] in RESOLVED_STATUSES and value["canonical_id"]
                for value in identity_gate.values()
            )
            identity_status = _key(entry.get("resolution_status")) or "unverified"
            status_item = status_by_event.get(event_id)
            status_outcome = _key(
                entry.get("status_verification_outcome")
                or (status_item or {}).get("status_verification_outcome")
            ) or "not_checked"
            status_review_required = status_outcome not in {"match", "alias_only"}
            statuses = [identity_status] + [
                value["resolution_status"] for value in identity_gate.values()
            ]
            weight = original.get("design_weight")
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight < 0:
                weight = None

            fixtures.append({
                "entity_type": "fixture_identity_review",
                "source_id": source_id,
                "source_native_id": event_id,
                "source_state": source_state,
                "fixture_name": (
                    f"{original.get('home_team_name', '')} vs {original.get('away_team_name', '')}"
                ),
                "competition_name": original.get("unique_tournament_name"),
                "country_alpha2": country_id,
                "kickoff_utc": original.get("kickoff_utc"),
                "design_weight": weight,
                "fixture_resolution_status": identity_status,
                "canonical_fixture_id": entry.get("canonical_id"),
                "identity_gate_ready": gate_ready,
                "identity_gate": identity_gate,
                "review_required": identity_status not in RESOLVED_STATUSES or not gate_ready,
                "review_priority": _priority(statuses, gate_ready),
                "fixture_status": {
                    "outcome": status_outcome,
                    "resolution_status": (
                        (status_item or {}).get("resolution_status")
                        or ("evidence_supported" if status_outcome in {"match", "alias_only"} else "unverified")
                    ),
                    "review_required": status_review_required,
                    "reason": (status_item or {}).get("reason"),
                },
                "kickoff_verification_outcome": entry.get("kickoff_verification_outcome"),
                "identity_field_outcomes": entry.get("identity_field_outcomes", {}),
                "reason": entry.get("reason"),
                "evidence_refs": entry.get("evidence_refs", []),
                "original_observation_sha256": entry.get("original_observation_sha256"),
                "original_observation": original,
            })

    fixtures.sort(key=lambda item: (
        {"high": 0, "medium": 1, "low": 2}[item["review_priority"]],
        item["design_weight"] is None,
        -(item["design_weight"] if item["design_weight"] is not None else 0),
        item["source_native_id"],
    ))
    priority_counts = Counter(item["review_priority"] for item in fixtures)
    status_counts = Counter(item["fixture_resolution_status"] for item in fixtures)
    summary = {
        "source_id": source_id,
        "frame_sha256": register.get("frame_sha256"),
        "sample_size": register.get("sample_size"),
        "fixture_count": len(fixtures),
        "identity_review_required_count": sum(item["review_required"] for item in fixtures),
        "identity_gate_ready_count": sum(item["identity_gate_ready"] for item in fixtures),
        "fixture_status_review_required_count": sum(item["fixture_status"]["review_required"] for item in fixtures),
        "review_priority_counts": dict(sorted(priority_counts.items())),
        "fixture_resolution_status_counts": dict(sorted(status_counts.items())),
        "design_weight_missing_count": sum(item["design_weight"] is None for item in fixtures),
        "provider_requests_attempted": 0,
        "canonical_mappings_created": 0,
        "identity_decisions_made": 0,
        "note": "Design weight is a prioritization aid only; it is not identity evidence or a resolution rule.",
    }
    output = {
        "schema_version": "1.0",
        "queue_type": "fixture_identity_review",
        "generated_at_utc": generated_at_utc or register.get("generated_at_utc"),
        "source_id": source_id,
        "frame_sha256": register.get("frame_sha256"),
        "sample_size": register.get("sample_size"),
        "items": fixtures,
        "summary": summary,
        "guardrails": {
            "offline_only": True,
            "source_register_modified": False,
            "unresolved_identity_queue_modified": False,
            "team_identity_approval_performed": False,
            "fixture_identity_decisions_performed": False,
            "canonical_fixture_mappings_created": 0,
            "provider_requests_attempted": 0,
            "production_writes_performed": 0,
            "model_or_prediction_state_changed": False,
        },
    }
    return output, summary
