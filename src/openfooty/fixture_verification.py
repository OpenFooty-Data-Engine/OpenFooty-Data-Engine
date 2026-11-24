"""Offline adjudication and weighted reporting for stratified fixture verification."""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openfooty.replicated_stratified_sample import estimate_field_category_proportion

FIELD_NAMES = (
    "home_team",
    "away_team",
    "competition",
    "country",
    "kickoff_utc",
    "status",
)
FIELD_OUTCOMES = {
    "match",
    "alias_only",
    "mismatch",
    "uncertain",
    "not_found",
    "not_checked",
}
INDEPENDENCE_STATES = {
    "verified_independent",
    "unknown",
    "shared_upstream",
}
PROVIDER_VALUE_KEYS = {
    "home_team": ("home_team_name",),
    "away_team": ("away_team_name",),
    "competition": ("tournament_name", "unique_tournament_name"),
    "country": ("country_name", "country_alpha2"),
    "kickoff_utc": ("kickoff_utc",),
    "status": ("status",),
}
STATUS_ADJUDICATIONS = {
    "played",
    "awarded",
    "walkover",
    "postponed",
    "cancelled",
    "scheduled",
    "live",
    "abandoned",
}

EVENT_CONTEXT_STATES = {
    "same_event",
    "rescheduled_same_event",
    "different_event",
    "insufficient_context",
    "not_assessed",
}


def _parse_aware_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _normalize_event_name(value: object) -> str:
    if not isinstance(value, str):
        return ""
    folded = unicodedata.normalize("NFKD", value.casefold())
    unaccented = "".join(character for character in folded if not unicodedata.combining(character))
    return re.sub(r"[^a-z0-9]+", " ", unaccented).strip()


