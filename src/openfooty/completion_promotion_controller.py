"""Controlled promotion of validated completion candidates into canonical rows.

The model never writes canonical data. A candidate passes validation, independent
evidence retrieval, a field-specific policy and an expected-previous-value check
before a separate writer applies one atomic update and records a rollback record.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .completion_promotion import (
    EXTERNAL_SUBMISSION_SOURCE,
    RESULT_FIELDS,
    assess_completion_promotion,
)
from .csv_store import CsvStore
from .schemas import SCHEMAS

PROMOTION_CONTROLLER_VERSION = "completion-promotion-controller-v1"

DISCOVERED = "DISCOVERED"
INVESTIGATED = "INVESTIGATED"
VALIDATED = "VALIDATED"
CORROBORATED = "CORROBORATED"
PROMOTION_READY = "PROMOTION_READY"
PROMOTED = "PROMOTED"
REJECTED = "REJECTED"
ABSTAINED = "ABSTAINED"
NEEDS_REVIEW = "NEEDS_REVIEW"

STAGES = frozenset({
    DISCOVERED, INVESTIGATED, VALIDATED, CORROBORATED,
    PROMOTION_READY, PROMOTED, REJECTED, ABSTAINED, NEEDS_REVIEW,
})

DATASET_KEYS = {"fixtures": "fixture_id", "results": "fixture_id"}

# ``canonical_column`` is None where the queue field is derived or has no
# canonical column yet. Such candidates are held rather than written.
FIELD_POLICIES: dict[str, dict[str, Any]] = {
    "kickoff_timezone": {
        "dataset": "fixtures", "canonical_column": "kickoff_timezone",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.70,
    },
    "kickoff_time_local": {
        "dataset": "fixtures", "canonical_column": "kickoff_time_local",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.70,
    },
    "kickoff_date": {
        "dataset": "fixtures", "canonical_column": "kickoff_date",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.80,
    },
    "kickoff_utc": {
        "dataset": "fixtures", "canonical_column": None,
        "automated": False, "requires_reviewer": True,
        "requires_corroboration": False, "min_confidence": 0.70,
    },
    "venue": {
        "dataset": "fixtures", "canonical_column": "venue",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.70,
    },
    "round": {
        "dataset": "fixtures", "canonical_column": "round",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.70,
    },
    "status": {
        "dataset": "fixtures", "canonical_column": "status",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.70,
    },
    "result_status": {
        "dataset": "results", "canonical_column": "result_status",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": False, "min_confidence": 0.75,
    },
    "home_score": {
        "dataset": "results", "canonical_column": "home_score",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": True, "min_confidence": 0.80,
    },
    "away_score": {
        "dataset": "results", "canonical_column": "away_score",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": True, "min_confidence": 0.80,
    },
    "half_time_home_score": {
        "dataset": "results", "canonical_column": "half_time_home_score",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": True, "min_confidence": 0.80,
    },
    "half_time_away_score": {
        "dataset": "results", "canonical_column": "half_time_away_score",
        "automated": True, "requires_reviewer": False,
        "requires_corroboration": True, "min_confidence": 0.80,
    },
}


class PromotionControllerError(ValueError):
    """A promotion cannot be decided, applied or rolled back safely."""


def _utc(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PromotionControllerError("timestamps must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PromotionControllerError("timestamps must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(value: Mapping[str, Any]) -> str:
    body = json.dumps(
        dict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def policy_for(field_name: str) -> dict[str, Any]:
    policy = FIELD_POLICIES.get(field_name)
    if policy is None:
        raise PromotionControllerError(f"no promotion policy for field {field_name!r}")
    return dict(policy)


def stage_for(candidate: Mapping[str, Any], decision: Mapping[str, Any] | None = None) -> str:
    outcome = str(candidate.get("validator_outcome") or "").upper()
    if outcome == "ABSTAIN":
        return ABSTAINED
    if outcome == "REJECT":
        return REJECTED
    if decision is not None:
        status = str(decision.get("status") or "").upper()
        if status == "PROMOTABLE":
            return PROMOTION_READY
        if status == "NEEDS_APPROVAL":
            return NEEDS_REVIEW
        if status == "BLOCKED":
            return REJECTED
    if outcome == "ACCEPT":
        return VALIDATED
    return DISCOVERED


def evaluate_completion_promotion(
    candidate: Mapping[str, Any],
    *,
    cutoff_utc: str,
    evidence_verification: Mapping[str, Any] | None = None,
    corroboration_count: int = 0,
    now_utc: str | None = None,
) -> dict[str, Any]:
    """Apply the existing promotion gate plus the field-specific controller policy."""
    if not isinstance(candidate, Mapping):
        raise PromotionControllerError("candidate must be an object")
    field_name = str(candidate.get("field_name") or "").strip()
    policy = policy_for(field_name)
    base = assess_completion_promotion(candidate, cutoff_utc=cutoff_utc, now_utc=now_utc)
    blockers = list(base.get("blockers") or [])
    if policy["canonical_column"] is None:
        blockers.append("CANONICAL_COLUMN_NOT_AVAILABLE")
    if policy.get("requires_fetch", True):
        status = str((evidence_verification or {}).get("status") or "").upper()
        if status != "VERIFIED":
            blockers.append("EVIDENCE_NOT_INDEPENDENTLY_VERIFIED")
    if str(candidate.get("submission_source") or "").casefold() == EXTERNAL_SUBMISSION_SOURCE:
        if str((evidence_verification or {}).get("verified_by") or "") != "engine":
            blockers.append("EXTERNAL_VERIFICATION_NOT_ENGINE_ISSUED")
    try:
        confidence = float(candidate.get("confidence"))
    except (TypeError, ValueError):
        confidence = -1.0
    if confidence < float(policy["min_confidence"]):
        blockers.append("CONFIDENCE_BELOW_POLICY")
    if policy["requires_reviewer"] and candidate.get("reviewer_status") != "APPROVED":
        blockers.append("REVIEWER_APPROVAL_REQUIRED")
    if policy["requires_corroboration"] and corroboration_count < 2:
        blockers.append("INDEPENDENT_CORROBORATION_REQUIRED")

    blockers = sorted(set(blockers))
    if blockers == ["REVIEWER_APPROVAL_REQUIRED"]:
        status = "NEEDS_APPROVAL"
    elif blockers:
        status = "BLOCKED"
    else:
        status = "PROMOTABLE"
    decision = {
        **base,
        "controller_version": PROMOTION_CONTROLLER_VERSION,
        "status": status,
        "promotable": status == "PROMOTABLE",
        "blockers": blockers,
        "policy": policy,
        "evidence_verification": dict(evidence_verification or {}),
        "corroboration_count": int(corroboration_count),
        "stage": stage_for(candidate, {**base, "status": status}),
    }
    decision.pop("decision_sha256", None)
    decision["decision_sha256"] = _sha256(decision)
    return decision


def _audit_path(directory: Path, promotion_id: str) -> Path:
    return directory / f"completion_promotion_{promotion_id}.json"


def _write_immutable(path: Path, payload: Mapping[str, Any]) -> None:
    body = json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise PromotionControllerError(f"Refusing to overwrite different audit record: {path}")
        return
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(body, encoding="utf-8")
    os.replace(temporary, path)


def apply_completion_promotion(
    decision: Mapping[str, Any],
    candidate: Mapping[str, Any],
    store: CsvStore,
    *,
    promotion_dir: str | Path,
    expected_previous: str,
    now_utc: str | None = None,
) -> dict[str, Any]:
    """Apply one PROMOTION_READY candidate atomically and write its audit record."""
    if not isinstance(decision, Mapping) or not isinstance(candidate, Mapping):
        raise PromotionControllerError("decision and candidate must be objects")
    if decision.get("status") != "PROMOTABLE" or decision.get("stage") != PROMOTION_READY:
        return {"status": "NOT_APPLIED", "reason": "DECISION_NOT_PROMOTION_READY"}
    field_name = str(candidate.get("field_name") or "").strip()
    policy = policy_for(field_name)
    dataset = str(policy["dataset"])
    column = policy["canonical_column"]
    if column is None or column not in SCHEMAS[dataset]:
        return {"status": "NOT_APPLIED", "reason": "CANONICAL_COLUMN_NOT_AVAILABLE"}
    verification = decision.get("evidence_verification") or {}
    if str(verification.get("status") or "").upper() != "VERIFIED":
        return {"status": "NOT_APPLIED", "reason": "EVIDENCE_NOT_VERIFIED"}
    if decision.get("candidate_sha256") != _sha256(dict(candidate)):
        return {"status": "NOT_APPLIED", "reason": "CANDIDATE_CHANGED_AFTER_DECISION"}

    key_field = DATASET_KEYS[dataset]
    entity_key = str(candidate.get("entity_key") or "").strip()
    proposed = str(candidate.get("proposed_value") or "").strip()
    if not entity_key or not proposed:
        return {"status": "NOT_APPLIED", "reason": "MISSING_ENTITY_OR_VALUE"}

    promotion_id = _sha256({
        "candidate_id": candidate.get("candidate_id"),
        "decision_sha256": decision.get("decision_sha256"),
        "entity_key": entity_key,
        "field_name": field_name,
        "expected_previous": str(expected_previous),
        "proposed_value": proposed,
        "controller_version": PROMOTION_CONTROLLER_VERSION,
    })
    directory = Path(promotion_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = _audit_path(directory, promotion_id)
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        return {
            "status": "ALREADY_PROMOTED" if existing.get("status") == PROMOTED else "NOT_APPLIED",
            "promotion_id": promotion_id,
            "audit_path": str(path),
            "reason": existing.get("reason", ""),
        }

    rows = store.read(dataset)
    row = next((item for item in rows if str(item.get(key_field) or "") == entity_key), None)
    if row is None:
        if dataset != "results":
            return {"status": "NOT_APPLIED", "reason": "CANONICAL_ROW_NOT_FOUND"}
        row = {column: "" for column in SCHEMAS[dataset]}
        row[key_field] = entity_key
        rows = [*rows, row]
    current = str(row.get(column) or "")
    if current != str(expected_previous):
        return {
            "status": "NOT_APPLIED",
            "reason": "STALE_OR_CONFLICTING_EXPECTED_VALUE",
            "current_value": current,
        }

    updated = dict(row)
    updated[column] = proposed
    if not str(updated.get("source_url") or "").strip():
        updated["source_url"] = str(candidate.get("source_url") or "")
    if not str(updated.get("retrieved_at_utc") or "").strip():
        updated["retrieved_at_utc"] = str(candidate.get("retrieved_at_utc") or "")
    if not str(updated.get("source_id") or "").strip():
        updated["source_id"] = "completion-evidence"
    if "record_hash" in updated:
        updated.pop("record_hash")
    replacement = [updated if item is row else item for item in rows]

    observation = {
        "observation_id": _sha256({
            "promotion_id": promotion_id,
            "field_name": field_name,
        }),
        "dataset": dataset,
        "entity_key": entity_key,
        "field_name": field_name,
        "observed_value": proposed,
        "observed_at_utc": _iso(_utc(now_utc)),
        "source_id": "completion-evidence",
        "source_url": str(candidate.get("source_url") or ""),
        "retrieved_at_utc": str(candidate.get("retrieved_at_utc") or ""),
        "parser_version": PROMOTION_CONTROLLER_VERSION,
        "source_record_id": promotion_id,
        "record_hash": _sha256({
            "promotion_id": promotion_id,
            "field_name": field_name,
            "observed_value": proposed,
        }),
    }
    observations = [
        item for item in store.read("source_observations")
        if str(item.get("observation_id") or "") != observation["observation_id"]
    ]
    observations.append(observation)

    from .field_provenance import AUTHORITY_COMPLETION_EVIDENCE, record_promotion_provenance

    provenance = record_promotion_provenance(
        store.read("fixture_field_provenance"),
        fixture_id=entity_key,
        field_name=field_name,
        value=proposed,
        source_id=str(candidate.get("source_id") or "completion-evidence"),
        source_url=str(candidate.get("source_url") or ""),
        source_record_id=str(candidate.get("source_record_id") or promotion_id),
        evidence_observation_id=observation["observation_id"],
        promotion_id=promotion_id,
        authority_class=str(candidate.get("authority_class") or AUTHORITY_COMPLETION_EVIDENCE),
        verified_at_utc=_iso(_utc(now_utc)),
    )
    store.write_many_atomic({
        dataset: replacement,
        "source_observations": observations,
        "fixture_field_provenance": provenance,
    })

    audit = {
        "schema_version": PROMOTION_CONTROLLER_VERSION,
        "promotion_id": promotion_id,
        "status": PROMOTED,
        "dataset": dataset,
        "key_field": key_field,
        "entity_key": entity_key,
        "field_name": field_name,
        "canonical_column": column,
        "before_value": current,
        "after_value": proposed,
        "expected_previous": str(expected_previous),
        "candidate_id": candidate.get("candidate_id"),
        "candidate_sha256": decision.get("candidate_sha256"),
        "decision_sha256": decision.get("decision_sha256"),
        "policy": policy,
        "evidence": dict(verification),
        "applied_at_utc": _iso(_utc(now_utc)),
        "rollback": {
            "dataset": dataset,
            "key_field": key_field,
            "entity_key": entity_key,
            "column": column,
            "restore_value": current,
        },
    }
    try:
        _write_immutable(path, audit)
    except Exception:
        store.write_many_atomic({dataset: rows})
        raise
    return {
        "status": PROMOTED,
        "promotion_id": promotion_id,
        "audit_path": str(path),
        "before_value": current,
        "after_value": proposed,
    }


def rollback_completion_promotion(
    audit_path: str | Path,
    store: CsvStore,
    *,
    now_utc: str | None = None,
) -> dict[str, Any]:
    """Restore the previous value only if the canonical row still has the promoted value."""
    path = Path(audit_path)
    if not path.is_file():
        return {"status": "NOT_ROLLED_BACK", "reason": "AUDIT_NOT_FOUND"}
    audit = json.loads(path.read_text(encoding="utf-8"))
    if audit.get("status") != PROMOTED:
        return {"status": "NOT_ROLLED_BACK", "reason": "AUDIT_NOT_PROMOTED"}
    dataset = str(audit.get("dataset") or "")
    key_field = str(audit.get("key_field") or "")
    entity_key = str(audit.get("entity_key") or "")
    column = str(audit.get("canonical_column") or "")
    if dataset not in SCHEMAS or column not in SCHEMAS[dataset]:
        return {"status": "NOT_ROLLED_BACK", "reason": "INVALID_AUDIT_TARGET"}
    rollback_path = path.with_name(path.stem + "_rollback.json")
    if rollback_path.exists():
        return {
            "status": "ALREADY_ROLLED_BACK",
            "rollback_audit_path": str(rollback_path),
        }
    rows = store.read(dataset)
    row = next((item for item in rows if str(item.get(key_field) or "") == entity_key), None)
    if row is None:
        return {"status": "NOT_ROLLED_BACK", "reason": "CANONICAL_ROW_NOT_FOUND"}
    if str(row.get(column) or "") != str(audit.get("after_value") or ""):
        return {"status": "NOT_ROLLED_BACK", "reason": "ROLLBACK_CONFLICT"}
    updated = dict(row)
    updated[column] = str(audit.get("before_value") or "")
    if "record_hash" in updated:
        updated.pop("record_hash")
    from .field_provenance import supersede_promotion_provenance

    provenance = supersede_promotion_provenance(
        store.read("fixture_field_provenance"),
        promotion_id=str(audit.get("promotion_id") or ""),
        valid_to_utc=_iso(_utc(now_utc)),
    )
    store.write_many_atomic({
        dataset: [updated if item is row else item for item in rows],
        "fixture_field_provenance": provenance,
    })
    rollback = {
        "schema_version": PROMOTION_CONTROLLER_VERSION,
        "status": "ROLLED_BACK",
        "promotion_id": audit.get("promotion_id"),
        "source_audit_path": str(path),
        "dataset": dataset,
        "entity_key": entity_key,
        "field_name": audit.get("field_name"),
        "restored_value": str(audit.get("before_value") or ""),
        "removed_value": str(audit.get("after_value") or ""),
        "rolled_back_at_utc": _iso(_utc(now_utc)),
    }
    _write_immutable(rollback_path, rollback)
    return {
        "status": "ROLLED_BACK",
        "rollback_audit_path": str(rollback_path),
        "restored_value": rollback["restored_value"],
    }


def _candidate_cutoff(candidate: Mapping[str, Any], queue_item: Mapping[str, Any] | None, default: str) -> str:
    if str(candidate.get("field_name") or "") in RESULT_FIELDS:
        # Result evidence is necessarily published after kickoff, so the
        # fixture kickoff is not a valid evidence cutoff for these fields.
        return default
    if not isinstance(queue_item, Mapping):
        return default
    entity = queue_item.get("entity") if isinstance(queue_item.get("entity"), Mapping) else {}
    kickoff = str(entity.get("kickoff_utc") or queue_item.get("kickoff_utc") or "").strip()
    if kickoff:
        return kickoff
    date = str(entity.get("kickoff_date") or queue_item.get("kickoff_date") or "").strip()
    if len(date) == 10:
        return f"{date}T23:59:59Z"
    return default


def _queue_corroboration(
    candidate: Mapping[str, Any],
    queue_item: Mapping[str, Any] | None,
) -> int:
    explicit = int(candidate.get("corroboration_count") or 0)
    if explicit >= 2 or not isinstance(queue_item, Mapping):
        return explicit
    value = str(candidate.get("proposed_value") or "").strip()
    if not value:
        return explicit
    evidence_sources = {
        str(row.get(key) or "").strip()
        for row in queue_item.get("evidence") or []
        if isinstance(row, Mapping)
        for key in ("source_id", "independence_group")
        if str(row.get(key) or "").strip()
    }
    sources = {
        str(observation.get("source_id") or "").strip()
        for observation in queue_item.get("observations") or []
        if isinstance(observation, Mapping)
        and str(observation.get("observed_value") or "").strip() == value
        and str(observation.get("source_id") or "").strip()
        and str(observation.get("source_id") or "").strip() not in evidence_sources
    }
    return max(explicit, 1 + len(sources)) if sources else explicit


def _apply_promotion_batch(
    pending: list[tuple[Mapping[str, Any], Mapping[str, Any], dict[str, Any]]],
    store: CsvStore,
    *,
    promotion_dir: str | Path,
    now_utc: str | None = None,
) -> list[dict[str, Any]]:
    """Apply many already-decided candidates with one canonical write.

    Reading and rewriting the million-row observation ledger for every field is
    prohibitively slow. This path validates and mutates all rows in memory, then
    commits the affected datasets once. Each candidate still gets its own
    immutable audit record.
    """
    if not pending:
        return []
    directory = Path(promotion_dir)
    directory.mkdir(parents=True, exist_ok=True)
    needs_fixtures = any(policy_for(str(c.get("field_name") or ""))["dataset"] == "fixtures" for _, c, _ in pending)
    needs_results = any(policy_for(str(c.get("field_name") or ""))["dataset"] == "results" for _, c, _ in pending)
    fixtures = store.read("fixtures") if needs_fixtures else []
    results = store.read("results") if needs_results else []
    observations = store.read("source_observations")
    provenance = store.read("fixture_field_provenance")
    observation_index = {
        str(row.get("observation_id") or ""): index
        for index, row in enumerate(observations)
    }
    datasets = {"fixtures": fixtures, "results": results}
    indexes = {
        "fixtures": {str(row.get("fixture_id") or ""): index for index, row in enumerate(fixtures)},
        "results": {str(row.get("fixture_id") or ""): index for index, row in enumerate(results)},
    }
    changed = {"fixtures": False, "results": False}
    outcomes: list[dict[str, Any]] = []
    audits: list[tuple[Path, dict[str, Any]]] = []

    from .field_provenance import AUTHORITY_COMPLETION_EVIDENCE, record_promotion_provenance

    for decision, candidate, _row in pending:
        field_name = str(candidate.get("field_name") or "").strip()
        policy = policy_for(field_name)
        dataset = str(policy["dataset"])
        column = policy["canonical_column"]
        if column is None or column not in SCHEMAS[dataset]:
            outcomes.append({"status": "NOT_APPLIED", "reason": "CANONICAL_COLUMN_NOT_AVAILABLE"})
            continue
        verification = decision.get("evidence_verification") or {}
        if str(verification.get("status") or "").upper() != "VERIFIED":
            outcomes.append({"status": "NOT_APPLIED", "reason": "EVIDENCE_NOT_VERIFIED"})
            continue
        if decision.get("candidate_sha256") != _sha256(dict(candidate)):
            outcomes.append({"status": "NOT_APPLIED", "reason": "CANDIDATE_CHANGED_AFTER_DECISION"})
            continue
        entity_key = str(candidate.get("entity_key") or "").strip()
        proposed = str(candidate.get("proposed_value") or "").strip()
        expected_previous = str(candidate.get("current_value") or "")
        if not entity_key or not proposed:
            outcomes.append({"status": "NOT_APPLIED", "reason": "MISSING_ENTITY_OR_VALUE"})
            continue
        promotion_id = _sha256({
            "candidate_id": candidate.get("candidate_id"),
            "decision_sha256": decision.get("decision_sha256"),
            "entity_key": entity_key,
            "field_name": field_name,
            "expected_previous": expected_previous,
            "proposed_value": proposed,
            "controller_version": PROMOTION_CONTROLLER_VERSION,
        })
        path = _audit_path(directory, promotion_id)
        if path.exists():
            existing = json.loads(path.read_text(encoding="utf-8"))
            outcomes.append({
                "status": "ALREADY_PROMOTED" if existing.get("status") == PROMOTED else "NOT_APPLIED",
                "promotion_id": promotion_id,
                "audit_path": str(path),
                "reason": existing.get("reason", ""),
            })
            continue
        key_field = DATASET_KEYS[dataset]
        index = indexes[dataset].get(entity_key)
        if index is None:
            if dataset != "results":
                outcomes.append({"status": "NOT_APPLIED", "reason": "CANONICAL_ROW_NOT_FOUND"})
                continue
            row = {name: "" for name in SCHEMAS[dataset]}
            row[key_field] = entity_key
            datasets[dataset].append(row)
            indexes[dataset][entity_key] = len(datasets[dataset]) - 1
            index = len(datasets[dataset]) - 1
            changed[dataset] = True
        row = datasets[dataset][index]
        current = str(row.get(column) or "")
        if current != expected_previous:
            outcomes.append({
                "status": "NOT_APPLIED",
                "reason": "STALE_OR_CONFLICTING_EXPECTED_VALUE",
                "current_value": current,
            })
            continue
        updated = dict(row)
        updated[column] = proposed
        if not str(updated.get("source_url") or "").strip():
            updated["source_url"] = str(candidate.get("source_url") or "")
        if not str(updated.get("retrieved_at_utc") or "").strip():
            updated["retrieved_at_utc"] = str(candidate.get("retrieved_at_utc") or "")
        if not str(updated.get("source_id") or "").strip():
            updated["source_id"] = "completion-evidence"
        if "record_hash" in updated:
            updated.pop("record_hash")
        datasets[dataset][index] = updated
        changed[dataset] = True

        observation = {
            "observation_id": _sha256({
                "promotion_id": promotion_id,
                "field_name": field_name,
            }),
            "dataset": dataset,
            "entity_key": entity_key,
            "field_name": field_name,
            "observed_value": proposed,
            "observed_at_utc": _iso(_utc(now_utc)),
            "source_id": "completion-evidence",
            "source_url": str(candidate.get("source_url") or ""),
            "retrieved_at_utc": str(candidate.get("retrieved_at_utc") or ""),
            "parser_version": PROMOTION_CONTROLLER_VERSION,
            "source_record_id": promotion_id,
            "record_hash": _sha256({
                "promotion_id": promotion_id,
                "field_name": field_name,
                "observed_value": proposed,
            }),
        }
        existing_observation = observation_index.get(observation["observation_id"])
        if existing_observation is None:
            observation_index[observation["observation_id"]] = len(observations)
            observations.append(observation)
        else:
            observations[existing_observation] = observation
        provenance = record_promotion_provenance(
            provenance,
            fixture_id=entity_key,
            field_name=field_name,
            value=proposed,
            source_id=str(candidate.get("source_id") or "completion-evidence"),
            source_url=str(candidate.get("source_url") or ""),
            source_record_id=str(candidate.get("source_record_id") or promotion_id),
            evidence_observation_id=observation["observation_id"],
            promotion_id=promotion_id,
            authority_class=str(candidate.get("authority_class") or AUTHORITY_COMPLETION_EVIDENCE),
            verified_at_utc=_iso(_utc(now_utc)),
        )
        audits.append((path, {
            "schema_version": PROMOTION_CONTROLLER_VERSION,
            "promotion_id": promotion_id,
            "status": PROMOTED,
            "dataset": dataset,
            "key_field": key_field,
            "entity_key": entity_key,
            "field_name": field_name,
            "canonical_column": column,
            "before_value": current,
            "after_value": proposed,
            "expected_previous": expected_previous,
            "candidate_id": candidate.get("candidate_id"),
            "candidate_sha256": decision.get("candidate_sha256"),
            "decision_sha256": decision.get("decision_sha256"),
            "policy": policy,
            "evidence": dict(verification),
            "applied_at_utc": _iso(_utc(now_utc)),
            "rollback": {
                "dataset": dataset,
                "key_field": key_field,
                "entity_key": entity_key,
                "column": column,
                "restore_value": current,
            },
        }))
        outcomes.append({
            "status": PROMOTED,
            "promotion_id": promotion_id,
            "audit_path": str(path),
            "before_value": current,
            "after_value": proposed,
        })

    payload: dict[str, Any] = {
        "source_observations": observations,
        "fixture_field_provenance": provenance,
    }
    if changed["fixtures"]:
        payload["fixtures"] = fixtures
    if changed["results"]:
        payload["results"] = results
    if len(payload) > 2:
        store.write_many_atomic(payload)
    for path, audit in audits:
        _write_immutable(path, audit)
    return outcomes


def run_completion_promotions(
    candidates: list[Mapping[str, Any]],
    evidence_verification: Mapping[str, Any] | None,
    store: CsvStore,
    *,
    cutoff_utc: str,
    queue: Mapping[str, Any] | None = None,
    promotion_dir: str | Path,
    decision_dir: str | Path,
    output_dir: str | Path,
    now_utc: str | None = None,
    apply: bool = False,
    max_promotions: int | None = None,
) -> dict[str, Any]:
    """Evaluate a candidate batch and optionally apply every PROMOTION_READY result."""
    from .completion_promotion import record_promotion_decision

    verification_rows = (
        evidence_verification.get("verifications")
        if isinstance(evidence_verification, Mapping)
        else None
    )
    verifications: dict[str, Mapping[str, Any]] = {}
    for row in verification_rows or []:
        if isinstance(row, Mapping) and row.get("candidate_id"):
            verifications[str(row["candidate_id"])] = row.get("verification") or {}
    queue_index: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for item in (queue or {}).get("items", []) if isinstance(queue, Mapping) else []:
        if isinstance(item, Mapping):
            queue_index.setdefault((
                str(item.get("dataset") or ""),
                str(item.get("entity_key") or ""),
                str(item.get("field_name") or ""),
            ), item)
    results: list[dict[str, Any]] = []
    pending: list[tuple[Mapping[str, Any], Mapping[str, Any], dict[str, Any]]] = []
    promoted = 0
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            continue
        candidate_id = str(candidate.get("candidate_id") or "")
        verification = verifications.get(candidate_id)
        queue_item = queue_index.get((
            str(candidate.get("dataset") or ""),
            str(candidate.get("entity_key") or ""),
            str(candidate.get("field_name") or ""),
        ))
        candidate_cutoff = _candidate_cutoff(candidate, queue_item, cutoff_utc)
        corroboration = _queue_corroboration(candidate, queue_item)
        try:
            decision = evaluate_completion_promotion(
                candidate,
                cutoff_utc=candidate_cutoff,
                evidence_verification=verification,
                corroboration_count=corroboration,
                now_utc=now_utc,
            )
        except (PromotionControllerError, ValueError) as exc:
            results.append({
                "candidate_id": candidate_id,
                "entity_key": str(candidate.get("entity_key") or ""),
                "field_name": str(candidate.get("field_name") or ""),
                "status": "BLOCKED",
                "stage": REJECTED,
                "blockers": [str(exc)],
                "reason": str(exc),
                "applied": False,
            })
            continue
        decision_path = record_promotion_decision(decision, decision_dir)
        row = {
            "candidate_id": candidate_id,
            "entity_key": str(candidate.get("entity_key") or ""),
            "field_name": str(candidate.get("field_name") or ""),
            "status": decision["status"],
            "stage": decision["stage"],
            "blockers": list(decision.get("blockers") or []),
            "decision_path": str(decision_path),
            "cutoff_utc": candidate_cutoff,
            "applied": False,
        }
        if (
            apply
            and decision["status"] == "PROMOTABLE"
            and (max_promotions is None or len(pending) < max_promotions)
        ):
            pending.append((decision, candidate, row))
        elif decision["status"] == "PROMOTABLE":
            row["reason"] = "DRY_RUN" if not apply else "PROMOTION_LIMIT_REACHED"
        results.append(row)

    if pending:
        outcomes = _apply_promotion_batch(
            pending,
            store,
            promotion_dir=promotion_dir,
            now_utc=now_utc,
        )
        for (_decision, _candidate, row), applied in zip(pending, outcomes):
            row["applied"] = applied.get("status") == PROMOTED
            row["apply_status"] = applied.get("status")
            row["promotion_id"] = applied.get("promotion_id")
            row["audit_path"] = applied.get("audit_path")
            row["reason"] = applied.get("reason", "")
            if row["applied"]:
                promoted += 1

    counts = {
        status: sum(1 for row in results if row.get("status") == status)
        for status in ("PROMOTABLE", "NEEDS_APPROVAL", "BLOCKED")
    }
    report = {
        "schema_version": PROMOTION_CONTROLLER_VERSION,
        "generated_at_utc": _iso(_utc(now_utc)),
        "cutoff_utc": cutoff_utc,
        "mode": "APPLY" if apply else "DRY_RUN",
        "candidate_count": len(results),
        "counts": counts,
        "promoted": promoted,
        "results": results,
    }
    body = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    report["report_sha256"] = digest
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"completion_promotion_run_{digest[:16]}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# Policy-authorised completion promotion", "",
        f"- Mode: **{report['mode']}**",
        f"- Candidates: {report['candidate_count']}",
        f"- Promotion-ready: {counts['PROMOTABLE']}",
        f"- Held for review: {counts['NEEDS_APPROVAL']}",
        f"- Blocked: {counts['BLOCKED']}",
        f"- Applied: {promoted}", "",
        "| Candidate | Field | Status | Blockers | Applied |",
        "|---|---|---|---|---|",
    ]
    for row in results:
        lines.append(
            f"| {str(row.get('candidate_id') or '')[:12]} | {row.get('field_name') or ''} | "
            f"{row.get('status') or ''} | {', '.join(row.get('blockers') or []) or '-'} | "
            f"{row.get('applied', False)} |"
        )
    (directory / f"completion_promotion_run_{digest[:16]}.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    report["report_path"] = str(path)
    return report
