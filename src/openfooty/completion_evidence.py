"""Strict evidence envelope and deterministic domain validation for completion candidates.

The model is only allowed to propose a value with a public, quoted source. This
module decides ACCEPT / REJECT / ABSTAIN without calling any provider and without
writing to canonical datasets.
"""

from __future__ import annotations

import hashlib
import json
import posixpath
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .completion_queue import (
    AVAILABILITY_FIELDS,
    FIXTURE_FIELDS,
    LOCAL_INFERENCE_PROHIBITED as HARD_ABSTENTIONS,
    RESULT_FIELDS,
    TEAM_HOME_VENUE_FIELDS,
    canonical_sha256,
)
from .venue_classification import (
    GROUND_TYPES,
    VENUE_CLASSIFICATIONS,
    is_iso_date,
    normalize_bool,
    normalize_classification,
    validate_fixture_venue,
)

EVIDENCE_VERSION = "completion-evidence-v1"

DATASET_FIELDS = {
    "fixtures": FIXTURE_FIELDS,
    "results": RESULT_FIELDS,
    "team_home_venues": TEAM_HOME_VENUE_FIELDS,
    "availability": AVAILABILITY_FIELDS,
}

# Values that are identities, enums or derived from other rows rather than
# copied from the source text. Their quote still has to exist, but it does not
# have to contain the literal value.
_QUOTE_EXEMPT_FIELDS = {
    "kickoff_timezone",
    "venue_id",
    "venue_classification",
    "venue_owner_team_id",
    "is_neutral_venue",
    "team_id",
    "season_id",
    "ground_type",
    "valid_from",
    "valid_to",
    "player_id",
    "fixture_id",
    "availability",
    "starting_xi",
    "goalkeeper",
    "importance",
    "reason",
}

_AVAILABILITY_STATUSES = {"available", "unavailable", "doubtful", "unknown"}
_AVAILABILITY_TOKENS = {
    "available": ("available", "fit", "in contention", "returns", "returned"),
    "unavailable": ("out", "injured", "injury", "suspended", "unavailable", "ruled out", "miss"),
    "doubtful": ("doubtful", "doubt", "fitness test", "questionable"),
    "unknown": ("unknown", "unclear", "not confirmed"),
}

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OFFSET = re.compile(
    r"(?:UTC|GMT)\s*[+-]\s*\d{1,2}(?::?\d{2})?|[+-]\d{1,2}:?\d{2}\b",
    re.IGNORECASE,
)
_DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ASCII_INTEGER = re.compile(r"^[0-9]+$")
_LOCAL_TIME = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")
_LABEL_KICKOFF = re.compile(
    r"(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?"
    r"(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+"
    r"(\d{4}),?\s+(\d{2}:\d{2})\s*(GMT|UTC|BST|CET|CEST|WET|WEST|EET|EEST)\b",
    re.IGNORECASE,
)
_ZONE_HOURS = {
    "GMT": 0, "UTC": 0, "BST": 1, "CET": 1, "CEST": 2,
    "WET": 0, "WEST": 1, "EET": 2, "EEST": 3,
}
_ALLOWED_RESULT_STATUS = frozenset({
    "completed", "final", "postponed", "cancelled", "abandoned",
    "scheduled", "live", "unknown",
})

# Conservative defaults; config/completion_evidence_hosts.json can extend them
# without changing code. A public URL is not independent corroboration by itself.
DEFAULT_ALLOWED_HOSTS = frozenset({
    "www.premierleague.com",
    "www.bundesliga.com",
    "www.laliga.com",
    "www.legaseriea.it",
    "www.ligue1.fr",
    "www.uefa.com",
    "www.dfb.de",
    "datencenter.dfb.de",
    "www.eredivisie.nl",
    "www.ligaportugal.pt",
    "www.espn.com",
    "www.openligadb.de",
    "api.openligadb.de",
    "www.football-data.co.uk",
    "raw.githubusercontent.com",
    "github.com",
    "www.statsbomb.com",
    "www.arsenal.com",
    "www.chelseafc.com",
    "www.liverpoolfc.com",
    "www.mancity.com",
    "www.manutd.com",
    "www.tottenhamhotspur.com",
    "www.nottinghamforest.co.uk",
    "www.realmadrid.com",
    "www.fcbarcelona.com",
    "fcbayern.com",
    "www.juventus.com",
    "www.psg.fr",
    "www.thefa.com",
    "www.wikidata.org",
    "query.wikidata.org",
    "web.archive.org",
    "archive.org",
})
DEFAULT_AGGREGATOR_HOSTS = frozenset({
    "open-matchday", "strikerapi", "sportstatsapi", "sportsapipro",
    "flashscore", "sofascore", "livescore", "sporting-events.org",
    "fixturedownload.com",
})