def _validate_event_context(
    context: object,
    provider_fixture: dict[str, Any],
) -> dict[str, Any]:
    """Derive event identity from source-observed fixture context.

    A changed kickoff is never treated as a reschedule by itself. Explicit
    old/new kickoff linkage and a documented identity basis are required.
    """
    if context is None:
        return {"status": "not_assessed"}
    if (
        isinstance(context, dict)
        and context.get("status") == "not_assessed"
        and set(context).issubset({"status", "reason", "identity_match_basis"})
    ):
        return {"status": "not_assessed"}
    if not isinstance(context, dict):
        raise ValueError("evidence.event_context must be an object")

    allowed = {
        "competition", "home_team", "away_team", "kickoff_utc",
        "rescheduled_from_kickoff_utc", "rescheduled_to_kickoff_utc",
        "event_identity_basis", "competition_alias_basis",
        "home_team_alias_basis", "away_team_alias_basis", "note",
        "status", "reason", "identity_match_basis",
    }
    unknown = set(context) - allowed
    if unknown:
        raise ValueError(
            "evidence.event_context contains unknown fields: "
            + ", ".join(sorted(str(key) for key in unknown))
        )
    for key in (
        "competition", "home_team", "away_team", "event_identity_basis",
        "competition_alias_basis", "home_team_alias_basis", "away_team_alias_basis", "note",
    ):
        value = context.get(key)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"evidence.event_context.{key} must be a non-empty string")
    for key in ("kickoff_utc", "rescheduled_from_kickoff_utc", "rescheduled_to_kickoff_utc"):
        value = context.get(key)
        if value is not None and _parse_aware_timestamp(value) is None:
            raise ValueError(f"evidence.event_context.{key} must be timezone-aware")

    # Derived fields may be present when normalized records are revalidated;
    # discard them and recompute from source-observed fields every time.
    normalized = {
        key: value for key, value in context.items()
        if key not in {"status", "reason", "identity_match_basis"}
    }
    required = ("competition", "home_team", "away_team", "kickoff_utc")
    missing = [key for key in required if not context.get(key)]
    if missing:
        normalized.update({
            "status": "insufficient_context",
            "reason": "missing_source_context:" + ",".join(missing),
        })
        return normalized

    provider_competitions = [
        provider_fixture.get("tournament_name"),
        provider_fixture.get("unique_tournament_name"),
    ]
    provider_competitions = [
        value for value in provider_competitions if isinstance(value, str) and value.strip()
    ]
    provider_home = provider_fixture.get("home_team_name")
    provider_away = provider_fixture.get("away_team_name")
    if not provider_competitions or not provider_home or not provider_away:
        normalized.update({
            "status": "insufficient_context",
            "reason": "provider_fixture_context_incomplete",
        })
        return normalized

    competition_matches = any(
        _normalize_event_name(context["competition"]) == _normalize_event_name(value)
        for value in provider_competitions
    )
    home_matches = _normalize_event_name(context["home_team"]) == _normalize_event_name(provider_home)
    away_matches = _normalize_event_name(context["away_team"]) == _normalize_event_name(provider_away)
    competition_alias = not competition_matches and bool(context.get("competition_alias_basis"))
    home_alias = not home_matches and bool(context.get("home_team_alias_basis"))
    away_alias = not away_matches and bool(context.get("away_team_alias_basis"))
    identity_match_basis = {
        "competition": "documented_alias" if competition_alias else "exact",
        "home_team": "documented_alias" if home_alias else "exact",
        "away_team": "documented_alias" if away_alias else "exact",
    }
    if (
        not competition_matches and not competition_alias
        or not home_matches and not home_alias
        or not away_matches and not away_alias
    ):
        mismatches = []
        if not competition_matches and not competition_alias:
            mismatches.append("competition")
        if not home_matches and not home_alias:
            mismatches.append("home_team_or_order")
        if not away_matches and not away_alias:
            mismatches.append("away_team_or_order")
        normalized.update({
            "status": "different_event",
            "reason": "source_fixture_identity_mismatch:" + ",".join(mismatches),
            "identity_match_basis": identity_match_basis,
        })
        return normalized
    normalized["identity_match_basis"] = identity_match_basis

    provider_kickoff = _parse_aware_timestamp(provider_fixture.get("kickoff_utc"))
    source_kickoff = _parse_aware_timestamp(context["kickoff_utc"])
    if provider_kickoff is None:
        normalized.update({
            "status": "insufficient_context",
            "reason": "provider_kickoff_missing_or_invalid",
        })
        return normalized
    if source_kickoff == provider_kickoff:
        normalized.update({"status": "same_event", "reason": "teams_competition_and_kickoff_match"})
        return normalized

    rescheduled_from = _parse_aware_timestamp(context.get("rescheduled_from_kickoff_utc"))
    rescheduled_to = _parse_aware_timestamp(context.get("rescheduled_to_kickoff_utc"))
    identity_basis = context.get("event_identity_basis")
    if (
        rescheduled_from == provider_kickoff
        and rescheduled_to == source_kickoff
        and isinstance(identity_basis, str)
        and identity_basis.strip()
    ):
        normalized.update({
            "status": "rescheduled_same_event",
            "reason": "explicit_old_new_kickoff_link_and_identity_basis",
        })
        return normalized

    normalized.update({
        "status": "insufficient_context",
        "reason": "kickoff_differs_without_verified_reschedule_link",
    })
    return normalized



