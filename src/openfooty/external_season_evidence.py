"""Strict validation for manually reviewed official competition-season evidence.

The packet supplies an explicit canonical competition reference as well as season
evidence. The identity builder still applies conflict, uncertainty, and exact-scope
guards before promoting either entity.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from urllib.parse import urlparse
from typing import Any


ALLOWED_PUBLISHER_TYPES = {
    "league",
    "federation",
    "association",
    "competition_organizer",
}
ALLOWED_COMPETITION_RELATIONSHIPS = {"exact_name", "documented_alias"}


def _packet_hash(value: object) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def canonical_competition_season_id(
    canonical_competition_id: str, season_label: str
) -> str:
    """Return a deterministic internal season key scoped to a canonical competition."""
    if not canonical_competition_id or not season_label.strip():
        raise ValueError("Canonical competition ID and season label are required")
    payload = f"{canonical_competition_id}|{season_label.strip().casefold()}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]
    return f"competition_season:{digest}"


def validate_external_season_evidence(
    packet: dict[str, Any] | None,
    *,
    sample_tournaments: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], str | None]:
    """Validate reviewed official competition and season claims against sample scope."""
    if packet is None:
        return {}, None
    if not isinstance(packet, dict):
        raise ValueError("External season evidence packet must be an object")
    if packet.get("schema_version") != 1:
        raise ValueError("External season evidence schema_version must be 1")
    records = packet.get("evidence")
    if not isinstance(records, list):
        raise ValueError("External season evidence must contain an evidence list")

    accepted: dict[str, dict[str, Any]] = {}
    competition_claims: dict[str, tuple[str, str, str]] = {}
    for index, item in enumerate(records):
        if not isinstance(item, dict):
            raise ValueError(f"External season evidence record {index} must be an object")
        required = (
            "source_native_tournament_id",
            "source_native_competition_id",
            "source_native_tournament_name",
            "source_native_competition_name",
            "canonical_competition_name",
            "competition_relationship",
            "country_alpha2",
            "season_label",
            "publisher_name",
            "publisher_type",
            "source_family_id",
            "source_url",
            "retrieved_at_utc",
            "official_source_verified",
            "review_status",
            "reviewer",
            "reviewed_at_utc",
            "evidence_note",
        )
        missing = [key for key in required if item.get(key) in (None, "")]
        if missing:
            raise ValueError(
                f"External season evidence record {index} missing: {', '.join(missing)}"
            )
        if item["official_source_verified"] is not True:
            raise ValueError("External season evidence must be explicitly reviewed as official")
        if item["review_status"] != "accepted":
            raise ValueError("Only manually accepted external season evidence is permitted")
        if item["publisher_type"] not in ALLOWED_PUBLISHER_TYPES:
            raise ValueError("External season evidence publisher_type is not an allowed official class")
        relationship = str(item["competition_relationship"])
        if relationship not in ALLOWED_COMPETITION_RELATIONSHIPS:
            raise ValueError("External season evidence competition_relationship is invalid")
        if relationship == "exact_name":
            if str(item["source_native_competition_name"]).strip() != str(
                item["canonical_competition_name"]
            ).strip():
                raise ValueError("exact_name competition evidence must use identical names")
        elif not str(item.get("competition_alias_basis", "")).strip():
            raise ValueError("documented_alias competition evidence requires competition_alias_basis")

        url = urlparse(str(item["source_url"]))
        if url.scheme != "https" or not url.netloc:
            raise ValueError("External season evidence source_url must be an HTTPS URL")
        for field in ("retrieved_at_utc", "reviewed_at_utc"):
            try:
                parsed = datetime.fromisoformat(
                    str(item[field]).replace("Z", "+00:00")
                )
            except ValueError as exc:
                raise ValueError(f"External season evidence {field} must be ISO-8601") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError(f"External season evidence {field} must include a timezone")

        native_id = str(item["source_native_tournament_id"]).strip()
        scope = sample_tournaments.get(native_id)
        if scope is None:
            raise ValueError(
                f"External season evidence tournament {native_id} is outside the frozen sample"
            )
        if str(item["country_alpha2"]).upper() != str(scope["country_alpha2"]).upper():
            raise ValueError(
                f"External season evidence country does not match tournament {native_id}"
            )
        if str(item["source_native_competition_id"]) != str(scope["competition_native_id"]):
            raise ValueError(
                f"External season evidence competition does not match tournament {native_id}"
            )
        if str(item["source_native_tournament_name"]) not in scope["tournament_names"]:
            raise ValueError(
                f"External season evidence tournament name does not exactly match {native_id}"
            )
        if str(item["source_native_competition_name"]) not in scope["competition_names"]:
            raise ValueError(
                f"External season evidence competition name does not exactly match {native_id}"
            )
        if native_id in accepted:
            raise ValueError(f"Duplicate external season evidence for tournament {native_id}")

        competition_id = str(item["source_native_competition_id"])
        claim = (
            str(item["canonical_competition_name"]).strip(),
            relationship,
            str(item.get("competition_alias_basis", "")).strip(),
        )
        if competition_id in competition_claims and competition_claims[competition_id] != claim:
            raise ValueError(
                f"Conflicting canonical competition references for native competition {competition_id}"
            )
        competition_claims[competition_id] = claim

        accepted[native_id] = {
            "source_native_tournament_id": native_id,
            "source_native_competition_id": competition_id,
            "source_native_tournament_name": str(item["source_native_tournament_name"]),
            "source_native_competition_name": str(item["source_native_competition_name"]),
            "canonical_competition_name": claim[0],
            "competition_relationship": relationship,
            "competition_alias_basis": claim[2],
            "country_alpha2": str(item["country_alpha2"]).upper(),
            "season_label": str(item["season_label"]).strip(),
            "publisher_name": str(item["publisher_name"]).strip(),
            "publisher_type": str(item["publisher_type"]),
            "source_family_id": str(item["source_family_id"]).strip(),
            "source_url": str(item["source_url"]),
            "retrieved_at_utc": str(item["retrieved_at_utc"]),
            "reviewer": str(item["reviewer"]).strip(),
            "reviewed_at_utc": str(item["reviewed_at_utc"]),
            "evidence_note": str(item["evidence_note"]).strip(),
            # Official season evidence does not prove upstream data independence.
            "independence_status": "unknown",
        }

    return accepted, _packet_hash(packet)
