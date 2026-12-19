"""Fail-closed scope and approval checks for ESPN canonical statistics."""
from __future__ import annotations

import hashlib
import json
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .espn_match_statistics import METRIC_REGISTRY_PATH, load_metric_registry

SCOPE_SCHEMA_VERSION = "espn-statistics-canonical-scope-v1"
APPROVAL_SCHEMA_VERSION = "espn-statistics-scope-approvals-v1"
DEFAULT_SCOPE_PATH = "config/espn_statistics_canonical_scope.v1.json"
DEFAULT_APPROVAL_PATH = "config/espn_statistics_canonical_scope.approval.v1.json"
DEFAULT_TARGET_COMPETITIONS_PATH = "config/target_competitions.toml"


class EspnScopeError(ValueError):
    """A scope file, approval record or requested pair is not authorised."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


def _clean(value: object) -> str:
    return str(value or "").strip()


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def scope_content_hash(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def known_competition_ids(path: str | Path = DEFAULT_TARGET_COMPETITIONS_PATH) -> set[str]:
    payload = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    ids: set[str] = set()
    for item in payload.get("competitions", []):
        primary = _clean(item.get("competition_id"))
        if primary:
            ids.add(primary)
        for coverage_id in item.get("coverage_ids") or []:
            text = _clean(coverage_id)
            if text:
                ids.add(text)
    if not ids:
        raise EspnScopeError("SCOPE_INVALID", "target competition registry is empty")
    return ids


def _pair_key(pair: Mapping[str, Any]) -> tuple[str, str]:
    return (_clean(pair.get("competition_id")), _clean(pair.get("metric")))


def load_scope(
    path: str | Path = DEFAULT_SCOPE_PATH,
    *,
    metric_registry_path: str | Path = METRIC_REGISTRY_PATH,
    target_competitions_path: str | Path = DEFAULT_TARGET_COMPETITIONS_PATH,
) -> dict[str, Any]:
    scope_path = Path(path)
    if not scope_path.is_file():
        raise EspnScopeError("SCOPE_MISSING", f"scope file does not exist: {scope_path}")
    try:
        payload = json.loads(scope_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise EspnScopeError("SCOPE_UNREADABLE", str(error)) from error
    if not isinstance(payload, dict):
        raise EspnScopeError("SCOPE_INVALID", "scope file must be a JSON object")
    if payload.get("schema_version") != SCOPE_SCHEMA_VERSION:
        raise EspnScopeError("SCOPE_INVALID", "unsupported scope schema_version")
    if payload.get("source_id") != "espn":
        raise EspnScopeError("SCOPE_INVALID", "scope source_id must be espn")
    if payload.get("period") != "full_match":
        raise EspnScopeError("SCOPE_INVALID", "scope period must be full_match")
    if payload.get("status") not in (None, "APPROVED"):
        raise EspnScopeError(
            "SCOPE_NOT_APPROVED",
            f"scope status {payload.get('status')!r} is not an approved scope",
        )
    pairs = payload.get("approved_pairs")
    if not isinstance(pairs, list):
        raise EspnScopeError("SCOPE_INVALID", "approved_pairs must be a list")
    registry = load_metric_registry(metric_registry_path)
    competitions = known_competition_ids(target_competitions_path)
    normalized: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for index, pair in enumerate(pairs):
        if not isinstance(pair, dict):
            raise EspnScopeError("SCOPE_INVALID", f"approved_pairs[{index}] must be an object")
        if set(pair) != {"competition_id", "metric"}:
            raise EspnScopeError(
                "SCOPE_INVALID",
                f"approved_pairs[{index}] must contain exactly competition_id and metric",
            )
        competition_id, metric = _pair_key(pair)
        if not competition_id or not metric:
            raise EspnScopeError("SCOPE_INVALID", f"approved_pairs[{index}] is incomplete")
        if competition_id not in competitions:
            raise EspnScopeError(
                "SCOPE_UNKNOWN_COMPETITION",
                f"unknown competition_id {competition_id!r}",
            )
        if metric not in registry["metrics"]:
            raise EspnScopeError("SCOPE_UNKNOWN_METRIC", f"unknown metric {metric!r}")
        key = (competition_id, metric)
        if key in seen:
            raise EspnScopeError("SCOPE_INVALID", f"duplicate pair {key}")
        seen.add(key)
        normalized.append({"competition_id": competition_id, "metric": metric})
    normalized.sort(key=lambda item: (item["competition_id"], item["metric"]))
    canonical_payload = {
        "schema_version": SCOPE_SCHEMA_VERSION,
        "source_id": "espn",
        "period": "full_match",
        "approved_pairs": normalized,
    }
    return {
        **canonical_payload,
        "path": str(scope_path),
        "sha256": scope_content_hash(canonical_payload),
        "is_empty": not normalized,
        "pairs": normalized,
    }


def load_approvals(path: str | Path = DEFAULT_APPROVAL_PATH) -> dict[str, Any]:
    approval_path = Path(path)
    if not approval_path.is_file():
        return {"approvals": [], "path": str(approval_path), "is_empty": True}
    try:
        payload = json.loads(approval_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise EspnScopeError("APPROVAL_UNREADABLE", str(error)) from error
    if not isinstance(payload, dict):
        raise EspnScopeError("APPROVAL_INVALID", "approval file must be a JSON object")
    if payload.get("schema_version") != APPROVAL_SCHEMA_VERSION:
        raise EspnScopeError("APPROVAL_INVALID", "unsupported approval schema_version")
    if payload.get("source_id") != "espn":
        raise EspnScopeError("APPROVAL_INVALID", "approval source_id must be espn")
    approvals = payload.get("approvals")
    if not isinstance(approvals, list):
        raise EspnScopeError("APPROVAL_INVALID", "approvals must be a list")
    validated: list[dict[str, Any]] = []
    for index, approval in enumerate(approvals):
        if not isinstance(approval, dict):
            raise EspnScopeError("APPROVAL_INVALID", f"approvals[{index}] must be an object")
        required = {"approval_id", "approver_id", "approved_at_utc", "scope_sha256", "pairs"}
        missing = required - set(approval)
        if missing:
            raise EspnScopeError(
                "APPROVAL_INVALID",
                f"approvals[{index}] missing {', '.join(sorted(missing))}",
            )
        digest = _clean(approval.get("scope_sha256"))
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise EspnScopeError("APPROVAL_INVALID", f"approvals[{index}] has an invalid scope hash")
        pairs = approval.get("pairs")
        if not isinstance(pairs, list):
            raise EspnScopeError("APPROVAL_INVALID", f"approvals[{index}] pairs must be a list")
        pair_set = sorted(
            (_pair_key(pair) for pair in pairs if isinstance(pair, dict)),
            key=lambda item: item,
        )
        if len(pair_set) != len(pairs):
            raise EspnScopeError("APPROVAL_INVALID", f"approvals[{index}] has invalid pairs")
        validated.append({**approval, "pairs": [
            {"competition_id": competition_id, "metric": metric}
            for competition_id, metric in pair_set
        ]})
    return {"approvals": validated, "path": str(approval_path), "is_empty": not validated}


def _approval_for(scope: Mapping[str, Any], approvals: Mapping[str, Any]) -> dict[str, Any] | None:
    expected = sorted(
        (_pair_key(pair) for pair in scope.get("pairs", [])),
        key=lambda item: item,
    )
    for approval in approvals.get("approvals", []):
        if approval.get("scope_sha256") != scope.get("sha256"):
            continue
        actual = sorted(
            (_pair_key(pair) for pair in approval.get("pairs", [])),
            key=lambda item: item,
        )
        if actual == expected:
            return approval
    return None


def require_scope_approval(
    scope: Mapping[str, Any], approvals: Mapping[str, Any]
) -> dict[str, Any]:
    if scope.get("is_empty"):
        raise EspnScopeError("SCOPE_EMPTY", "the ESPN statistics scope contains no approved pairs")
    approval = _approval_for(scope, approvals)
    if approval is None:
        raise EspnScopeError(
            "SCOPE_APPROVAL_MISSING",
            "no immutable approval record matches this scope file's content hash and pairs",
        )
    return approval


def require_pair(
    scope: Mapping[str, Any],
    approvals: Mapping[str, Any],
    *,
    competition_id: str,
    metric: str,
) -> dict[str, Any]:
    approval = require_scope_approval(scope, approvals)
    key = {"competition_id": _clean(competition_id), "metric": _clean(metric)}
    if key not in scope.get("pairs", []):
        raise EspnScopeError(
            "SCOPE_PAIR_NOT_APPROVED",
            f"{key['competition_id']} / {key['metric']} is not in the approved scope",
        )
    return approval


def approved_pairs(scope: Mapping[str, Any]) -> Iterable[dict[str, str]]:
    return tuple(scope.get("pairs", []))


def build_approval(
    scope: Mapping[str, Any],
    *,
    approver_id: str,
    approved_at_utc: str | None = None,
) -> dict[str, Any]:
    """Build an explicit owner approval for a non-empty, validated scope."""
    approver = _clean(approver_id)
    if not approver:
        raise EspnScopeError("APPROVAL_APPROVER_REQUIRED", "approver_id is required")
    if scope.get("is_empty"):
        raise EspnScopeError("SCOPE_EMPTY", "an empty scope cannot be approved")
    pairs = sorted(
        (
            {
                "competition_id": _clean(pair.get("competition_id")),
                "metric": _clean(pair.get("metric")),
            }
            for pair in scope.get("pairs", [])
        ),
        key=lambda item: (item["competition_id"], item["metric"]),
    )
    timestamp = approved_at_utc or datetime.now(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )
    approval_id = hashlib.sha256(
        _canonical_json({
            "scope_sha256": scope.get("sha256"),
            "approver_id": approver,
            "approved_at_utc": timestamp,
        }).encode("utf-8")
    ).hexdigest()
    return {
        "approval_id": approval_id,
        "approver_id": approver,
        "approved_at_utc": timestamp,
        "scope_sha256": scope.get("sha256"),
        "pairs": pairs,
    }


def write_approval(approval: Mapping[str, Any], path: str | Path) -> Path:
    target = Path(path)
    payload = {
        "schema_version": APPROVAL_SCHEMA_VERSION,
        "source_id": "espn",
        "approvals": [dict(approval)],
    }
    encoded = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if target.exists() and target.read_text(encoding="utf-8") != encoded:
        try:
            existing = json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = {}
        if existing.get("approvals"):
            raise EspnScopeError(
                "APPROVAL_EXISTS",
                f"refusing to overwrite a different approval record: {target}",
            )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(encoded, encoding="utf-8")
    return target