def _timestamp_is_aware(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _validate_evidence(
    field_name: str, outcome: str, evidence: object, provider_fixture: dict[str, Any]
) -> list[dict[str, Any]]:
    if not isinstance(evidence, list):
        raise ValueError(f"{field_name}.evidence must be a list")
    if outcome in {"match", "alias_only", "mismatch", "uncertain", "not_found"} and not evidence:
        raise ValueError(f"{field_name} outcome {outcome!r} requires evidence")
    validated = []
    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            raise ValueError(f"{field_name}.evidence[{index}] must be an object")
        required = ("source_id", "source_family_id", "url", "independence_status", "retrieved_at_utc")
        if any(not isinstance(item.get(key), str) or not item[key].strip() for key in required):
            raise ValueError(f"{field_name}.evidence[{index}] is missing required source metadata")
        if not item["url"].startswith(("https://", "http://")):
            raise ValueError(f"{field_name}.evidence[{index}] URL must use HTTP or HTTPS")
        observed_value = item.get("observed_value")
        if not isinstance(observed_value, str) or not observed_value.strip():
            raise ValueError(
                f"{field_name}.evidence[{index}] needs a non-empty observed_value"
            )
        if item["independence_status"] not in INDEPENDENCE_STATES:
            raise ValueError(f"{field_name}.evidence[{index}] has an invalid independence_status")
        if not _timestamp_is_aware(item["retrieved_at_utc"]):
            raise ValueError(f"{field_name}.evidence[{index}] needs a timezone-aware retrieved_at_utc")
        if item["independence_status"] == "verified_independent":
            basis = item.get("independence_basis")
            basis_url = item.get("independence_evidence_url")
            reviewed_at = item.get("independence_reviewed_at_utc")
            if not isinstance(basis, str) or not basis.strip():
                raise ValueError("verified_independent evidence needs an independence_basis")
            if not isinstance(basis_url, str) or not basis_url.startswith(("https://", "http://")):
                raise ValueError("verified_independent evidence needs an independence_evidence_url")
            if not _timestamp_is_aware(reviewed_at):
                raise ValueError("verified_independent evidence needs a timezone-aware independence_reviewed_at_utc")
        published = item.get("published_at_utc")
        if published is not None and not _timestamp_is_aware(published):
            raise ValueError(f"{field_name}.evidence[{index}] published_at_utc must be timezone-aware")
        event_context = _validate_event_context(item.get("event_context"), provider_fixture)
        if outcome in {"match", "alias_only"} and event_context["status"] in {
            "different_event", "insufficient_context"
        }:
            raise ValueError(
                f"{field_name} {outcome} outcome is not allowed for event context "
                f"{event_context['status']}"
            )
        normalized_item = {
            "source_id": item["source_id"],
            "source_family_id": item["source_family_id"],
            "url": item["url"],
            "independence_status": item["independence_status"],
            "retrieved_at_utc": item["retrieved_at_utc"],
            "observed_value": observed_value,
            "event_context": event_context,
        }
        identity_resolution = item.get("identity_resolution")
        if identity_resolution is not None:
            if not isinstance(identity_resolution, dict):
                raise ValueError(
                    f"{field_name}.evidence[{index}] identity_resolution must be an object"
                )
            relationship = identity_resolution.get("relationship")
            canonical_name = identity_resolution.get("canonical_name")
            alias_names = identity_resolution.get("alias_names")
            basis = identity_resolution.get("basis")
            basis_url = identity_resolution.get("basis_url")
            if relationship not in {"documented_alias", "sponsor_alias"}:
                raise ValueError(
                    f"{field_name}.evidence[{index}] has an invalid identity relationship"
                )
            if not isinstance(canonical_name, str) or not canonical_name.strip():
                raise ValueError(
                    f"{field_name}.evidence[{index}] identity_resolution needs canonical_name"
                )
            if not isinstance(alias_names, list) or any(
                not isinstance(alias, str) or not alias.strip()
                for alias in alias_names
            ):
                raise ValueError(
                    f"{field_name}.evidence[{index}] identity_resolution alias_names must be non-empty strings"
                )
            if not isinstance(basis, str) or not basis.strip():
                raise ValueError(
                    f"{field_name}.evidence[{index}] identity_resolution needs a written basis"
                )
            if not isinstance(basis_url, str) or not basis_url.startswith(("https://", "http://")):
                raise ValueError(
                    f"{field_name}.evidence[{index}] identity_resolution needs an HTTP(S) basis_url"
                )
            normalized_item["identity_resolution"] = {
                "relationship": relationship,
                "canonical_name": canonical_name,
                "alias_names": alias_names,
                "basis": basis,
                "basis_url": basis_url,
            }
        upstream_family_id = item.get("upstream_family_id")
        upstream_lineage_status = item.get("upstream_lineage_status")
        upstream_lineage_basis_url = item.get("upstream_lineage_basis_url")
        lineage_fields_present = any(
            value is not None
            for value in (
                upstream_family_id,
                upstream_lineage_status,
                upstream_lineage_basis_url,
            )
        )
        if lineage_fields_present:
            if not isinstance(upstream_family_id, str) or not upstream_family_id.strip():
                raise ValueError("upstream lineage metadata needs upstream_family_id")
            if upstream_lineage_status != "documented_shared_upstream":
                raise ValueError(
                    "upstream lineage metadata needs documented_shared_upstream status"
                )
            if (
                not isinstance(upstream_lineage_basis_url, str)
                or not upstream_lineage_basis_url.startswith("https://")
            ):
                raise ValueError(
                    "upstream lineage metadata needs an HTTPS upstream_lineage_basis_url"
                )
            normalized_item["upstream_family_id"] = upstream_family_id
            normalized_item["upstream_lineage_status"] = upstream_lineage_status
            normalized_item["upstream_lineage_basis_url"] = upstream_lineage_basis_url
        if published is not None:
            normalized_item["published_at_utc"] = published
        observation_note = item.get("observation_note")
        if observation_note is not None:
            if not isinstance(observation_note, str):
                raise ValueError(
                    f"{field_name}.evidence[{index}] observation_note must be a string"
                )
            normalized_item["observation_note"] = observation_note
        for key in ("independence_basis", "independence_evidence_url", "independence_reviewed_at_utc"):
            if key in item:
                normalized_item[key] = item[key]
        validated.append(normalized_item)
    return validated


def validate_records(
    manifest: dict[str, Any],
    records: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    sample = manifest.get("sample")
    if not isinstance(sample, list) or not sample:
        raise ValueError("Manifest must contain a non-empty sample list")
    sample_by_id = {}
    for row in sample:
        event_id = str(row.get("event_id", ""))
        if not event_id or event_id in sample_by_id:
            raise ValueError("Manifest contains a missing or duplicate event_id")
        weight = row.get("design_weight")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
            raise ValueError(f"Manifest event {event_id} has an invalid design_weight")
        sample_by_id[event_id] = row

    records_by_id = {}
    family_independence: dict[str, str] = {}
    source_families: dict[str, str] = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each verification record must be an object")
        event_id = str(record.get("event_id", ""))
        if not event_id or event_id not in sample_by_id:
            raise ValueError(f"Verification record references unknown event_id {event_id!r}")
        if event_id in records_by_id:
            raise ValueError(f"Duplicate verification record for event {event_id}")
        field_results = record.get("field_results", {})
        if not isinstance(field_results, dict):
            raise ValueError(f"Event {event_id} field_results must be an object")
        unexpected_fields = set(field_results) - set(FIELD_NAMES)
        if unexpected_fields:
            names = ", ".join(sorted(str(name) for name in unexpected_fields))
            raise ValueError(f"Event {event_id} field_results contains unknown fields: {names}")
        normalized = {}
        for field_name in FIELD_NAMES:
            result = field_results.get(field_name, {})
            if not isinstance(result, dict):
                raise ValueError(f"Event {event_id} {field_name} result must be an object")
            outcome = result.get("outcome", "not_checked")
            if outcome not in FIELD_OUTCOMES:
                raise ValueError(f"Event {event_id} {field_name} has invalid outcome {outcome!r}")
            evidence = _validate_evidence(
                field_name, outcome, result.get("evidence", []), sample_by_id[event_id]
            )
            adjudication = result.get("adjudication")
            if adjudication is not None:
                if field_name != "status":
                    raise ValueError("adjudication is only valid for the status field")
                if not isinstance(adjudication, str) or adjudication not in STATUS_ADJUDICATIONS:
                    raise ValueError(f"Invalid status adjudication {adjudication!r}")
                if outcome == "not_checked" or not evidence:
                    raise ValueError("status adjudication requires an evidence-backed outcome")
            for item in evidence:
                family = item["source_family_id"]
                source_id = item["source_id"]
                known_family = source_families.setdefault(source_id, family)
                if known_family != family:
                    raise ValueError(
                        f"Source {source_id!r} is assigned to conflicting source families"
                    )
                previous = family_independence.setdefault(family, item["independence_status"])
                if previous != item["independence_status"]:
                    raise ValueError(
                        f"Source family {family!r} has conflicting independence classifications"
                    )
            provider_value = {
                key: sample_by_id[event_id].get(key)
                for key in PROVIDER_VALUE_KEYS[field_name]
            }
            supplied_provider_value = result.get("provider_value", provider_value)
            if supplied_provider_value != provider_value:
                raise ValueError(
                    f"Event {event_id} {field_name} provider_value does not match the private manifest"
                )
            normalized_result = {
                "provider_value": provider_value,
                "outcome": outcome,
                "evidence": evidence,
            }
            if adjudication is not None:
                normalized_result["adjudication"] = adjudication
            normalized[field_name] = normalized_result
        records_by_id[event_id] = {
            "event_id": event_id,
            "field_results": normalized,
        }
    return records_by_id


def _new_field_totals() -> dict[str, Any]:
    return {
        "raw_counts": Counter(),
        "weighted_totals": Counter(),
        "source_families": set(),
        "independent_source_families": set(),
    }


def _summarize_field_totals(totals: dict[str, Any]) -> dict[str, Any]:
    raw = totals["raw_counts"]
    weighted = totals["weighted_totals"]
    raw_decided = sum(raw[key] for key in ("match", "alias_only", "mismatch"))
    weighted_decided = sum(
        weighted[key] for key in ("match", "alias_only", "mismatch")
    )
    return {
        "raw_counts": dict(sorted(raw.items())),
        "raw_decided_count": raw_decided,
        "raw_mismatch_rate": (
            round(raw["mismatch"] / raw_decided, 8) if raw_decided else None
        ),
        "weighted_totals": {
            key: round(value, 6) for key, value in sorted(weighted.items())
        },
        "decided_weight": round(weighted_decided, 6),
        "weighted_exact_match_rate": (
            round(weighted["match"] / weighted_decided, 8)
            if weighted_decided else None
        ),
        "weighted_alias_only_rate": (
            round(weighted["alias_only"] / weighted_decided, 8)
            if weighted_decided else None
        ),
        "weighted_corroboration_rate": (
            round(
                (weighted["match"] + weighted["alias_only"]) / weighted_decided,
                8,
            )
            if weighted_decided else None
        ),
        "weighted_mismatch_rate": (
            round(weighted["mismatch"] / weighted_decided, 8)
            if weighted_decided else None
        ),
        "uncertain_count": raw["uncertain"],
        "not_found_count": raw["not_found"],
        "not_checked_count": raw["not_checked"],
        "uncertain_weight": round(weighted["uncertain"], 6),
        "not_found_weight": round(weighted["not_found"], 6),
        "not_checked_weight": round(weighted["not_checked"], 6),
        "distinct_source_families_seen": len(totals["source_families"]),
        "verified_independent_source_families": len(
            totals["independent_source_families"]
        ),
    }


def _group_sample_rows(sample: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in sample:
        grouped.setdefault(str(row["stratum_id"]), []).append(row)
    return grouped


def build_verification_summary(
    manifest: dict[str, Any],
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    records_by_id = validate_records(manifest, records)
    sample = manifest["sample"]
    raw_state_counts = Counter()
    field_totals = {name: _new_field_totals() for name in FIELD_NAMES}
    stratum_totals: dict[str, dict[str, Any]] = {}
    status_adjudication_counts = Counter()
    status_adjudication_weighted = Counter()
    global_source_families, global_independent_families = set(), set()
    event_context_counts = Counter()

    for sample_row in sample:
        event_id = str(sample_row["event_id"])
        weight = float(sample_row["design_weight"])
        stratum_value = sample_row.get("stratum", {})
        if not isinstance(stratum_value, dict) or not stratum_value:
            raise ValueError(f"Manifest event {event_id} has a missing or invalid stratum")
        stratum_key = json.dumps(
            stratum_value, sort_keys=True, separators=(",", ":")
        )
        stratum_data = stratum_totals.setdefault(
            stratum_key,
            {
                "stratum": stratum_value,
                "sample_count": 0,
                "design_weight_total": 0.0,
                "frame_event_count": sample_row.get("stratum_event_count"),
                "frame_competition_count": sample_row.get("stratum_competition_count"),
                "field_totals": {
                    name: _new_field_totals() for name in FIELD_NAMES
                },
            },
        )
        for key, sample_key in (
            ("frame_event_count", "stratum_event_count"),
            ("frame_competition_count", "stratum_competition_count"),
        ):
            observed_count = sample_row.get(sample_key)
            if stratum_data[key] != observed_count:
                raise ValueError(
                    f"Manifest stratum {stratum_key} has inconsistent {sample_key}"
                )
        stratum_data["sample_count"] += 1
        stratum_data["design_weight_total"] += weight
        record = records_by_id.get(event_id)
        raw_state_counts["recorded" if record else "pending_record"] += 1
        for field_name in FIELD_NAMES:
            result = (
                record["field_results"][field_name]
                if record
                else {"outcome": "not_checked", "evidence": []}
            )
            outcome = result["outcome"]
            totals = field_totals[field_name]
            stratum_field_totals = stratum_data["field_totals"][field_name]
            for field_totals_target in (totals, stratum_field_totals):
                field_totals_target["raw_counts"][outcome] += 1
                field_totals_target["weighted_totals"][outcome] += weight
            if field_name == "status":
                adjudication = result.get("adjudication", "unclassified")
                status_adjudication_counts[adjudication] += 1
                status_adjudication_weighted[adjudication] += weight
            for evidence in result["evidence"]:
                event_context_counts[evidence["event_context"]["status"]] += 1
                family = evidence["source_family_id"]
                for field_totals_target in (totals, stratum_field_totals):
                    field_totals_target["source_families"].add(family)
                    if evidence["independence_status"] == "verified_independent":
                        field_totals_target["independent_source_families"].add(family)
                global_source_families.add(family)
                if evidence["independence_status"] == "verified_independent":
                    global_independent_families.add(family)

    checked_field_outcomes = 0
    fixtures_with_no_checked_fields = 0
    fixtures_with_all_fields_checked = 0
    fixtures_with_some_fields_unchecked = 0
    for sample_row in sample:
        record = records_by_id.get(str(sample_row["event_id"]))
        checked_count = sum(
            record is not None
            and record["field_results"][field_name]["outcome"] != "not_checked"
            for field_name in FIELD_NAMES
        )
        checked_field_outcomes += checked_count
        if checked_count == 0:
            fixtures_with_no_checked_fields += 1
        elif checked_count == len(FIELD_NAMES):
            fixtures_with_all_fields_checked += 1
        else:
            fixtures_with_some_fields_unchecked += 1

    total_field_outcomes = len(sample) * len(FIELD_NAMES)
    field_verification_coverage = {
        "total_field_outcomes": total_field_outcomes,
        "checked_field_outcomes": checked_field_outcomes,
        "not_checked_field_outcomes": total_field_outcomes - checked_field_outcomes,
        "fixtures_with_any_checked_field": (
            len(sample) - fixtures_with_no_checked_fields
        ),
        "fixtures_with_all_fields_checked": fixtures_with_all_fields_checked,
        "fixtures_with_some_fields_unchecked": fixtures_with_some_fields_unchecked,
        "fixtures_with_no_fields_checked": fixtures_with_no_checked_fields,
        "fixtures_with_incomplete_field_verification": (
            len(sample) - fixtures_with_all_fields_checked
        ),
        "note": (
            "pending_fixture_count counts missing verification records only; "
            "this object separately measures field-level completeness."
        ),
    }

    field_summaries = {
        field_name: _summarize_field_totals(totals)
        for field_name, totals in field_totals.items()
    }
    stratum_summaries = [
        {
            "stratum": stratum_data["stratum"],
            "sample_count": stratum_data["sample_count"],
            "frame_event_count": stratum_data["frame_event_count"],
            "frame_competition_count": stratum_data["frame_competition_count"],
            "sampled_event_fraction": (
                round(
                    stratum_data["sample_count"] / stratum_data["frame_event_count"],
                    8,
                )
                if isinstance(stratum_data["frame_event_count"], int)
                and stratum_data["frame_event_count"] > 0
                else None
            ),
            "design_weight_total": round(
                stratum_data["design_weight_total"], 6
            ),
            "field_summaries": {
                field_name: _summarize_field_totals(totals)
                for field_name, totals in stratum_data["field_totals"].items()
            },
        }
        for _, stratum_data in sorted(stratum_totals.items())
    ]

    singleton_strata = sum(
        stratum_data["sample_count"] == 1
        for stratum_data in stratum_totals.values()
    )

    # The replicated Layer 9 manifest carries a stable stratum_id and the
    # full-frame stratum_event_count. Reconstruct n_h from the selected rows;
    # never infer the sample allocation from the legacy one-per-stratum report.
    replicated_design = bool(sample) and all(
        isinstance(row.get("stratum_id"), str)
        and row.get("stratum_id")
        and isinstance(row.get("stratum_event_count"), int)
        and row.get("stratum_event_count") > 0
        for row in sample
    )
    field_category_estimates = None
    design_stratum_counts = None
    if replicated_design:
        sample_counts = Counter(str(row["stratum_id"]) for row in sample)
        design_rows = []
        for row in sample:
            design_row = dict(row)
            design_row["stratum_population_size"] = int(row["stratum_event_count"])
            design_row["stratum_sample_size"] = sample_counts[str(row["stratum_id"])]
            design_rows.append(design_row)

        design = {"sample": design_rows}
        field_category_estimates = {}
        for field_name in FIELD_NAMES:
            outcomes = {}
            for row in sample:
                event_id = str(row["event_id"])
                record = records_by_id.get(event_id)
                outcome = (
                    record["field_results"][field_name]["outcome"]
                    if record is not None else None
                )
                outcomes[event_id] = None if outcome == "not_checked" else outcome

            field_category_estimates[field_name] = {}
            for category in sorted(FIELD_OUTCOMES - {"not_checked"}):
                estimate = estimate_field_category_proportion(
                    design, outcomes, category=category
                )
                # A long list of missing event IDs is already represented by
                # the verification template and coverage report. Keep this
                # summary compact while retaining the exact missing count.
                missing_ids = estimate.pop("missing_event_ids", [])
                if missing_ids:
                    estimate["missing_fixture_count"] = len(missing_ids)
                field_category_estimates[field_name][category] = estimate

        grouped_sample = _group_sample_rows(sample)
        design_stratum_counts = {
            # Matches the builder's count: all strata with at least two draws,
            # including strata where the two draws exhaust the population.
            "replicated_strata_count": sum(
                sample_counts[key] >= 2 for key in grouped_sample
            ),
            "noncensus_replicated_strata_count": sum(
                sample_counts[key] >= 2
                and sample_counts[key] < int(rows[0]["stratum_event_count"])
                for key, rows in grouped_sample.items()
            ),
            "census_strata_count": sum(
                sample_counts[key] == int(rows[0]["stratum_event_count"])
                for key, rows in grouped_sample.items()
            ),
            "singleton_census_strata_count": sum(
                sample_counts[key] == 1 and int(rows[0]["stratum_event_count"]) == 1
                for key, rows in grouped_sample.items()
            ),
            "noncensus_singleton_strata_count": sum(
                sample_counts[key] == 1 and int(rows[0]["stratum_event_count"]) > 1
                for key, rows in grouped_sample.items()
            ),
        }

    summary = {
        "schema_version": 1,
        "report_type": "stratified_fixture_verification_summary",
        "source_id": manifest.get("source_id"),
        "requested_date_utc": manifest.get("requested_date_utc"),
        "frame_sha256": manifest.get("frame_sha256"),
        "sample_count": len(sample),
        "recorded_fixture_count": raw_state_counts["recorded"],
        "pending_fixture_count": raw_state_counts["pending_record"],
        "field_verification_coverage": field_verification_coverage,
        "strata_count": len(stratum_totals),
        "stratum_summaries": stratum_summaries,
        "singleton_strata_count": singleton_strata,
        **(design_stratum_counts or {}),
        "field_summaries": field_summaries,
        "event_context_summary": {
            "evidence_count": sum(event_context_counts.values()),
            "status_counts": dict(sorted(event_context_counts.items())),
            "fixture_identity_eligible_evidence_count": (
                event_context_counts["same_event"] + event_context_counts["rescheduled_same_event"]
            ),
            "note": (
                "Only same_event and explicitly linked rescheduled_same_event evidence is "
                "eligible as event-level corroboration. Different-event and insufficient-context "
                "evidence cannot support match or alias_only field outcomes."
            ),
        },
        **({"field_category_estimates": field_category_estimates} if replicated_design else {}),
        "field_summary_interpretation": (
            "Weighted mismatch rates are descriptive among decided, adjudicated outcomes "
            "(match, alias_only and mismatch); they are not design-based population estimates. "
            "Use field_category_estimates for population inference, which remains not estimable "
            "until every sampled fixture has an adjudicated outcome for that field."
            if replicated_design else
            "Weighted mismatch rates are descriptive among decided, adjudicated outcomes "
            "(match, alias_only and mismatch); they are not population estimates."
        ),
        "status_adjudication_summary": {
            "raw_counts": dict(sorted(status_adjudication_counts.items())),
            "weighted_totals": {
                key: round(value, 6)
                for key, value in sorted(status_adjudication_weighted.items())
            },
            "classified_fixture_count": sum(
                count for key, count in status_adjudication_counts.items()
                if key != "unclassified"
            ),
            "unclassified_fixture_count": status_adjudication_counts["unclassified"],
            "classified_weight": round(
                sum(value for key, value in status_adjudication_weighted.items()
                    if key != "unclassified"), 6
            ),
            "unclassified_weight": round(status_adjudication_weighted["unclassified"], 6),
        },
        "source_families_seen": len(global_source_families),
        "verified_independent_source_families_seen": len(global_independent_families),
        "confidence_interval": (
            {
                "status": (
                    "NOT_ESTIMABLE_INCOMPLETE_FIELD_VERIFICATION"
                    if any(
                        result["status"] != "ESTIMABLE"
                        for field in field_category_estimates.values()
                        for result in field.values()
                    )
                    else "FIELD_SPECIFIC_ESTIMABILITY_REPORTED"
                ),
                "method": "stratified_srswor_with_finite_population_correction",
                "reason": (
                    "Field/category estimates are reported separately. Each requires "
                    "an adjudicated outcome for every sampled fixture in that field; "
                    "not_checked values are treated as missing and are never dropped or imputed."
                ),
                "interval_caveat": (
                    "Any reported interval is an approximate normal interval. Two "
                    "observations per non-census stratum support a within-stratum "
                    "variance calculation but do not guarantee precise estimates or "
                    "nominal interval coverage, especially for rare or highly skewed outcomes."
                ),
            }
            if replicated_design else
            {
                "status": (
                    "NOT_ESTIMABLE_FROM_CURRENT_DESIGN"
                    if singleton_strata
                    else "REQUIRES_DESIGN_BASED_VARIANCE_IMPLEMENTATION"
                ),
                "reason": (
                    "The legacy sample selects one event per non-empty stratum, "
                    "so within-stratum variance cannot be estimated from this sample."
                    if singleton_strata
                    else "No confidence interval is calculated until the design-based variance estimator is implemented."
                ),
            }
        ),
        "interpretation_rules": [
            "Alias-only outcomes are reported separately and are not counted as exact name matches.",
            "Uncertain, not-found and not-checked cases are never counted as matches.",
            "Only source families explicitly marked verified_independent count as independent evidence.",
            "Multiple URLs from one source family count as one evidence family.",
            "Status adjudications (played, awarded, walkover, postponed, cancelled, scheduled, live, abandoned) are summarized separately from field-level match/mismatch outcomes.",
            "Awarded and walkover outcomes are administrative results and do not imply that play occurred at the recorded kickoff.",
            "Weighted mismatch rates use only the decided weight (match + alias_only + mismatch); uncertain and missing evidence weights are reported separately.",
        ],
        "prediction_ready": False,
        "canonical_ingestion": False,
        "model_use_authorized": True,
        "training_use_authorized": True,
        "prediction_use_authorized": True,
        "private_use_permission_basis": "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION",
    }
    return summary


def write_summary(manifest_path: Path, records_path: Path, output_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = json.loads(records_path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Verification records file must contain a JSON array")
    summary = build_verification_summary(manifest, records)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(write_summary(args.manifest, args.records, args.output), indent=2))


if __name__ == "__main__":
    main()
