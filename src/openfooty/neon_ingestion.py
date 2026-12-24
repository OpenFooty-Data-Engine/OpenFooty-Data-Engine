"""Evidence-bound ingestion service for the Neon canonical store.

This module validates structured evidence submissions and stages provisional
observations. Canonical promotion is optional and, when requested, is performed
only by the database-owned openfooty.promote_ingestion_batch() function in the
same transaction. Caller-supplied verified classifications are rejected. The
module never executes submitted SQL or exposes database credentials to callers.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Mapping
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

CONTRACT_VERSION = "neon-ai-ingestion-v1"
MAX_ITEMS = 500
MAX_JSON_BYTES = 2_000_000
ALLOWED_PERIMETERS = frozenset({
    "competition", "season", "team", "team_alias", "venue", "player",
    "player_team_spell", "fixture", "fixture_schedule", "result",
    "team_statistic", "player_statistic", "standing_snapshot",
    "tactical_assessment", "tactical_profile", "availability",
})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")\nSOURCE_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,99}$")


class IngestionError(ValueError):
    """Base error for rejected ingestion submissions."""


class BatchConflict(IngestionError):
    """A batch ID was reused with a different payload."""


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _text(value: Any, field: str, limit: int = 2000) -> str:
    if not isinstance(value, str):
        raise IngestionError(f"{field} must be a string")
    value = value.strip()
    if not value or len(value) > limit:
        raise IngestionError(f"{field} must contain 1-{limit} characters")
    return value


def _aware_timestamp(value: Any, field: str, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip():
        if optional:
            return None
        raise IngestionError(f"{field} is required and must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise IngestionError(f"{field} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise IngestionError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


PERIMETER_CONTRACTS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "competition": (("competition_key",), ("name",)),
    "season": (("competition_key", "season_key"), ("display_name",)),
    "team": (("team_key",), ("canonical_name",)),
    "team_alias": (("team_key", "alias"), ()),
    "venue": (("venue_key",), ("name",)),
    "player": (("player_key",), ("canonical_name",)),
    "player_team_spell": (("player_key", "team_key"), ("valid_from",)),
    "fixture": (("fixture_key", "season_key", "home_team_key", "away_team_key"), ()),
    "fixture_schedule": (("fixture_key",), ("schedule_status",)),
    "result": (("fixture_key", "result_basis"), ("home_score", "away_score")),
    "team_statistic": (("fixture_key", "team_key", "metric_key"), ("numeric_value", "metric_name", "value_type", "unit", "semantics")),
    "player_statistic": (("fixture_key", "player_key", "metric_key"), ("numeric_value", "metric_name", "value_type", "unit", "semantics")),
    "standing_snapshot": (("season_key", "as_of_at", "snapshot_kind"), ()),
    "tactical_assessment": (("team_key", "dimension_key"), ("dimension_description", "assessment_value", "method_version", "assessor")),
    "tactical_profile": (("team_key", "profile_version"), ("profile",)),
    "availability": (("player_key", "event_type"), ("availability_status",)),
}


def _validate_perimeter_contract(
    perimeter: str, natural_key: Mapping[str, str], payload: Mapping[str, Any], index: int
) -> None:
    required_keys, required_payload = PERIMETER_CONTRACTS[perimeter]
    missing_keys = [key for key in required_keys if key not in natural_key]
    missing_payload = [key for key in required_payload if key not in payload]
    if missing_keys:
        raise IngestionError(
            f"items[{index}].natural_key missing required fields: {', '.join(missing_keys)}"
        )
    if missing_payload:
        raise IngestionError(
            f"items[{index}].payload missing required fields: {', '.join(missing_payload)}"
        )
    if perimeter == "fixture":
        if not natural_key.get("round_label") and not natural_key.get("source_native_id"):
            raise IngestionError(
                f"items[{index}].natural_key requires round_label or source_native_id for fixture identity"
            )
        if natural_key["home_team_key"] == natural_key["away_team_key"]:
            raise IngestionError(f"items[{index}] fixture home and away teams must differ")
    if perimeter == "result":
        for field in ("home_score", "away_score"):
            value = payload[field]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise IngestionError(f"items[{index}].payload.{field} must be a non-negative integer")
    if perimeter in {"team_statistic", "player_statistic"}:
        value = payload["numeric_value"]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise IngestionError(f"items[{index}].payload.numeric_value must be numeric")
    if perimeter == "fixture_schedule":
        if payload["schedule_status"] not in {"scheduled", "postponed", "cancelled", "abandoned", "unknown"}:
            raise IngestionError(f"items[{index}].payload.schedule_status is unsupported")
    if perimeter == "availability":
        if payload["availability_status"] not in {"confirmed_out", "doubtful", "available", "returned", "unknown"}:
            raise IngestionError(f"items[{index}].payload.availability_status is unsupported")

    if perimeter == "standing_snapshot":
        rows = payload.get("rows")
        if not isinstance(rows, list) or not rows:
            raise IngestionError(f"items[{index}].payload.rows must be a non-empty array")
        if any(not isinstance(row, Mapping) or not isinstance(row.get("team_key"), str) for row in rows):
            raise IngestionError(f"items[{index}].payload.rows must contain objects with team_key")
    if perimeter == "standing_snapshot":
        if natural_key["snapshot_kind"] not in {"official", "reconstructed"}:
            raise IngestionError(f"items[{index}].natural_key.snapshot_kind is unsupported")
    if perimeter == "result" and natural_key["result_basis"] not in {"regulation", "extra_time", "penalties", "awarded", "other"}:
        raise IngestionError(f"items[{index}].natural_key.result_basis is unsupported")
    if perimeter == "availability" and natural_key["event_type"] not in {"injury", "suspension", "illness", "personal", "selection", "return", "other"}:
        raise IngestionError(f"items[{index}].natural_key.event_type is unsupported")
    if perimeter == "fixture" and payload.get("lifecycle_status") is not None:
        if payload["lifecycle_status"] not in {"scheduled", "postponed", "cancelled", "abandoned", "live", "completed", "unknown"}:
            raise IngestionError(f"items[{index}].payload.lifecycle_status is unsupported")
    if perimeter == "season" and payload.get("status") is not None:
        if payload["status"] not in {"planned", "active", "completed", "cancelled", "unknown"}:
            raise IngestionError(f"items[{index}].payload.status is unsupported")
    if perimeter == "competition" and payload.get("competition_type") is not None:
        if payload["competition_type"] not in {"league", "cup", "international", "other"}:
            raise IngestionError(f"items[{index}].payload.competition_type is unsupported")
    if perimeter == "team_statistic" and payload["value_type"] == "integer":
        value = payload["numeric_value"]
        if isinstance(value, bool) or not isinstance(value, int):
            raise IngestionError(f"items[{index}].payload.numeric_value must be an integer")
    if perimeter in {"team_statistic", "player_statistic"} and payload["value_type"] == "percentage":
        value = payload["numeric_value"]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= 100:
            raise IngestionError(f"items[{index}].payload.numeric_value percentage must be between 0 and 100")
    if perimeter == "fixture_schedule" and payload.get("kickoff_utc") is not None:
        if not payload.get("local_kickoff") or not payload.get("timezone_name"):
            raise IngestionError(f"items[{index}] exact kickoff requires local_kickoff and timezone_name")
        try:
            local_clock = datetime.fromisoformat(str(payload["local_kickoff"]))
            if local_clock.tzinfo is not None:
                raise IngestionError(f"items[{index}].payload.local_kickoff must be local and timezone-naive")
            zone = ZoneInfo(str(payload["timezone_name"]))
            utc_clock = datetime.fromisoformat(str(payload["kickoff_utc"]).replace("Z", "+00:00"))
            if utc_clock.tzinfo is None or utc_clock.utcoffset() is None:
                raise IngestionError(f"items[{index}].payload.kickoff_utc must include a timezone")
            fold_zero = local_clock.replace(tzinfo=zone, fold=0)
            fold_one = local_clock.replace(tzinfo=zone, fold=1)
            if fold_zero.utcoffset() != fold_one.utcoffset():
                raise IngestionError(f"items[{index}] local kickoff is ambiguous in its timezone")
            round_trip = fold_zero.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
            if round_trip != local_clock:
                raise IngestionError(f"items[{index}] local kickoff does not exist in its timezone")
            if fold_zero.astimezone(timezone.utc) != utc_clock.astimezone(timezone.utc):
                raise IngestionError(f"items[{index}] kickoff_utc does not match local_kickoff and timezone_name")
        except IngestionError:
            raise
        except ZoneInfoNotFoundError as exc:
            raise IngestionError(f"items[{index}].payload.timezone_name must be a valid IANA timezone") from exc
        except ValueError as exc:
            raise IngestionError(f"items[{index}] kickoff timestamps must be valid ISO-8601 values") from exc
    if perimeter == "result":
        if payload["home_score"] > 32767 or payload["away_score"] > 32767:
            raise IngestionError(f"items[{index}] score exceeds the database smallint range")
    if perimeter in {"team_statistic", "player_statistic"}:
        if payload["value_type"] not in {"integer", "decimal", "percentage"}:
            raise IngestionError(f"items[{index}].payload.value_type is unsupported")


def validate_submission(raw: object, *, now: datetime | None = None) -> dict[str, Any]:
    """Validate and normalize a complete atomic ingestion batch."""
    if not isinstance(raw, Mapping):
        raise IngestionError("submission must be a JSON object")
    try:
        batch_id = str(uuid.UUID(_text(raw.get("batch_id"), "batch_id", 36)))
    except (ValueError, AttributeError) as exc:
        raise IngestionError("batch_id must be a UUID") from exc
    submitted_by = _text(raw.get("submitted_by", "ai-research-agent"), "submitted_by", 100)
    items = raw.get("items")
    if not isinstance(items, list) or not items:
        raise IngestionError("items must be a non-empty array")
    if len(items) > MAX_ITEMS:
        raise IngestionError(f"items cannot exceed {MAX_ITEMS}")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise IngestionError("validation clock must be timezone-aware")
    current = current.astimezone(timezone.utc)
    normalized: list[dict[str, Any]] = []
    seen_item_keys: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            raise IngestionError(f"items[{index}] must be an object")
        item_key = _text(item.get("item_key"), f"items[{index}].item_key", 160)
        if item_key in seen_item_keys:
            raise IngestionError(f"duplicate item_key: {item_key}")
        seen_item_keys.add(item_key)
        perimeter = _text(item.get("perimeter"), f"items[{index}].perimeter", 50)
        if perimeter not in ALLOWED_PERIMETERS:
            raise IngestionError(f"unsupported perimeter: {perimeter}")
        natural_key = item.get("natural_key")
        payload = item.get("payload")
        evidence = item.get("evidence")
        if not isinstance(natural_key, Mapping) or not natural_key:
            raise IngestionError(f"items[{index}].natural_key must be a non-empty object")
        if not isinstance(payload, Mapping) or not payload:
            raise IngestionError(f"items[{index}].payload must be a non-empty object")
        if not isinstance(evidence, Mapping):
            raise IngestionError(f"items[{index}].evidence must be an object")
        normalized_key: dict[str, str] = {}
        for key, value in natural_key.items():
            normalized_key[_text(key, "natural_key field", 100)] = _text(
                value, f"natural_key.{key}", 500
            )
        _validate_perimeter_contract(perimeter, normalized_key, payload, index)
        if perimeter == "standing_snapshot":
            normalized_key["as_of_at"] = _aware_timestamp(
                normalized_key["as_of_at"], f"items[{index}].natural_key.as_of_at"
            )
        source_url = _text(evidence.get("source_url"), "evidence.source_url", 2000)
        parsed_url = urlparse(source_url)
        if parsed_url.scheme != "https" or not parsed_url.hostname:
            raise IngestionError("evidence.source_url must be an absolute HTTPS URL")
        # Adapters may identify an already-registered source explicitly. Generic
        # submissions fall back to a stable host-derived attribution key.
        requested_source_key = evidence.get("source_key")
        if requested_source_key is None:
            source_key = f"web:{parsed_url.hostname.lower()}"
        else:
            source_key = _text(requested_source_key, "evidence.source_key", 100).lower()
            if not SOURCE_KEY_RE.fullmatch(source_key):
                raise IngestionError("evidence.source_key contains unsupported characters")
        classification = _text(
            evidence.get("classification"), "evidence.classification", 20
        ).lower()
        if classification != "provisional":
            raise IngestionError(
                "new submissions must be provisional; verification is database-owned"
            )
        retrieved_at = _aware_timestamp(evidence.get("retrieved_at"), "evidence.retrieved_at")
        observed_at = _aware_timestamp(
            evidence.get("observed_at"), "evidence.observed_at", optional=True
        ) or retrieved_at
        published_at = _aware_timestamp(
            evidence.get("published_at"), "evidence.published_at", optional=True
        )
        retrieved_dt = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
        observed_dt = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        if retrieved_dt > current:
            raise IngestionError("evidence.retrieved_at cannot be in the future")
        if observed_dt > current:
            raise IngestionError("evidence.observed_at cannot be in the future")
        claim = evidence.get("claim")
        if not isinstance(claim, Mapping) or not claim:
            raise IngestionError("evidence.claim must be a non-empty structured object")
        excerpt = evidence.get("excerpt", "")
        if not isinstance(excerpt, str) or len(excerpt) > 4000:
            raise IngestionError("evidence.excerpt must be a string of at most 4000 characters")
        method_version = _text(evidence.get("method_version"), "evidence.method_version", 100)
        content_hash = evidence.get("content_sha256")
        if content_hash is None:
            # Hash the evidence packet we actually captured; do not claim this is
            # a cryptographic hash of the entire remote webpage.
            content_hash = _sha256({
                "source_url": source_url,
                "published_at": published_at,
                "observed_at": observed_at,
                "retrieved_at": retrieved_at,
                "excerpt": excerpt,
                "claim": dict(claim),
                "method_version": method_version,
            })
        if not isinstance(content_hash, str) or not SHA256_RE.fullmatch(content_hash):
            raise IngestionError(
                "evidence.content_sha256 must be 64 lowercase hex characters when supplied"
            )
        confidence = evidence.get("confidence")
        if confidence is not None and (
            not isinstance(confidence, (int, float)) or isinstance(confidence, bool)
            or confidence < 0 or confidence > 1
        ):
            raise IngestionError("evidence.confidence must be between 0 and 1")
        normalized.append({
            "item_key": item_key,
            "perimeter": perimeter,
            "natural_key": normalized_key,
            "payload": dict(payload),
            "evidence": {
                "source_key": source_key,
                "source_key": source_key,
                "source_url": source_url,
                "source_native_id": evidence.get("source_native_id"),
                "published_at": published_at,
                "observed_at": observed_at,
                "retrieved_at": retrieved_at,
                "excerpt": excerpt,
                "claim": dict(claim),
                "content_sha256": content_hash,
                "method_version": method_version,
                "classification": classification,
                "confidence": confidence,
            },
        })
    result = {
        "contract_version": CONTRACT_VERSION,
        "batch_id": batch_id,
        "submitted_by": submitted_by,
        "items": normalized,
    }
    if len(_canonical_json(result).encode("utf-8")) > MAX_JSON_BYTES:
        raise IngestionError("normalized batch exceeds 2 MB")
    result["payload_sha256"] = _sha256(result)
    return result


class NeonIngestionService:
    """Parameterized PostgreSQL writer. The DB URL is read only server-side."""

    def __init__(self, *, connect=None):
        self._connect_factory = connect

    def _connect(self):
        if self._connect_factory is not None:
            return self._connect_factory()
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("Install database extras: pip install -e '.[database]'") from exc
        database_url = os.getenv("OPENFOOTY_CANONICAL_DATABASE_URL")
        if not database_url:
            raise RuntimeError("OPENFOOTY_CANONICAL_DATABASE_URL is not configured")
        return psycopg.connect(database_url)

    def submit(self, raw: object, *, promote: bool = False, dry_run: bool = False) -> dict[str, Any]:
        """Submit a batch and optionally promote it in the same transaction."""
        batch = validate_submission(raw)
        payload_hash = batch["payload_sha256"]
        skipped: list[dict[str, Any]] = []
        promotion_outcomes: list[dict[str, Any]] = []
        with self._connect() as connection:
            with connection.cursor() as cursor:
                # Serialize concurrent submissions sharing a batch UUID, including
                # the first insert where SELECT FOR UPDATE alone cannot lock a missing row.
                cursor.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    (batch["batch_id"],),
                )
                cursor.execute(
                    """SELECT payload_sha256, status, item_count
                       FROM openfooty.ingestion_batches WHERE batch_id = %s FOR UPDATE""",
                    (batch["batch_id"],),
                )
                prior = cursor.fetchone()
                if prior:
                    if prior[0] != payload_hash:
                        raise BatchConflict("batch_id already exists with a different payload")
                    return {
                        "batch_id": batch["batch_id"], "status": prior[1],
                        "item_count": prior[2], "replayed": True,
                    }
                # Refuse to race another worker currently handling the same season.
                season_keys = sorted({
                    item["natural_key"].get("season_key")
                    for item in batch["items"]
                    if item["natural_key"].get("season_key")
                })
                if season_keys:
                    cursor.execute(
                        """SELECT b.batch_id, b.submitted_by, b.status
                           FROM openfooty.ingestion_batches b
                           JOIN openfooty.ingestion_batch_items i ON i.batch_id = b.batch_id
                           WHERE b.status IN ('received', 'validating')
                             AND b.batch_id <> %s
                             AND i.natural_key->>'season_key' = ANY(%s)
                           ORDER BY b.submitted_at DESC LIMIT 1""",
                        (batch["batch_id"], season_keys),
                    )
                    active_batch = cursor.fetchone()
                    if active_batch:
                        raise IngestionError(
                            "Another ingestion batch is active for this season: "
                            + _canonical_json({
                                "batch_id": str(active_batch[0]),
                                "submitted_by": active_batch[1],
                                "status": active_batch[2],
                            })
                        )
                eligible_items = []
                for candidate in batch["items"]:
                    if candidate["perimeter"] == "result":
                        cursor.execute(
                            """SELECT fr.home_score, fr.away_score
                               FROM openfooty.canonical_entity_keys fk
                               JOIN openfooty.fixture_results fr ON fr.fixture_id = fk.entity_id
                               WHERE fk.entity_type = 'fixture' AND fk.entity_key = %s
                                 AND fr.status = 'accepted' LIMIT 1""",
                            (candidate["natural_key"]["fixture_key"],),
                        )
                        existing_result = cursor.fetchone()
                        if existing_result:
                            incoming = (candidate["payload"]["home_score"], candidate["payload"]["away_score"])
                            existing = (int(existing_result[0]), int(existing_result[1]))
                            skipped.append({"item_key": candidate["item_key"],
                                "reason": "accepted_result_already_exists",
                                "existing_score": list(existing), "incoming_score": list(incoming),
                                "different": existing != incoming})
                            continue
                    if candidate["perimeter"] == "fixture_schedule":
                        cursor.execute(
                            """SELECT 1 FROM openfooty.canonical_entity_keys fk
                               JOIN openfooty.fixture_schedule_observations fs ON fs.fixture_id = fk.entity_id
                               WHERE fk.entity_type = 'fixture' AND fk.entity_key = %s
                                 AND fs.is_current = TRUE LIMIT 1""",
                            (candidate["natural_key"]["fixture_key"],),
                        )
                        if cursor.fetchone():
                            skipped.append({"item_key": candidate["item_key"],
                                            "reason": "current_schedule_already_exists"})
                            continue
                    eligible_items.append(candidate)
                if not eligible_items:
                    if dry_run:
                        connection.rollback()
                    return {"batch_id": batch["batch_id"],
                            "status": "dry_run" if dry_run else "skipped",
                            "item_count": 0, "replayed": False, "items": [],
                            "skipped": skipped}
                cursor.execute(
                    """INSERT INTO openfooty.ingestion_batches
                       (batch_id, contract_version, payload_sha256, submitted_by,
                        status, atomic_mode, item_count, metadata)
                       VALUES (%s, %s, %s, %s, 'received', TRUE, %s, %s::jsonb)""",
                    (batch["batch_id"], batch["contract_version"], payload_hash,
                     batch["submitted_by"], len(eligible_items),
                     _canonical_json({"promotion_policy": "database_function" if promote else "staging_only",
                                      "preflight_skipped": skipped})),
                )
                outcomes = []
                for item in eligible_items:
                    evidence = item["evidence"]
                    # Automatically create/reuse lightweight source attribution.
                    parsed_source_url = urlparse(evidence["source_url"])
                    host = parsed_source_url.hostname.lower()
                    base_url = f"{parsed_source_url.scheme}://{host}"
                    # Reuse an existing source registry entry for this exact base URL
                    # before creating a lightweight host-derived attribution row.
                    cursor.execute(
                        """SELECT source_id FROM openfooty.sources
                           WHERE lower(rtrim(base_url, '/')) = lower(rtrim(%s, '/'))
                           ORDER BY active DESC, created_at LIMIT 1""",
                        (base_url,),
                    )
                    source_row = cursor.fetchone()
                    if source_row is None:
                        cursor.execute(
                            """INSERT INTO openfooty.sources
                               (source_key, display_name, publisher, source_type,
                                source_family, base_url, active)
                               VALUES (%s, %s, %s, 'other', 'ai_research', %s, TRUE)
                               ON CONFLICT (source_key) DO NOTHING
                               RETURNING source_id""",
                            (evidence["source_key"], host, host, base_url),
                        )
                        source_row = cursor.fetchone()
                    if source_row is None:
                        cursor.execute(
                            "SELECT source_id FROM openfooty.sources WHERE source_key = %s",
                            (evidence["source_key"],),
                        )
                        source_row = cursor.fetchone()
                    source_id = source_row[0]
                    cursor.execute(
                        """INSERT INTO openfooty.evidence_records
                           (source_id, source_url, source_native_id, published_at, observed_at,
                            retrieved_at, excerpt, structured_claim, content_sha256,
                            method_version, classification, confidence)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s)
                           ON CONFLICT (source_id, source_url, content_sha256)
                           DO UPDATE SET content_sha256 = EXCLUDED.content_sha256
                           RETURNING evidence_id""",
                        (source_id, evidence["source_url"], evidence["source_native_id"],
                         evidence["published_at"], evidence["observed_at"],
                         evidence["retrieved_at"], evidence["excerpt"],
                         _canonical_json(evidence["claim"]), evidence["content_sha256"],
                         evidence["method_version"], evidence["classification"],
                         evidence["confidence"]),
                    )
                    evidence_id = cursor.fetchone()[0]
                    item_hash = _sha256({
                        "perimeter": item["perimeter"],
                        "natural_key": item["natural_key"],
                        "payload": item["payload"],
                        "evidence_id": str(evidence_id),
                    })
                    cursor.execute(
                        """INSERT INTO openfooty.ingestion_batch_items
                           (batch_id, item_key, perimeter, natural_key, item_sha256,
                            status, outcome_code, outcome_detail)
                           VALUES (%s, %s, %s, %s::jsonb, %s, 'provisional',
                                   'STAGED_FOR_REVIEW', 'Evidence-bound observation; not promoted')
                           RETURNING batch_item_id""",
                        (batch["batch_id"], item["item_key"], item["perimeter"],
                         _canonical_json(item["natural_key"]), item_hash),
                    )
                    batch_item_id = cursor.fetchone()[0]
                    candidate_hash = _sha256(item["payload"])
                    cursor.execute(
                        """INSERT INTO openfooty.ingestion_item_observations
                           (batch_item_id, evidence_id, perimeter, natural_key,
                            candidate_payload, payload_sha256, promotion_status)
                           VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s, 'provisional')
                           RETURNING observation_id""",
                        (batch_item_id, evidence_id, item["perimeter"],
                         _canonical_json(item["natural_key"]),
                         _canonical_json(item["payload"]), candidate_hash),
                    )
                    observation_id = cursor.fetchone()[0]
                    outcomes.append({
                        "item_key": item["item_key"],
                        "batch_item_id": str(batch_item_id),
                        "observation_id": str(observation_id),
                        "status": "provisional",
                    })
                if promote:
                    cursor.execute(
                        """SELECT item_key, perimeter, promotion_status, outcome_code, outcome_detail
                           FROM openfooty.promote_ingestion_batch(%s)""",
                        (batch["batch_id"],),
                    )
                    promotion_outcomes = [
                        {"item_key": row[0], "perimeter": row[1], "promotion_status": row[2],
                         "outcome_code": row[3], "outcome_detail": row[4]}
                        for row in cursor.fetchall()
                    ]
                    blocked = [row for row in promotion_outcomes
                               if row["promotion_status"] not in {"promoted", "unchanged"}]
                    if blocked:
                        raise IngestionError(
                            "Promotion did not fully succeed; the transaction was rolled back: "
                            + _canonical_json(blocked)
                        )
                    batch_status = "accepted"
                else:
                    cursor.execute(
                        "UPDATE openfooty.ingestion_batches SET status = 'partial' "
                        "WHERE batch_id = %s",
                        (batch["batch_id"],),
                    )
                    batch_status = "partial"
                if dry_run:
                    connection.rollback()
                    batch_status = "dry_run"
        return {
            "batch_id": batch["batch_id"], "status": batch_status,
            "item_count": len(outcomes), "replayed": False, "items": outcomes,
            "skipped": skipped, "promotion_outcomes": promotion_outcomes,
            "dry_run": dry_run,
            "note": ("Dry-run transaction rolled back." if dry_run else
                     "Evidence-bound observations staged; promotion not requested."
                     if not promote else "Canonical promotion completed successfully."),
        }

    def verify(self, batch_id: str) -> dict[str, Any]:
        try:
            normalized_id = str(uuid.UUID(batch_id))
        except (ValueError, AttributeError) as exc:
            raise IngestionError("batch_id must be a UUID") from exc
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT batch_id, status, item_count, payload_sha256, submitted_at
                       FROM openfooty.ingestion_batches WHERE batch_id = %s""",
                    (normalized_id,),
                )
                row = cursor.fetchone()
                if not row:
                    raise IngestionError("batch not found")
                cursor.execute(
                    """SELECT i.item_key, i.status, o.promotion_status, o.observation_id
                       FROM openfooty.ingestion_batch_items i
                       LEFT JOIN openfooty.ingestion_item_observations o
                         ON o.batch_item_id = i.batch_item_id
                       WHERE i.batch_id = %s ORDER BY i.item_key""",
                    (normalized_id,),
                )
                items = [
                    {"item_key": r[0], "ingestion_status": r[1],
                     "promotion_status": r[2], "observation_id": str(r[3]) if r[3] else None}
                    for r in cursor.fetchall()
                ]
        return {
            "batch_id": str(row[0]), "status": row[1], "item_count": row[2],
            "payload_sha256": row[3], "submitted_at": row[4].isoformat(),
            "items": items,
        }