_HOSTS_PATH = Path(__file__).resolve().parents[2] / "config" / "completion_evidence_hosts.json"


class EvidenceError(ValueError):
    """The candidate envelope is not machine-checkable evidence."""


@dataclass(frozen=True)
class ValidationResult:
    outcome: str
    reasons: tuple[str, ...] = ()
    normalized: Mapping[str, Any] | None = None


def _load_hosts() -> tuple[frozenset[str], frozenset[str]]:
    if not _HOSTS_PATH.exists():
        return DEFAULT_ALLOWED_HOSTS, DEFAULT_AGGREGATOR_HOSTS
    try:
        payload = json.loads(_HOSTS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return DEFAULT_ALLOWED_HOSTS, DEFAULT_AGGREGATOR_HOSTS
    allowed = payload.get("allowed_hosts")
    aggregators = payload.get("aggregator_hosts")
    return (
        frozenset(str(item).strip().lower() for item in allowed)
        if isinstance(allowed, list) and allowed else DEFAULT_ALLOWED_HOSTS,
        frozenset(str(item).strip().lower() for item in aggregators)
        if isinstance(aggregators, list) and aggregators else DEFAULT_AGGREGATOR_HOSTS,
    )


ALLOWED_HOSTS, AGGREGATOR_HOSTS = _load_hosts()


def evidence_sha256(quoted_evidence: str) -> str:
    return hashlib.sha256(quoted_evidence.encode("utf-8")).hexdigest()


def host_of(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def _host_matches(host: str, allowlist: Iterable[str]) -> bool:
    labels = host.split(".")
    return any(
        host == allowed or host.endswith("." + allowed) or allowed in labels
        for allowed in allowlist
    )


_HOST_PATH_PREFIXES = {
    "footballapi.pulselive.com": ("/football/",),
}


def is_allowlisted_host(url: str) -> bool:
    host = host_of(url)
    if not host or not _host_matches(host, ALLOWED_HOSTS):
        return False
    prefixes = _HOST_PATH_PREFIXES.get(host)
    if prefixes is None:
        return True
    raw_path = urlparse(url).path or "/"
    if ".." in raw_path.split("/"):
        return False
    path = posixpath.normpath(raw_path)
    return any(path.startswith(prefix) for prefix in prefixes)


def is_aggregator_host(url: str) -> bool:
    host = host_of(url)
    return bool(host) and _host_matches(host, AGGREGATOR_HOSTS)


def _utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise EvidenceError(f"missing {field}")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise EvidenceError(f"invalid {field}") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EvidenceError(f"timezone-naive {field}")
    return parsed.astimezone(timezone.utc)


def _require_string(envelope: Mapping[str, Any], key: str, *, limit: int = 4000) -> str:
    value = envelope.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise EvidenceError(f"invalid or missing {key}")
    return value.strip()


def _clean(value: object) -> str:
    return str(value or "").strip()


def validate_envelope(envelope: Mapping[str, Any]) -> dict[str, Any]:
    """Return a normalized envelope or raise EvidenceError."""
    if not isinstance(envelope, Mapping):
        raise EvidenceError("candidate must be an object")
    dataset = _require_string(envelope, "dataset", limit=40)
    if dataset not in DATASET_FIELDS:
        raise EvidenceError("unsupported dataset")
    field_name = _require_string(envelope, "field_name", limit=80)
    relevant = DATASET_FIELDS[dataset]
    if field_name not in relevant:
        raise EvidenceError("unsupported field for dataset")
    entity_key = _require_string(envelope, "entity_key", limit=240)
    proposed_value = _require_string(envelope, "proposed_value", limit=500)
    source_url = _require_string(envelope, "source_url", limit=2000)
    parsed = urlparse(source_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise EvidenceError("evidence URL must be HTTPS")
    if is_aggregator_host(source_url):
        raise EvidenceError("aggregator mirror is not independent evidence")
    if not is_allowlisted_host(source_url):
        raise EvidenceError("evidence host is not allowlisted")
    retrieved = _utc(envelope.get("retrieved_at_utc"), "retrieved_at_utc")
    quoted = _require_string(envelope, "quoted_evidence", limit=4000)
    confidence = envelope.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        raise EvidenceError("confidence must be between 0 and 1")
    model_id = _require_string(envelope, "model_id", limit=200)
    prompt_sha = _require_string(envelope, "prompt_sha256", limit=64)
    response_sha = _require_string(envelope, "response_sha256", limit=64)
    if not _SHA256.fullmatch(prompt_sha) or not _SHA256.fullmatch(response_sha):
        raise EvidenceError("prompt_sha256 and response_sha256 must be full SHA-256 digests")

    return {
        "dataset": dataset,
        "entity_key": entity_key,
        "field_name": field_name,
        "proposed_value": proposed_value,
        "source_url": source_url,
        "retrieved_at_utc": retrieved.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "quoted_evidence": quoted,
        "evidence_sha256": evidence_sha256(quoted),
        "confidence": float(confidence),
        "model_id": model_id,
        "prompt_sha256": prompt_sha,
        "response_sha256": response_sha,
        "current_state": _clean(envelope.get("current_state")),
        "current_value": _clean(envelope.get("current_value")),
        "home_team_id": _clean(envelope.get("home_team_id")),
        "away_team_id": _clean(envelope.get("away_team_id")),
        "player_id": _clean(envelope.get("player_id")),
        "player_name": _clean(envelope.get("player_name")),
        "importance": _clean(envelope.get("importance")),
        "starting_xi": _clean(envelope.get("starting_xi")),
        "goalkeeper": _clean(envelope.get("goalkeeper")),
        "reason": _clean(envelope.get("reason")),
        "venue_classification": _clean(envelope.get("venue_classification")),
        "is_neutral_venue": _clean(envelope.get("is_neutral_venue")),
        "venue_owner_team_id": _clean(envelope.get("venue_owner_team_id")),
        "ground_type": _clean(envelope.get("ground_type")),
        "valid_from": _clean(envelope.get("valid_from")),
        "valid_to": _clean(envelope.get("valid_to")),
        "adjudication": envelope.get("adjudication"),
        "abstain_reason": _clean(envelope.get("abstain_reason")),
    }


def _validate_timezone(value: str, quote: str) -> list[str]:
    reasons = []
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        reasons.append("INVALID_IANA_TIMEZONE")
    if not _OFFSET.search(quote):
        reasons.append("TIMEZONE_SOURCE_HAS_NO_UTC_OFFSET")
    return reasons


def _validate_score(value: str) -> list[str]:
    # isdigit() accepts non-ASCII digits that int() may reject. Keep the
    # validator total: model input must never raise out of the batch.
    if not _ASCII_INTEGER.fullmatch(value):
        return ["SCORE_NOT_A_NON_NEGATIVE_INTEGER"]
    if int(value) > 99:
        return ["SCORE_OUT_OF_RANGE"]
    return []


def _validate_kickoff_utc(value: str) -> list[str]:
    try:
        _utc(value, "proposed_value")
    except EvidenceError:
        return ["INVALID_KICKOFF_UTC"]
    return []


def _validate_local_time(value: str) -> list[str]:
    if _LOCAL_TIME.fullmatch(value):
        return []
    if _DATE_ONLY.fullmatch(value):
        return ["INVALID_LOCAL_KICKOFF_TIME"]
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return ["INVALID_LOCAL_KICKOFF_TIME"]
    if parsed.tzinfo is not None:
        return ["LOCAL_KICKOFF_TIME_MUST_NOT_HAVE_TIMEZONE"]
    if "T" not in value and " " not in value:
        return ["INVALID_LOCAL_KICKOFF_TIME"]
    return []


def _clock(value: str) -> str:
    match = re.match(r"^(\d{2}:\d{2})", value.strip())
    if match:
        return match.group(1)
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return ""
    return parsed.strftime("%H:%M")


def _label_kickoff_utc(text: str) -> datetime | None:
    match = _LABEL_KICKOFF.search(text)
    if match is None:
        return None
    day, month, year, clock, zone = match.groups()
    try:
        parsed = datetime.strptime(
            f"{day} {month} {year} {clock}", "%d %b %Y %H:%M"
        )
    except ValueError:
        return None
    offset = timezone(timedelta(hours=_ZONE_HOURS[zone.upper()]))
    return parsed.replace(tzinfo=offset).astimezone(timezone.utc)


def _quoted_kickoff_utc(quote: str) -> datetime | None:
    payload = None
    try:
        payload = json.loads(quote)
    except (TypeError, ValueError):
        pass
    if isinstance(payload, Mapping):
        for key in ("kickoff", "provisionalKickoff"):
            block = payload.get(key)
            if not isinstance(block, Mapping):
                continue
            millis = block.get("millis")
            if isinstance(millis, (int, float)) and not isinstance(millis, bool):
                if isinstance(millis, float) and not millis.is_integer():
                    return None
                seconds, remainder = divmod(int(millis), 1000)
                if remainder:
                    return None
                resolved = datetime.fromtimestamp(seconds, tz=timezone.utc)
                label = str(block.get("label") or "").strip()
                if label:
                    labelled = _label_kickoff_utc(label)
                    if labelled is None or labelled != resolved:
                        return None
                return resolved
        explicit = _clean(payload.get("matchDateTimeUTC"))
        if explicit:
            try:
                return _utc(explicit, "matchDateTimeUTC")
            except EvidenceError:
                return None
    return _label_kickoff_utc(quote)


def _quote_supports_value(field_name: str, value: str, quote: str) -> bool:
    if value.casefold() in quote.casefold():
        return True
    if field_name != "kickoff_utc":
        return False
    quoted = _quoted_kickoff_utc(quote)
    if quoted is None:
        return False
    try:
        return _utc(value, "proposed_value") == quoted
    except EvidenceError:
        return False


def _quoted_local_and_utc_clocks(quote: str) -> tuple[str, str] | None:
    try:
        payload = json.loads(quote)
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    local = _clock(str(payload.get("matchDateTime") or ""))
    utc = _clock(str(payload.get("matchDateTimeUTC") or ""))
    if not local or not utc:
        return None
    return local, utc


def _validate_quoted_local_time(value: str, quote: str) -> list[str]:
    clocks = _quoted_local_and_utc_clocks(quote)
    if clocks is None:
        return []
    local, utc = clocks
    proposed = _clock(value)
    if proposed and local != utc and proposed == utc and proposed != local:
        return ["LOCAL_TIME_MATCHES_UTC_NOT_SOURCE_LOCAL_TIME"]
    return []


def _validate_quoted_utc(value: str, quote: str) -> list[str]:
    clocks = _quoted_local_and_utc_clocks(quote)
    if clocks is None:
        return []
    local, utc = clocks
    proposed = _clock(value)
    if proposed and local != utc and proposed == local and proposed != utc:
        return ["UTC_TIME_MATCHES_SOURCE_LOCAL_TIME"]
    return []


def _validate_result_status(value: str) -> list[str]:
    if value.casefold() not in _ALLOWED_RESULT_STATUS:
        return ["UNKNOWN_RESULT_STATUS"]
    return []


def resolve_adjudication_sources(
    candidate: Mapping[str, Any], queue_item: Mapping[str, Any],
) -> dict[str, Any]:
    """Map supplied evidence IDs to their URLs for engine re-validation."""
    adjudication = candidate.get("adjudication")
    if not isinstance(adjudication, Mapping) or adjudication.get("sources"):
        return dict(candidate)
    evidence_ids = adjudication.get("evidence_ids")
    if not isinstance(evidence_ids, list):
        return dict(candidate)
    urls = {
        str(row.get("evidence_id")): str(row.get("url") or "")
        for row in (queue_item.get("evidence") or [])
        if isinstance(row, Mapping) and row.get("evidence_id") and row.get("url")
    }
    sources = [urls[str(evidence_id)] for evidence_id in evidence_ids if str(evidence_id) in urls]
    if len(sources) < 2:
        return dict(candidate)
    return {**candidate, "adjudication": {**adjudication, "sources": sources}}


def _validate_adjudication(envelope: Mapping[str, Any]) -> list[str]:
    adjudication = envelope.get("adjudication")
    if not isinstance(adjudication, Mapping):
        return ["CONTRADICTION_REQUIRES_ADJUDICATION"]
    sources = adjudication.get("sources")
    reason = adjudication.get("reason")
    if not isinstance(sources, list) or len(sources) < 2:
        return ["ADJUDICATION_REQUIRES_TWO_SOURCES"]
    if any(
        not isinstance(item, str)
        or urlparse(item).scheme != "https"
        or not urlparse(item).netloc
        for item in sources
    ):
        return ["ADJUDICATION_SOURCES_MUST_BE_HTTPS"]
    if not any(is_allowlisted_host(item) and not is_aggregator_host(item) for item in sources):
        return ["ADJUDICATION_REQUIRES_AN_OFFICIAL_SOURCE"]
    if not isinstance(reason, str) or not reason.strip():
        return ["ADJUDICATION_REQUIRES_A_REASON"]
    return []


def validate_candidate(
    envelope: Mapping[str, Any],
    *,
    contradicts_observation: bool = False,
) -> ValidationResult:
    """Classify one candidate as ACCEPT, REJECT or ABSTAIN with fixed reasons."""
    if isinstance(envelope, Mapping):
        abstain = _clean(envelope.get("abstain_reason"))
        if abstain:
            return ValidationResult("ABSTAIN", (abstain,), {
                "dataset": _clean(envelope.get("dataset")),
                "entity_key": _clean(envelope.get("entity_key")),
                "field_name": _clean(envelope.get("field_name")),
                "proposed_value": "",
                "abstain_reason": abstain,
            })
    try:
        normalized = validate_envelope(envelope)
    except EvidenceError as exc:
        return ValidationResult("REJECT", (str(exc),))

    dataset = normalized["dataset"]
    field_name = normalized["field_name"]
    value = normalized["proposed_value"]
    quote = normalized["quoted_evidence"]

    if normalized["abstain_reason"]:
        return ValidationResult("ABSTAIN", (normalized["abstain_reason"],), normalized)
    hard = HARD_ABSTENTIONS.get((dataset, field_name))
    if hard and field_name == "kickoff_timezone" and not _OFFSET.search(quote):
        return ValidationResult("ABSTAIN", (hard,), normalized)

    reasons: list[str] = []
    if field_name == "kickoff_timezone":
        reasons.extend(_validate_timezone(value, quote))
    elif field_name in {"home_score", "away_score", "half_time_home_score", "half_time_away_score"}:
        reasons.extend(_validate_score(value))
        if _clean(envelope.get("result_status")).casefold() in {
            "scheduled", "postponed", "cancelled", "abandoned",
        }:
            reasons.append("SCORE_CONTRADICTS_RESULT_STATUS")
    elif field_name == "result_status":
        reasons.extend(_validate_result_status(value))
        if _DATE_ONLY.fullmatch(quote.strip()):
            reasons.append("STATUS_INFERRED_FROM_DATE")
    elif field_name == "availability":
        status = value.casefold()
        if status not in _AVAILABILITY_STATUSES:
            reasons.append("UNKNOWN_AVAILABILITY_STATUS")
        elif not any(token in quote.casefold() for token in _AVAILABILITY_TOKENS[status]):
            reasons.append("QUOTE_DOES_NOT_SUPPORT_AVAILABILITY")
    elif field_name in {"starting_xi", "goalkeeper"}:
        if not normalize_bool(value):
            reasons.append(f"INVALID_{field_name.upper()}_FLAG")
    elif field_name == "importance":
        try:
            importance = float(value)
        except ValueError:
            reasons.append("IMPORTANCE_NOT_NUMERIC")
        else:
            if not 0.0 <= importance <= 100.0:
                reasons.append("IMPORTANCE_OUT_OF_RANGE")
    elif field_name == "player_name":
        if len(value) > 200:
            reasons.append("VALUE_TOO_LONG")
    elif field_name in {"player_id", "fixture_id", "team_id"}:
        if len(value) > 120:
            reasons.append("VALUE_TOO_LONG")
    elif field_name == "reason":
        if len(value) > 500:
            reasons.append("VALUE_TOO_LONG")
    elif field_name == "venue_classification":
        venue_class = normalize_classification(value)
        if venue_class not in VENUE_CLASSIFICATIONS:
            reasons.append("UNKNOWN_VENUE_CLASSIFICATION")
        neutral = normalize_bool(envelope.get("is_neutral_venue"))
        if _clean(envelope.get("is_neutral_venue")) and not neutral:
            reasons.append("INVALID_NEUTRAL_VENUE_FLAG")
        if neutral == "true" and venue_class != "SECONDARY":
            reasons.append("NEUTRAL_VENUE_REQUIRES_SECONDARY")
        owner = _clean(envelope.get("venue_owner_team_id"))
        if owner:
            reasons.extend(validate_fixture_venue(
                classification=value,
                owner_team_id=owner,
                home_team_id=envelope.get("home_team_id"),
                away_team_id=envelope.get("away_team_id"),
            ))
    elif field_name == "is_neutral_venue":
        if not normalize_bool(value):
            reasons.append("INVALID_NEUTRAL_VENUE_FLAG")
    elif field_name == "venue_owner_team_id":
        if len(value) > 120:
            reasons.append("VALUE_TOO_LONG")
        classification = _clean(envelope.get("venue_classification"))
        if classification:
            reasons.extend(validate_fixture_venue(
                classification=classification,
                owner_team_id=value,
                home_team_id=envelope.get("home_team_id"),
                away_team_id=envelope.get("away_team_id"),
            ))
    elif field_name in {"venue_id", "team_id", "season_id"}:
        if len(value) > 120:
            reasons.append("VALUE_TOO_LONG")
    elif field_name == "venue_name":
        if len(value) > 200:
            reasons.append("VALUE_TOO_LONG")
    elif field_name == "ground_type":
        if normalize_classification(value) not in GROUND_TYPES:
            reasons.append("UNKNOWN_GROUND_TYPE")
    elif field_name in {"valid_from", "valid_to"}:
        if not is_iso_date(value):
            reasons.append(f"{field_name.upper()}_NOT_A_DATE")
        other_name = "valid_to" if field_name == "valid_from" else "valid_from"
        other = _clean(envelope.get(other_name))
        if other and is_iso_date(value) and is_iso_date(other):
            start, end = (value, other) if field_name == "valid_from" else (other, value)
            if end < start:
                reasons.append("VALID_TO_BEFORE_VALID_FROM")
    elif field_name == "venue":
        if len(value) > 200:
            reasons.append("VALUE_TOO_LONG")
    elif field_name == "round":
        if len(value) > 100:
            reasons.append("VALUE_TOO_LONG")
    elif field_name == "status":
        if value.casefold() not in {
            "scheduled", "live", "completed", "postponed", "cancelled", "abandoned", "unknown",
        }:
            reasons.append("UNKNOWN_FIXTURE_STATUS")
        if _DATE_ONLY.fullmatch(quote.strip()):
            reasons.append("STATUS_INFERRED_FROM_DATE")
    elif field_name == "kickoff_utc":
        reasons.extend(_validate_kickoff_utc(value))
        reasons.extend(_validate_quoted_utc(value, quote))
        if _DATE_ONLY.fullmatch(value):
            reasons.append("KICKOFF_TIME_FROM_DATE_ONLY_SOURCE")
    elif field_name == "kickoff_time_local":
        reasons.extend(_validate_local_time(value))
        reasons.extend(_validate_quoted_local_time(value, quote))
        if _DATE_ONLY.fullmatch(value):
            reasons.append("KICKOFF_TIME_FROM_DATE_ONLY_SOURCE")

    if field_name not in _QUOTE_EXEMPT_FIELDS and not _quote_supports_value(field_name, value, quote):
        reasons.append("QUOTE_DOES_NOT_CONTAIN_VALUE")
    if contradicts_observation:
        reasons.extend(_validate_adjudication(normalized))

    if reasons:
        return ValidationResult("REJECT", tuple(dict.fromkeys(reasons)), normalized)
    return ValidationResult("ACCEPT", (), normalized)


def validate_candidates(
    candidates: Iterable[Mapping[str, Any]],
    *,
    contradictions: Iterable[str] = (),
) -> list[ValidationResult]:
    """Validate a batch; contradictions name entity keys that already disagree."""
    conflict_keys = set(contradictions)
    results = []
    for candidate in candidates:
        entity_key = _clean(candidate.get("entity_key")) if isinstance(candidate, Mapping) else ""
        results.append(validate_candidate(
            candidate,
            contradicts_observation=entity_key in conflict_keys,
        ))
    return results


def canonical_candidate_sha256(candidate: Mapping[str, Any]) -> str:
    return canonical_sha256(dict(candidate))
