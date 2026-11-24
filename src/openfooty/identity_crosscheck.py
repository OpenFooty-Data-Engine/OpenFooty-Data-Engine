"""Build a fast, offline cross-source review queue from retained Layer 9 evidence.

This is a candidate-generation and prioritization tool, not an identity adjudicator.
It never promotes identities or infers source independence.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
import hashlib
import json
import re
import unicodedata
from typing import Any

ELIGIBLE_CONTEXT = {"same_event", "rescheduled_same_event"}
FIELDS = ("home_team", "away_team", "competition", "country", "kickoff_utc", "status")


def normalize_value(value: object) -> str:
    """Normalize display text for comparison without changing source observations."""
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    chars = []
    for char in text:
        if unicodedata.combining(char):
            continue
        chars.append(char if char.isalnum() else " ")
    return " ".join("".join(chars).split())


_TIMEZONE_ABBREVIATIONS = {
    "UTC": 0, "GMT": 0, "WET": 0, "WEST": 1, "BST": 1,
    "CET": 1, "CEST": 2, "EET": 2, "EEST": 3,
    "AEST": 10, "AEDT": 11,
    "ACST": 9.5, "ACDT": 10.5, "NZST": 12, "NZDT": 13,
}


def _utc(value: object) -> datetime | None:
    """Parse only timestamps with an explicit UTC offset or known timezone."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    iso = re.search(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}"
        r"(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})",
        text,
    )
    if iso:
        try:
            return datetime.fromisoformat(
                iso.group(0).replace("Z", "+00:00")
            ).astimezone(timezone.utc)
        except ValueError:
            pass

    date_match = re.search(r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", text)
    time_match = re.search(r"\b(\d{1,2}:\d{2})\s*(AM|PM)?\b", text, re.I)
    if not date_match or not time_match:
        return None
    try:
        date_value = datetime.strptime(date_match.group(1), "%d %B %Y").date()
    except ValueError:
        try:
            date_value = datetime.strptime(date_match.group(1), "%d %b %Y").date()
        except ValueError:
            return None
    time_text = time_match.group(1)
    meridiem = time_match.group(2)
    try:
        parsed_time = datetime.strptime(
            time_text + (f" {meridiem.upper()}" if meridiem else ""),
            "%I:%M %p" if meridiem else "%H:%M",
        ).time()
    except ValueError:
        return None

    offset_match = re.search(
        r"\b(?:UTC|GMT)\s*([+-])\s*(\d{1,2}):?(\d{2})\b",
        text,
        re.I,
    )
    if offset_match:
        minutes = int(offset_match.group(2)) * 60 + int(offset_match.group(3))
        if offset_match.group(1) == "-":
            minutes = -minutes
        zone = timezone(timedelta(minutes=minutes))
    else:
        abbreviation = re.search(
            r"\b(" + "|".join(_TIMEZONE_ABBREVIATIONS) + r")\b",
            text.upper(),
        )
        if not abbreviation:
            return None
        zone = timezone(timedelta(hours=_TIMEZONE_ABBREVIATIONS[abbreviation.group(1)]))
    return datetime.combine(date_value, parsed_time, tzinfo=zone).astimezone(timezone.utc)


def _country_value(value: object) -> str:
    text = str(value or "").strip()
    if "," in text:
        text = text.rsplit(",", 1)[1].strip()
    return normalize_value(text)


def _status_value(value: object) -> str | None:
    normalized = normalize_value(value)
    return {
        "scheduled": "scheduled", "upcoming": "scheduled",
        "notstarted": "scheduled", "not started": "scheduled",
        "postponed": "postponed", "cancelled": "cancelled",
        "canceled": "cancelled", "live": "live", "inplay": "live",
        "in play": "live", "finished": "completed",
        "completed": "completed", "full time": "completed",
        "abandoned": "abandoned", "awarded": "awarded",
    }.get(normalized)


def _field_agreement(field: str, left: object, right: object) -> str:
    if field == "kickoff_utc":
        a, b = _utc(left), _utc(right)
        if a is None or b is None:
            return "not_comparable"
        delta = abs((a - b).total_seconds())
        if delta <= 60:
            return "agree"
        if delta <= 3600:
            return "near_match_review"
        return "conflict"
    if field in {"home_team", "away_team", "competition"}:
        a, b = normalize_value(left), normalize_value(right)
        if not a or not b:
            return "not_comparable"
        return "agree" if a == b else "name_variant_review"
    if field == "country":
        a, b = _country_value(left), _country_value(right)
        if not a or not b:
            return "not_comparable"
        return "agree" if a == b else "country_variant_review"
    if field == "status":
        a, b = _status_value(left), _status_value(right)
        if not a or not b:
            return "not_comparable"
        return "agree" if a == b else "conflict"
    return "not_comparable"


def _evidence_key(item: dict[str, Any]) -> tuple[str, str, str, str]:
    source_id = str(item.get("source_id") or "unknown")
    publisher_family = str(item.get("source_family_id") or f"unresolved:{source_id}")
    lineage_family = str(item.get("upstream_family_id") or publisher_family)
    url = str(item.get("url") or "")
    return lineage_family, source_id, url, publisher_family


def build_crosscheck_report(
    manifest: dict[str, Any],
    records: list[dict[str, Any]],
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    """Rank distinct-source-family evidence pairs for fast manual review.

    Only evidence explicitly tied to the same event or a documented rescheduling
    is compared. Distinct domains/source IDs do not establish independence.
    """
    sample = manifest.get("sample")
    if not isinstance(sample, list) or not isinstance(records, list):
        raise ValueError("Manifest sample and verification records must be lists")
    sample_by_id = {str(row.get("event_id") or ""): row for row in sample}
    records_by_id = {str(row.get("event_id") or ""): row for row in records}
    if "" in sample_by_id or len(sample_by_id) != len(sample):
        raise ValueError("Manifest has missing or duplicate event IDs")
    if set(sample_by_id) != set(records_by_id):
        raise ValueError("Verification records must cover the exact manifest sample")

    pair_events: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"events": {}, "source_ids": defaultdict(set)}
    )
    eligible_observations = 0
    ineligible_observations = 0

    for event_id, record in records_by_id.items():
        field_results = record.get("field_results", {})
        if not isinstance(field_results, dict):
            raise ValueError(f"Field results for {event_id} must be an object")
        for field in FIELDS:
            result = field_results.get(field, {})
            if not isinstance(result, dict):
                continue
            evidence_by_family: dict[str, dict[str, Any]] = {}
            for evidence in result.get("evidence", []):
                if not isinstance(evidence, dict):
                    continue
                context = evidence.get("event_context")
                context_status = (
                    context.get("status") if isinstance(context, dict) else None
                )
                if context_status not in ELIGIBLE_CONTEXT:
                    ineligible_observations += 1
                    continue
                eligible_observations += 1
                family, source_id, url, publisher_family = _evidence_key(evidence)
                current = evidence_by_family.get(family)
                candidate = {
                    "source_family_id": publisher_family,
                    "upstream_family_id": (
                        family if family != publisher_family else None
                    ),
                    "source_id": source_id,
                    "url": url,
                    "observed_value": evidence.get("observed_value"),
                    "independence_status": evidence.get("independence_status", "unknown"),
                    "event_context_status": context_status,
                    "retrieved_at_utc": evidence.get("retrieved_at_utc"),
                    "upstream_lineage_status": evidence.get("upstream_lineage_status"),
                    "upstream_lineage_basis_url": evidence.get("upstream_lineage_basis_url"),
                }
                # Keep one deterministic representative per family and field.
                if current is None or (
                    str(candidate["source_id"]), str(candidate["url"])
                ) < (str(current["source_id"]), str(current["url"])):
                    evidence_by_family[family] = candidate

            for left, right in combinations(
                sorted(evidence_by_family.items()), 2
            ):
                family_a, evidence_a = left
                family_b, evidence_b = right
                pair_key = tuple(sorted((family_a, family_b)))
                pair = pair_events[pair_key]
                event = pair["events"].setdefault(
                    event_id,
                    {
                        "event_id": event_id,
                        "fixture": {
                            key: sample_by_id[event_id].get(key)
                            for key in (
                                "home_team_name",
                                "away_team_name",
                                "unique_tournament_name",
                                "tournament_name",
                                "kickoff_utc",
                                "country_alpha2",
                            )
                        },
                        "fields": {},
                    },
                )
                agreement = _field_agreement(
                    field,
                    evidence_a.get("observed_value"),
                    evidence_b.get("observed_value"),
                )
                event["fields"][field] = {
                    "agreement": agreement,
                    "source_a": evidence_a,
                    "source_b": evidence_b,
                }
                pair["source_ids"][family_a].add(evidence_a["source_id"])
                pair["source_ids"][family_b].add(evidence_b["source_id"])

    ranked_pairs = []
    for (family_a, family_b), data in pair_events.items():
        events = list(data["events"].values())
        agreements = sum(
            field["agreement"] == "agree"
            for event in events
            for field in event["fields"].values()
        )
        conflicts = sum(
            field["agreement"] == "conflict"
            for event in events
            for field in event["fields"].values()
        )
        near_matches = sum(
            field["agreement"] == "near_match_review"
            for event in events
            for field in event["fields"].values()
        )
        name_variants = sum(
            field["agreement"] in {"name_variant_review", "country_variant_review"}
            for event in events
            for field in event["fields"].values()
        )
        statuses = {
            evidence["independence_status"]
            for event in events
            for field in event["fields"].values()
            for evidence in (field["source_a"], field["source_b"])
        }
        independence = (
            "verified_independent"
            if statuses == {"verified_independent"} and family_a != family_b
            else "unknown"
        )
        ranked_pairs.append(
            {
                "source_family_a": family_a,
                "source_family_b": family_b,
                "source_ids_by_family": {
                    key: sorted(values)
                    for key, values in sorted(data["source_ids"].items())
                },
                "independence_status": independence,
                "event_count": len(events),
                "field_comparison_count": agreements + conflicts + near_matches + name_variants,
                "agreements": agreements,
                "conflicts": conflicts,
                "near_matches_requiring_review": near_matches,
                "name_variants_requiring_review": name_variants,
                "priority_score": agreements * 3 + near_matches + name_variants
                - conflicts * 2 + len(events) * 2,
                "review_required": True,
                "promotion_permitted": False,
                "events": sorted(events, key=lambda item: item["event_id"]),
            }
        )

    ranked_pairs.sort(
        key=lambda item: (
            item["independence_status"] != "verified_independent",
            -item["priority_score"],
            -item["event_count"],
            item["source_family_a"],
            item["source_family_b"],
        )
    )
    digest_payload = json.dumps(
        {"manifest": manifest, "records": records},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    independent_pairs = sum(
        item["independence_status"] == "verified_independent"
        for item in ranked_pairs
    )
    return {
        "schema_version": 1,
        "generated_at_utc": generated_at_utc
        or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "algorithm": "indexed_same_event_lineage_family_pairing_v2",
        "lineage_grouping": "upstream_family_id when explicitly documented; otherwise source_family_id",
        "input_sha256": hashlib.sha256(digest_payload).hexdigest(),
        "manifest_sample_count": len(sample),
        "verification_record_count": len(records),
        "eligible_event_context_observations": eligible_observations,
        "ineligible_or_unassessed_observations": ineligible_observations,
        "source_family_pair_count": len(ranked_pairs),
        "verified_independent_pair_count": independent_pairs,
        "candidate_pairs_requiring_lineage_review": sum(
            item["independence_status"] == "unknown" for item in ranked_pairs
        ),
        "automatic_identity_promotions": 0,
        "canonical_ingestion": False,
        "prediction_ready": False,
        "training_use_authorized": True,
        "prediction_use_authorized": True,
        "private_use_permission_basis": "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION",
        "pairs": ranked_pairs,
        "limitations": [
            "Distinct publishers, domains, URLs or source IDs do not prove independent data lineage.",
            "Only same_event and rescheduled_same_event evidence is eligible for pair comparison.",
            "Near kickoff matches and disagreements require review; no automatic corrections are made.",
            "This report prioritizes existing evidence and does not fetch new source data.",
        ],
    }
