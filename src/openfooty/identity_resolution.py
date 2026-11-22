"""Build a private, evidence-backed identity register and unresolved queue.

The builder is offline-only. It never fuzzy-matches names, never invents source
IDs, and never assigns a canonical ID without supporting evidence.
"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from openfooty.external_season_evidence import (
    canonical_competition_season_id,
    validate_external_season_evidence,
)

RESOLVED_OUTCOMES = {"match", "alias_only"}
CONFLICT_OUTCOMES = {"mismatch"}
UNCERTAIN_OUTCOMES = {"uncertain", "not_found"}
ISO_ALPHA2_CODES = frozenset(
    """
    AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ
    BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR
    CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR
    GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU
    ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ
    LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ
    MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF
    PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI
    SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TJ TK TL TM TN TO TR TT
    TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
    """.split()
)
NONSTANDARD_COUNTRY_CODES = {"EN", "NX", "WA", "XK"}


def normalize_identity_name(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    characters = []
    for character in text:
        if unicodedata.combining(character):
            continue
        characters.append(character if character.isalnum() else " ")
    return " ".join("".join(characters).split())


def _json_hash(value: object) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _canonical_id(entity_type: str, scope: str, canonical_name: str) -> str:
    payload = f"{entity_type}|{scope}|{normalize_identity_name(canonical_name)}"
    return f"{entity_type}:{hashlib.sha256(payload.encode('utf-8')).hexdigest()[:20]}"


def _evidence_refs(occurrences: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[tuple[str, ...], dict[str, Any]] = {}
    for occurrence in occurrences:
        for evidence in occurrence.get("evidence", []):
            identity_resolution = evidence.get("identity_resolution")
            event_context = evidence.get("event_context")
            key = (
                str(evidence.get("source_id", "")),
                str(evidence.get("source_family_id", "")),
                str(evidence.get("url", "")),
                str(evidence.get("retrieved_at_utc", "")),
                str(evidence.get("observed_value", "")),
                json.dumps(identity_resolution, ensure_ascii=False, sort_keys=True)
                if isinstance(identity_resolution, dict) else "",
                json.dumps(event_context, ensure_ascii=False, sort_keys=True)
                if isinstance(event_context, dict) else "",
            )
            unique[key] = {
                field: evidence[field]
                for field in (
                    "source_id",
                    "source_family_id",
                    "url",
                    "independence_status",
                    "retrieved_at_utc",
                    "observed_value",
                    "observation_note",
                    "identity_resolution",
                    "event_context",
                    "upstream_family_id",
                    "upstream_lineage_status",
                    "upstream_lineage_basis_url",
                )
                if field in evidence
            }
    return [unique[key] for key in sorted(unique)]


def _queue_priority(status: str) -> str:
    if status in {"ambiguous", "held_conflict"}:
        return "high"
    if status in {
        "alias_review",
        "held_uncertain",
        "missing_source_identifier",
        "missing_season_metadata",
        "source_metadata_observed_unmapped",
    }:
        return "medium"
    return "low"


def _entity_entry(
    *,
    entity_type: str,
    source_id: str,
    source_native_id: object,
    source_native_names: list[str],
    country_codes: list[str],
    occurrences: list[dict[str, Any]],
    scope: str = "",
) -> dict[str, Any]:
    native_names = sorted({name.strip() for name in source_native_names if name.strip()})
    countries = sorted({code.upper() for code in country_codes if code})
    outcomes = [str(item.get("outcome", "not_checked")) for item in occurrences]
    evidence_values = [
        str(evidence.get("observed_value", "")).strip()
        for item in occurrences
        if item.get("outcome") in RESOLVED_OUTCOMES
        for evidence in item.get("evidence", [])
        if str(evidence.get("observed_value", "")).strip()
    ]
    normalized_candidates = {
        normalize_identity_name(value): value for value in evidence_values
    }
    candidates = [normalized_candidates[key] for key in sorted(normalized_candidates)]
    refs = _evidence_refs(occurrences)
    original_observations = [
        item["original_observation"] for item in occurrences
        if "original_observation" in item
    ]
    explicit_claims: list[dict[str, Any]] = []
    malformed_explicit_claim = False
    context_ineligible_explicit_claim = False
    for occurrence in occurrences:
        if occurrence.get("outcome") not in RESOLVED_OUTCOMES:
            continue
        for evidence in occurrence.get("evidence", []):
            claim = evidence.get("identity_resolution")
            if claim is None:
                continue
            if not isinstance(claim, dict):
                malformed_explicit_claim = True
                continue
            context = evidence.get("event_context", {})
            if not isinstance(context, dict) or context.get("status") not in {
                "same_event", "rescheduled_same_event"
            }:
                context_ineligible_explicit_claim = True
                continue
            relationship = str(claim.get("relationship", "")).strip()
            canonical = str(claim.get("canonical_name", "")).strip()
            aliases = claim.get("alias_names", [])
            basis = str(claim.get("basis", "")).strip()
            if (
                relationship not in {"documented_alias", "sponsor_alias"}
                or not canonical
                or not isinstance(aliases, list)
                or not basis
            ):
                malformed_explicit_claim = True
                continue
            explicit_claims.append(claim)

    status = "unverified"
    canonical_name = None
    canonical_id = None
    alias_names: list[str] = []
    reason = "No supporting evidence has been recorded for this source-native identity."

    if not source_native_id:
        status = "missing_source_identifier"
        reason = "The source-native entity identifier is absent from the retained observation."
    elif any(outcome in CONFLICT_OUTCOMES for outcome in outcomes):
        status = "held_conflict"
        reason = "At least one evidence record reports a confirmed identity mismatch."
    elif any(outcome in UNCERTAIN_OUTCOMES for outcome in outcomes) or context_ineligible_explicit_claim:
        status = "held_uncertain"
        reason = "At least one evidence record is uncertain or its explicit alias claim lacks same-event/rescheduled-event context."
    elif malformed_explicit_claim:
        status = "ambiguous"
        reason = "An explicit identity claim is malformed or lacks a documented relationship and basis."
    elif explicit_claims:
        canonical_values = sorted({
            str(claim["canonical_name"]).strip()
            for claim in explicit_claims
        })
        canonical_norms = {normalize_identity_name(value) for value in canonical_values}
        declared_aliases = sorted({
            str(alias).strip()
            for claim in explicit_claims
            for alias in claim.get("alias_names", [])
            if str(alias).strip()
        })
        declared_alias_norms = {normalize_identity_name(value) for value in declared_aliases}
        observed_names = native_names + evidence_values
        canonical_norm = next(iter(canonical_norms)) if len(canonical_norms) == 1 else ""
        uncovered_names = [
            value for value in observed_names
            if normalize_identity_name(value) != canonical_norm
            and normalize_identity_name(value) not in declared_alias_norms
        ]
        if len(canonical_norms) != 1 or len(countries) > 1 or uncovered_names:
            status = "ambiguous"
            reason = (
                "Explicit documented-alias claims conflict or fail to cover every "
                "source-native/evidence name; no mapping was promoted."
            )
        else:
            canonical_name = canonical_values[0]
            alias_names = sorted({
                value for value in declared_aliases + observed_names
                if normalize_identity_name(value) != canonical_norm
            })
            status = "alias_resolved" if alias_names else "evidence_supported"
            reason = (
                "A documented alias mapping is supported by same-event evidence; "
                "all retained source-native and observed names are traceable to one canonical identity."
            )
    elif len(native_names) > 1 or len(countries) > 1 or len(candidates) > 1:
        status = "ambiguous"
        reason = (
            "The same source-native identifier has conflicting names, country scopes, "
            "or independently observed canonical-name candidates; no mapping was promoted."
        )
    elif any(outcome == "alias_only" for outcome in outcomes):
        if len(candidates) == 1:
            status = "alias_resolved"
            canonical_name = candidates[0]
            reason = "A documented alias is supported by retained evidence; the mapping remains traceable."
        else:
            status = "alias_review"
            reason = "An alias outcome exists but no single canonical-name candidate is available."
    elif any(outcome == "match" for outcome in outcomes) and len(candidates) == 1:
        status = "evidence_supported"
        canonical_name = candidates[0]
        reason = "An exact identity match is supported by retained source evidence."
    else:
        status = "unverified"

    if entity_type == "country":
        code = str(source_native_id or "").upper()
        alias_names = sorted(set(native_names + evidence_values))
        has_conflict = any(outcome in CONFLICT_OUTCOMES for outcome in outcomes)
        has_uncertainty = any(outcome in UNCERTAIN_OUTCOMES for outcome in outcomes)
        has_evidence = any(outcome in RESOLVED_OUTCOMES for outcome in outcomes)
        if code in ISO_ALPHA2_CODES and not has_conflict and not has_uncertainty and has_evidence:
            status = (
                "evidence_supported"
                if any(outcome == "match" for outcome in outcomes)
                else "alias_resolved"
            )
            canonical_name = (
                native_names[0] if native_names
                else candidates[0] if candidates
                else code
            )
            canonical_id = f"country:{code}"
            reason = (
                "The source-native code is a valid ISO 3166-1 alpha-2 identifier; "
                "name variants are retained as aliases and the code is the canonical key."
            )
        elif code and code not in ISO_ALPHA2_CODES and not has_conflict and not has_uncertainty and has_evidence:
            status = "alias_review"
            canonical_name = None
            canonical_id = None
            if code in NONSTANDARD_COUNTRY_CODES:
                reason = (
                    f"The provider country code {code} is non-standard; an explicit "
                    "subdivision or country crosswalk is required before promotion."
                )
            else:
                reason = (
                    f"The provider country code {code} is not in the ISO alpha-2 "
                    "allowlist; an explicit country crosswalk is required before promotion."
                )
        elif not code:
            status = "missing_source_identifier"
            canonical_name = None
            canonical_id = None
            reason = "The provider country code is missing."
        elif has_conflict:
            status = "held_conflict"
            canonical_name = None
            canonical_id = None
            reason = "At least one country observation reports a confirmed mismatch."
        elif has_uncertainty:
            status = "held_uncertain"
            canonical_name = None
            canonical_id = None
            reason = "Country evidence is uncertain or could not find an authoritative match."
        else:
            status = "unverified"
            canonical_name = None
            canonical_id = None
            reason = "No evidence-backed country-code mapping is available."

    if status in {"evidence_supported", "alias_resolved"} and canonical_name and not canonical_id:
        country_scope = countries[0] if countries else scope
        canonical_id = _canonical_id(entity_type, country_scope, canonical_name)

    observation_hash = _json_hash(original_observations)
    return {
        "entity_type": entity_type,
        "source_id": source_id,
        "source_native_id": str(source_native_id) if source_native_id else None,
        "source_native_name": native_names[0] if len(native_names) == 1 else native_names,
        "country_scope": countries[0] if len(countries) == 1 else countries,
        "canonical_id": canonical_id,
        "canonical_name": canonical_name,
        "alias_names": alias_names,
        "resolution_status": status,
        "reason": reason,
        "evidence_refs": refs,
        "original_observation_sha256": observation_hash,
        "original_observations": original_observations,
    }


def _queue_item(entry: dict[str, Any]) -> dict[str, Any]:
    item = dict(entry)
    item["priority"] = _queue_priority(entry["resolution_status"])
    item["queue_status"] = "open"
    return item


def _validated_probe_season_metadata(
    probe_state: dict[str, Any] | None,
    *,
    source_id: str,
    sample_tournament_ids: set[str],
    manifest: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], str | None, list[dict[str, Any]]]:
    """Validate same-provider season observations without canonicalizing them."""
    if probe_state is None:
        return {}, None, []
    if not isinstance(probe_state, dict):
        raise ValueError("Probe state must be a JSON object")
    if probe_state.get("schema_version") != 1:
        raise ValueError("Probe state schema_version must be 1")
    if probe_state.get("lineage_verified") is not True:
        raise ValueError("Probe state sample lineage has not been verified")
    expected_source_run_id = str(manifest.get("source_run_id", ""))
    expected_frame_sha256 = str(manifest.get("frame_sha256", ""))
    if not expected_source_run_id or not expected_frame_sha256:
        raise ValueError("Target manifest lacks source_run_id or frame_sha256")
    if str(probe_state.get("source_run_id", "")) != expected_source_run_id:
        raise ValueError("Probe state source_run_id does not match target manifest")
    if str(probe_state.get("frame_sha256", "")) != expected_frame_sha256:
        raise ValueError("Probe state frame_sha256 does not match target manifest")

    metadata_by_tournament = probe_state.get("season_metadata_by_tournament_id", {})
    resolved_ids = probe_state.get("resolved_season_tournament_ids", [])
    if not isinstance(metadata_by_tournament, dict):
        raise ValueError("Probe state season_metadata_by_tournament_id must be an object")
    if not isinstance(resolved_ids, list):
        raise ValueError("Probe state resolved_season_tournament_ids must be a list")

    normalized_resolved = {str(value) for value in resolved_ids}
    normalized_metadata: dict[str, dict[str, Any]] = {}
    for raw_key, raw_metadata in metadata_by_tournament.items():
        key = str(raw_key).strip()
        if not key:
            raise ValueError("Probe state contains an empty tournament ID key")
        if not isinstance(raw_metadata, dict):
            raise ValueError(f"Probe metadata for tournament {key} must be an object")
        if str(raw_metadata.get("tournament_id", "")).strip() != key:
            raise ValueError(
                f"Probe metadata tournament_id does not match mapping key {key}"
            )
        if raw_metadata.get("season_id") in (None, ""):
            raise ValueError(f"Probe metadata for tournament {key} has no season_id")
        if key not in normalized_resolved:
            raise ValueError(
                f"Probe metadata for tournament {key} is absent from resolved_season_tournament_ids"
            )
        if not raw_metadata.get("event_id") or not raw_metadata.get("retrieved_at_utc"):
            raise ValueError(
                f"Probe metadata for tournament {key} lacks event_id or retrieved_at_utc"
            )
        normalized_metadata[key] = dict(raw_metadata)

    if normalized_metadata and (
        source_id != "sportsapipro" or probe_state.get("source_id") != "sportsapipro"
    ):
        raise ValueError(
            "Non-empty probe season metadata is accepted only for source_id sportsapipro"
        )

    unmatched = [
        {
            "tournament_id": key,
            "season_id": value.get("season_id"),
            "event_id": value.get("event_id"),
        }
        for key, value in sorted(normalized_metadata.items())
        if key not in sample_tournament_ids
    ]
    return normalized_metadata, _json_hash(probe_state), unmatched


def build_identity_resolution_outputs(
    manifest: dict[str, Any],
    records: list[dict[str, Any]],
    *,
    generated_at_utc: str | None = None,
    probe_state: dict[str, Any] | None = None,
    external_season_evidence: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Return a resolved register, unresolved queue and compact summary."""
    sample = manifest.get("sample")
    if not isinstance(sample, list) or not sample:
        raise ValueError("Manifest must contain a non-empty sample list")
    if not isinstance(records, list):
        raise ValueError("Verification records must be a list")

    sample_by_id = {str(row.get("event_id", "")): row for row in sample}
    if "" in sample_by_id or len(sample_by_id) != len(sample):
        raise ValueError("Manifest has a missing or duplicate event_id")
    records_by_id = {str(row.get("event_id", "")): row for row in records}
    if "" in records_by_id or len(records_by_id) != len(records):
        raise ValueError("Verification records have a missing or duplicate event_id")
    if set(records_by_id) != set(sample_by_id):
        raise ValueError("Verification records must cover the exact manifest sample")

    source_id = str(manifest.get("source_id", "unknown"))
    sample_tournament_ids = {
        str(row.get("tournament_id"))
        for row in sample
        if row.get("tournament_id") not in (None, "")
    }
    probe_season_metadata, probe_state_sha256, unmatched_probe_metadata = (
        _validated_probe_season_metadata(
            probe_state,
            source_id=source_id,
            sample_tournament_ids=sample_tournament_ids,
            manifest=manifest,
        )
    )
    team_occurrences: dict[str, list[dict[str, Any]]] = defaultdict(list)
    competition_occurrences: dict[str, list[dict[str, Any]]] = defaultdict(list)
    country_occurrences: dict[str, list[dict[str, Any]]] = defaultdict(list)
    competition_seasons: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for event_id, original in sample_by_id.items():
        record = records_by_id[event_id]
        fields = record.get("field_results", {})
        for side in ("home", "away"):
            field_name = f"{side}_team"
            field_result = fields.get(field_name, {})
            native_id = original.get(f"{side}_team_id")
            occurrence = {
                "outcome": field_result.get("outcome", "not_checked"),
                "evidence": field_result.get("evidence", []),
                "source_native_name": original.get(f"{side}_team_name", ""),
                "country_alpha2": original.get("country_alpha2", ""),
                "event_id": event_id,
                "original_observation": original,
            }
            team_occurrences[str(native_id or "")].append(occurrence)

        competition_id = str(original.get("unique_tournament_id") or "")
        competition_field = fields.get("competition", {})
        competition_occurrences[competition_id].append({
            "outcome": competition_field.get("outcome", "not_checked"),
            "evidence": competition_field.get("evidence", []),
            "source_native_name": original.get("unique_tournament_name")
            or original.get("tournament_name", ""),
            "country_alpha2": original.get("country_alpha2", ""),
            "event_id": event_id,
            "original_observation": original,
        })

        country_id = str(original.get("country_alpha2") or "")
        country_field = fields.get("country", {})
        country_occurrences[country_id].append({
            "outcome": country_field.get("outcome", "not_checked"),
            "evidence": country_field.get("evidence", []),
            "source_native_name": original.get("country_name", ""),
            "country_alpha2": country_id,
            "event_id": event_id,
            "original_observation": original,
        })

        season_scope_id = str(original.get("tournament_id") or "")
        competition_seasons[season_scope_id].append(original)

    register_entities: list[dict[str, Any]] = []
    queue_items: list[dict[str, Any]] = []
    team_map: dict[tuple[str, str], dict[str, Any]] = {}
    competition_map: dict[str, dict[str, Any]] = {}
    country_map: dict[str, dict[str, Any]] = {}

    for native_id, occurrences in sorted(team_occurrences.items()):
        names = [str(item.get("source_native_name", "")) for item in occurrences]
        countries = [str(item.get("country_alpha2", "")) for item in occurrences]
        entry = _entity_entry(
            entity_type="team",
            source_id=source_id,
            source_native_id=native_id,
            source_native_names=names,
            country_codes=countries,
            occurrences=occurrences,
        )
        if entry["resolution_status"] in {"evidence_supported", "alias_resolved"}:
            register_entities.append(entry)
            country = entry["country_scope"]
            team_map[(native_id, str(country))] = entry
        else:
            queue_items.append(_queue_item(entry))

    for native_id, occurrences in sorted(competition_occurrences.items()):
        names = [str(item.get("source_native_name", "")) for item in occurrences]
        countries = [str(item.get("country_alpha2", "")) for item in occurrences]
        entry = _entity_entry(
            entity_type="competition",
            source_id=source_id,
            source_native_id=native_id,
            source_native_names=names,
            country_codes=countries,
            occurrences=occurrences,
        )
        if entry["resolution_status"] in {"evidence_supported", "alias_resolved"}:
            register_entities.append(entry)
            competition_map[native_id] = entry
        else:
            queue_items.append(_queue_item(entry))

    for native_id, occurrences in sorted(country_occurrences.items()):
        names = [str(item.get("source_native_name", "")) for item in occurrences]
        entry = _entity_entry(
            entity_type="country",
            source_id=source_id,
            source_native_id=native_id,
            source_native_names=names,
            country_codes=[native_id],
            occurrences=occurrences,
            scope=native_id,
        )
        if entry["resolution_status"] in {"evidence_supported", "alias_resolved"}:
            entry["canonical_id"] = f"country:{native_id.upper()}"
            register_entities.append(entry)
            country_map[native_id] = entry
        else:
            queue_items.append(_queue_item(entry))

    sample_tournaments = {}
    for native_id, observations in competition_seasons.items():
        if not native_id:
            continue
        first_observation = observations[0]
        sample_tournaments[native_id] = {
            "country_alpha2": str(first_observation.get("country_alpha2") or ""),
            "competition_native_id": str(first_observation.get("unique_tournament_id") or ""),
            "tournament_names": sorted({
                str(item.get("tournament_name") or "")
                for item in observations
                if str(item.get("tournament_name") or "")
            }),
            "competition_names": sorted({
                str(item.get("unique_tournament_name") or "")
                for item in observations
                if str(item.get("unique_tournament_name") or "")
            }),
        }
    external_season_metadata, external_season_evidence_sha256 = (
        validate_external_season_evidence(
            external_season_evidence,
            sample_tournaments=sample_tournaments,
        )
    )

    # An accepted official season packet may also supply the explicit canonical
    # competition reference. Promote that parent only when no conflicting or uncertain
    # competition evidence exists and every retained native name/scope matches.
    external_competition_claims = {}
    for metadata in external_season_metadata.values():
        competition_id = metadata["source_native_competition_id"]
        external_competition_claims.setdefault(competition_id, metadata)

    for competition_id, metadata in sorted(external_competition_claims.items()):
        existing = competition_map.get(competition_id)
        if existing is not None:
            if (
                existing.get("canonical_name") == metadata["canonical_competition_name"]
                and str(existing.get("country_scope") or "").upper()
                == metadata["country_alpha2"]
            ):
                continue
            # Never replace an existing, differently resolved canonical competition.
            continue

        occurrences = competition_occurrences.get(competition_id, [])
        if not occurrences:
            continue
        outcomes = [str(item.get("outcome", "not_checked")) for item in occurrences]
        if any(outcome in CONFLICT_OUTCOMES for outcome in outcomes):
            continue
        if any(outcome in UNCERTAIN_OUTCOMES for outcome in outcomes):
            continue

        native_names = sorted({
            str(item.get("source_native_name", "")).strip()
            for item in occurrences
            if str(item.get("source_native_name", "")).strip()
        })
        country_scopes = sorted({
            str(item.get("country_alpha2", "")).upper()
            for item in occurrences
            if str(item.get("country_alpha2", ""))
        })
        if native_names != [metadata["source_native_competition_name"]]:
            continue
        if country_scopes != [metadata["country_alpha2"]]:
            continue

        canonical_name = metadata["canonical_competition_name"]
        allowed_values = {canonical_name, metadata["source_native_competition_name"]}
        observed_values = [
            str(evidence.get("observed_value", "")).strip()
            for occurrence in occurrences
            if occurrence.get("outcome") in RESOLVED_OUTCOMES
            for evidence in occurrence.get("evidence", [])
            if str(evidence.get("observed_value", "")).strip()
        ]
        if any(value not in allowed_values for value in observed_values):
            continue

        is_alias = metadata["competition_relationship"] == "documented_alias"
        original_observations = [
            item["original_observation"]
            for item in occurrences
            if "original_observation" in item
        ]
        competition_entry = {
            "entity_type": "competition",
            "source_id": source_id,
            "source_native_id": competition_id,
            "source_native_name": native_names[0],
            "country_scope": metadata["country_alpha2"],
            "canonical_id": _canonical_id(
                "competition", metadata["country_alpha2"], canonical_name
            ),
            "canonical_name": canonical_name,
            "alias_names": (
                [metadata["source_native_competition_name"]]
                if is_alias and metadata["source_native_competition_name"] != canonical_name
                else []
            ),
            "resolution_status": "alias_resolved" if is_alias else "evidence_supported",
            "reason": (
                "A manually reviewed official competition-season source explicitly "
                "supports this canonical competition reference and exact source scope."
            ),
            "evidence_refs": [{
                "source_id": "external_official_season",
                "source_family_id": metadata["source_family_id"],
                "url": metadata["source_url"],
                "independence_status": "unknown",
                "retrieved_at_utc": metadata["retrieved_at_utc"],
                "observed_value": canonical_name,
                "observation_note": metadata["evidence_note"],
                "publisher_name": metadata["publisher_name"],
                "publisher_type": metadata["publisher_type"],
                "official_source_verified": True,
                "competition_alias_basis": metadata["competition_alias_basis"],
            }],
            "original_observation_sha256": _json_hash(original_observations),
            "original_observations": original_observations,
        }
        register_entities.append(competition_entry)
        competition_map[competition_id] = competition_entry
        queue_items = [
            item for item in queue_items
            if not (
                item.get("entity_type") == "competition"
                and str(item.get("source_native_id")) == competition_id
            )
        ]

    # The sample contains tournament IDs but no explicit season_id or season label.
    # Preserve each season-scoped tournament ID in the queue rather than infer a season.
    for native_id, observations in sorted(competition_seasons.items()):
        if not native_id:
            continue
        first = observations[0]
        season_entry = {
            "entity_type": "competition_season",
            "source_id": source_id,
            "source_native_id": native_id,
            "source_native_name": first.get("tournament_name"),
            "country_scope": first.get("country_alpha2"),
            "canonical_id": None,
            "canonical_name": None,
            "resolution_status": "missing_season_metadata",
            "reason": (
                "The retained sample exposes tournament_id but no explicit season_id "
                "or season label; the competition-season crosswalk must remain unresolved."
            ),
            "evidence_refs": [],
            "original_observation_sha256": _json_hash(observations),
            "original_observations": observations,
        }
        external_metadata = external_season_metadata.get(native_id)
        if external_metadata is not None:
            competition = competition_map.get(
                external_metadata["source_native_competition_id"]
            )
            competition_country_matches = (
                competition is not None
                and str(competition.get("country_scope") or "").upper()
                == str(external_metadata["country_alpha2"]).upper()
                and competition.get("canonical_name")
                == external_metadata["canonical_competition_name"]
            )
            if competition is not None and competition_country_matches:
                canonical_id = canonical_competition_season_id(
                    competition["canonical_id"],
                    external_metadata["season_label"],
                )
                season_entry.update({
                    "canonical_id": canonical_id,
                    "canonical_name": external_metadata["season_label"],
                    "resolution_status": "evidence_supported",
                    "reason": (
                        "A manually reviewed official competition-season record "
                        "explicitly covers this exact source-native tournament, country "
                        "and season; the canonical competition reference is explicitly evidence-supported."
                    ),
                    "canonical_mapping_status": "evidence_supported",
                    "evidence_refs": [{
                        "source_id": "external_official_season",
                        "source_family_id": external_metadata["source_family_id"],
                        "url": external_metadata["source_url"],
                        "independence_status": "unknown",
                        "retrieved_at_utc": external_metadata["retrieved_at_utc"],
                        "observed_value": external_metadata["season_label"],
                        "observation_note": external_metadata["evidence_note"],
                        "publisher_name": external_metadata["publisher_name"],
                        "publisher_type": external_metadata["publisher_type"],
                        "official_source_verified": True,
                    }],
                    "source_metadata": {
                        "provenance_class": "external_official_competition_season",
                        **external_metadata,
                        "canonical_competition_id": competition["canonical_id"],
                    },
                })
            else:
                season_entry.update({
                    "resolution_status": "source_metadata_observed_unmapped",
                    "reason": (
                        "Official season evidence passed schema and exact source-scope "
                        "checks, but the canonical competition identity is not evidence-supported "
                        "in the exact country scope; no season mapping was promoted."
                    ),
                    "canonical_mapping_status": "unresolved",
                    "source_metadata": {
                        "provenance_class": "external_official_competition_season",
                        **external_metadata,
                    },
                })
        observed_metadata = probe_season_metadata.get(native_id)
        if external_metadata is None and observed_metadata is not None:
            season_entry.update({
                "resolution_status": "source_metadata_observed_unmapped",
                "reason": (
                    "Season metadata was observed in a SportsAPI Pro match-detail response. "
                    "This is same-provider metadata, not independent corroboration, and it "
                    "does not establish a canonical cross-source season mapping."
                ),
                "canonical_mapping_status": "unresolved",
                "source_metadata": {
                    "provenance_class": "same_provider_metadata",
                    "source_id": "sportsapipro",
                    "source_native_tournament_id": native_id,
                    "source_native_season_id": str(observed_metadata["season_id"]),
                    "season_name": observed_metadata.get("season_name"),
                    "season_year": observed_metadata.get("season_year"),
                    "unique_tournament_id": observed_metadata.get("unique_tournament_id"),
                    "event_id": str(observed_metadata["event_id"]),
                    "retrieved_at_utc": observed_metadata["retrieved_at_utc"],
                },
            })
        if season_entry["resolution_status"] == "evidence_supported":
            register_entities.append(season_entry)
        else:
            queue_items.append(_queue_item(season_entry))

    for event_id, original in sorted(sample_by_id.items()):
        record = records_by_id[event_id]
        fields = record.get("field_results", {})
        home_id = str(original.get("home_team_id") or "")
        away_id = str(original.get("away_team_id") or "")
        competition_id = str(original.get("unique_tournament_id") or "")
        country_id = str(original.get("country_alpha2") or "")
        home = team_map.get((home_id, country_id))
        away = team_map.get((away_id, country_id))
        competition = competition_map.get(competition_id)
        country = country_map.get(country_id)
        kickoff_outcome = fields.get("kickoff_utc", {}).get("outcome", "not_checked")
        identity_outcomes = [
            fields.get(name, {}).get("outcome", "not_checked")
            for name in ("home_team", "away_team", "competition", "country")
        ]
        status_outcome = fields.get("status", {}).get("outcome", "not_checked")
        evidence = [
            occurrence
            for name in ("home_team", "away_team", "competition", "country", "kickoff_utc", "status")
            for occurrence in [{
                "outcome": fields.get(name, {}).get("outcome", "not_checked"),
                "evidence": fields.get(name, {}).get("evidence", []),
            }]
        ]
        evidence_refs = _evidence_refs(evidence)
        canonical_fixture_id = None
        resolution_status = "unverified"
        reason = "No complete evidence-backed team, competition, country and kickoff crosswalk exists."

        if any(outcome == "mismatch" for outcome in identity_outcomes) or kickoff_outcome == "mismatch":
            resolution_status = "held_conflict"
            reason = "At least one required fixture-identity field has a confirmed mismatch."
        elif any(outcome in UNCERTAIN_OUTCOMES for outcome in identity_outcomes) or kickoff_outcome in UNCERTAIN_OUTCOMES:
            resolution_status = "held_uncertain"
            reason = "At least one required fixture-identity field is uncertain or not found."
        elif (
            home and away and competition and country
            and all(outcome in RESOLVED_OUTCOMES for outcome in identity_outcomes)
            and kickoff_outcome == "match"
        ):
            canonical_fixture_id = _canonical_id(
                "fixture",
                str(competition["canonical_id"]),
                "|".join([
                    str(home["canonical_id"]),
                    str(away["canonical_id"]),
                    str(competition["canonical_id"]),
                    str(original.get("kickoff_utc", "")),
                ]),
            )
            resolution_status = "evidence_supported"
            reason = "Ordered teams, competition, country and UTC kickoff have evidence-backed identity mappings."
        elif any(outcome == "alias_only" for outcome in identity_outcomes):
            resolution_status = "alias_review"
            reason = "One or more identity fields rely on alias-only evidence and lack a completed canonical crosswalk."
        elif any(outcome == "not_checked" for outcome in identity_outcomes) or kickoff_outcome == "not_checked":
            resolution_status = "unverified"

        fixture_entry = {
            "entity_type": "fixture",
            "source_id": source_id,
            "source_native_id": event_id,
            "source_native_name": (
                f"{original.get('home_team_name', '')} vs {original.get('away_team_name', '')}"
            ),
            "country_scope": country_id,
            "canonical_id": canonical_fixture_id,
            "canonical_name": (
                f"{home.get('canonical_name')} vs {away.get('canonical_name')}"
                if canonical_fixture_id and home and away else None
            ),
            "resolution_status": resolution_status,
            "reason": reason,
            "status_verification_outcome": status_outcome,
            "kickoff_verification_outcome": kickoff_outcome,
            "identity_field_outcomes": {
                name: fields.get(name, {}).get("outcome", "not_checked")
                for name in ("home_team", "away_team", "competition", "country")
            },
            "evidence_refs": evidence_refs,
            "original_observation_sha256": _json_hash(original),
            "original_observation": original,
        }
        if canonical_fixture_id:
            register_entities.append(fixture_entry)
        else:
            queue_items.append(_queue_item(fixture_entry))

        if status_outcome not in {"match", "alias_only"}:
            queue_items.append(_queue_item({
                "entity_type": "fixture_status",
                "source_id": source_id,
                "source_native_id": event_id,
                "source_native_name": fixture_entry["source_native_name"],
                "country_scope": country_id,
                "canonical_id": None,
                "canonical_name": None,
                "resolution_status": (
                    "held_conflict" if status_outcome == "mismatch"
                    else "held_uncertain" if status_outcome in UNCERTAIN_OUTCOMES
                    else "unverified"
                ),
                "reason": f"Fixture status outcome is {status_outcome}.",
                "status_verification_outcome": status_outcome,
                "evidence_refs": _evidence_refs([{
                    "outcome": status_outcome,
                    "evidence": fields.get("status", {}).get("evidence", []),
                }]),
                "original_observation_sha256": _json_hash(original),
                "original_observation": original,
            }))

    timestamp = generated_at_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    register_entities.sort(key=lambda item: (item["entity_type"], str(item["source_native_id"])))
    queue_items.sort(key=lambda item: (
        item["entity_type"], str(item.get("source_native_id") or ""), item["resolution_status"]
    ))
    counts_by_type = Counter(item["entity_type"] for item in queue_items)
    counts_by_status = Counter(item["resolution_status"] for item in queue_items)
    register_counts_by_type = Counter(item["entity_type"] for item in register_entities)
    register_counts_by_status = Counter(item["resolution_status"] for item in register_entities)
    summary = {
        "source_id": source_id,
        "generated_at_utc": timestamp,
        "frame_sha256": manifest.get("frame_sha256"),
        "sample_size": len(sample),
        "identity_register_entries": len(register_entities),
        "register_counts_by_entity_type": dict(sorted(register_counts_by_type.items())),
        "register_counts_by_status": dict(sorted(register_counts_by_status.items())),
        "unresolved_queue_items": len(queue_items),
        "queue_counts_by_entity_type": dict(sorted(counts_by_type.items())),
        "queue_counts_by_status": dict(sorted(counts_by_status.items())),
        "probe_state_sha256": probe_state_sha256,
        "external_season_evidence_sha256": external_season_evidence_sha256,
        "external_season_evidence_accepted_count": len(external_season_metadata),
        "source_metadata_observed_competition_season_count": sum(
            1 for item in queue_items
            if item["entity_type"] == "competition_season"
            and item["resolution_status"] == "source_metadata_observed_unmapped"
        ),
        "unmatched_probe_season_metadata": unmatched_probe_metadata,
        "provider_requests_attempted": 0,
    }
    register = {
        "schema_version": "1.0",
        "source_id": source_id,
        "generated_at_utc": timestamp,
        "frame_sha256": manifest.get("frame_sha256"),
        "sample_size": len(sample),
        "entities": register_entities,
        "probe_state_sha256": probe_state_sha256,
        "provider_requests_attempted": 0,
    }
    queue = {
        "schema_version": "1.0",
        "source_id": source_id,
        "generated_at_utc": timestamp,
        "frame_sha256": manifest.get("frame_sha256"),
        "sample_size": len(sample),
        "items": queue_items,
        "probe_state_sha256": probe_state_sha256,
        "provider_requests_attempted": 0,
    }
    return register, queue, summary
