"""Shared normalization helpers for approved fixture providers.

Provider adapters emit the same export contract so canonical promotion does not
need provider-specific branching. The contract keeps source-native identifiers
and retrieval provenance on every observation.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date, datetime, timezone
from typing import Any, Mapping

EXPORT_VERSION = "provider-fixture-export-v1"
GENERIC_CLUB_TOKENS = {
    "fc", "cf", "sc", "sv", "ac", "afc", "cfc", "ssc", "ss", "as", "us",
    "cd", "ud", "rc", "rcd", "club", "calcio", "football", "soccer", "fk",
    "sk", "bk", "if", "ik", "fsv", "vfl", "vfb", "tsg", "spvgg", "bv",
}


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def name_key(value: object) -> str:
    text = unicodedata.normalize("NFKD", clean(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.casefold()).split())


def identity_key(value: object) -> str:
    return " ".join(
        token for token in name_key(value).split()
        if token not in GENERIC_CLUB_TOKENS and not token.isdigit()
    )


def stable_id(prefix: str, *parts: object) -> str:
    raw = "|".join(clean(part).casefold() for part in parts)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
    return f"{prefix}:{digest}"


def record_hash(record: Mapping[str, object], fields: tuple[str, ...]) -> str:
    payload = "|".join(clean(record.get(field)) for field in fields)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_utc(value: object) -> str:
    text = clean(value)
    if not text:
        return ""
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return ""
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def kickoff_date(value: object) -> str:
    text = clean(value)
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        try:
            date.fromisoformat(text[:10])
        except ValueError:
            return ""
        return text[:10]
    return ""


def canonical_status(value: object) -> str:
    key = name_key(value).replace(" ", "_")
    mapping = {
        "finished": "completed",
        "full_time": "completed",
        "match_finished": "completed",
        "ft": "completed",
        "aet": "completed",
        "pen": "completed",
        "scheduled": "scheduled",
        "not_started": "scheduled",
        "timed": "scheduled",
        "fixture": "scheduled",
        "in_play": "in_play",
        "live": "in_play",
        "paused": "in_play",
        "half_time": "in_play",
        "postponed": "postponed",
        "cancelled": "cancelled",
        "canceled": "cancelled",
        "suspended": "suspended",
        "awarded": "awarded",
    }
    return mapping.get(key, key or "unknown")


def score(value: object) -> int | None:
    text = clean(value)
    if not text.isdigit():
        return None
    return int(text)


def ensure_export(payload: Mapping[str, Any], source_id: str) -> dict[str, Any]:
    if payload.get("export_version") != EXPORT_VERSION:
        raise ValueError(f"Expected {EXPORT_VERSION}, got {payload.get('export_version')!r}")
    if payload.get("source_id") != source_id:
        raise ValueError(f"Export source_id is not {source_id!r}")
    observations = payload.get("observations")
    if not isinstance(observations, list):
        raise ValueError("Export must contain an observations list")
    for index, row in enumerate(observations):
        if not isinstance(row, dict):
            raise ValueError(f"Observation {index} must be an object")
        for field in ("source_record_id", "competition_id", "season_id", "home_team", "away_team"):
            if not clean(row.get(field)):
                raise ValueError(f"Observation {index} is missing {field}")
        if not clean(row.get("kickoff_date")):
            raise ValueError(f"Observation {index} is missing kickoff_date")
        if row.get("home_score") is not None and score(row.get("home_score")) is None:
            raise ValueError(f"Observation {index} has an invalid home_score")
        if row.get("away_score") is not None and score(row.get("away_score")) is None:
            raise ValueError(f"Observation {index} has an invalid away_score")
    standings = payload.get("standings") or []
    if not isinstance(standings, list):
        raise ValueError("Export standings must be a list")
    return dict(payload)


def provenance(
    source_id: str,
    *,
    source_url: str,
    retrieved_at_utc: str,
    parser_version: str,
    source_record_id: str,
) -> dict[str, str]:
    return {
        "source_id": source_id,
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
        "parser_version": parser_version,
        "source_record_id": source_record_id,
        "record_hash": "",
    }
