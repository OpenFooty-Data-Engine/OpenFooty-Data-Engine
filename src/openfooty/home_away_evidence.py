"""Build descriptive home/away evidence from canonical team-history profiles.

No model score or weighting is introduced. Incomplete histories and empty
venue-specific samples remain explicit.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from jsonschema import Draft202012Validator, FormatChecker

FEATURE_VERSION = "home-away-performance-evidence-v1"


class HomeAwayEvidenceError(ValueError):
    """Canonical home/away evidence is malformed or temporally unsafe."""


def _instant(value: object, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise HomeAwayEvidenceError(f"{field} must be a timezone-aware timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise HomeAwayEvidenceError(f"{field} must be a timezone-aware timestamp")
    return parsed


def _summary(matches: list[dict[str, Any]]) -> dict[str, Any]:
    count = len(matches)
    points = sum(row["points"] for row in matches)
    goals_for = sum(row["goals_for"] for row in matches)
    goals_against = sum(row["goals_against"] for row in matches)
    return {
        "match_count": count,
        "points": points,
        "points_rate": round(points / (3 * count), 6) if count else None,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "goal_difference": goals_for - goals_against,
    }


def _team_evidence(
    profile: Mapping[str, Any],
    *,
    target_role: str,
    canonical_team_id: str,
    target: Mapping[str, Any],
) -> dict[str, Any]:
    if profile.get("canonical_team_id") != canonical_team_id:
        raise HomeAwayEvidenceError(f"{target_role} profile canonical team ID mismatch")
    if profile.get("profile_version") != "openfooty-canonical-team-history-profile-v1":
        raise HomeAwayEvidenceError(f"{target_role} profile version is unsupported")
    matches = profile.get("recent_matches")
    if not isinstance(matches, list) or len(matches) > 10:
        raise HomeAwayEvidenceError(f"{target_role} profile must contain at most ten matches")
    if profile.get("history_match_count") != len(matches):
        raise HomeAwayEvidenceError(f"{target_role} profile history count mismatch")
    if profile.get("history_complete") is not (len(matches) == 10):
        raise HomeAwayEvidenceError(f"{target_role} profile completeness metadata mismatch")

    target_kickoff = _instant(target["kickoff_at_utc"], "target kickoff")
    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    previous_kickoff: datetime | None = None
    for index, match in enumerate(matches):
        fixture_id = str(match.get("source_fixture_id") or "").strip()
        if not fixture_id or fixture_id in seen_ids:
            raise HomeAwayEvidenceError(f"{target_role} history has missing or duplicate source fixture ID")
        seen_ids.add(fixture_id)
        kickoff = _instant(match.get("kickoff_at_utc"), "history kickoff")
        if kickoff >= target_kickoff:
            raise HomeAwayEvidenceError(f"{target_role} history contains same-time or future match")
        if previous_kickoff is not None and kickoff <= previous_kickoff:
            raise HomeAwayEvidenceError(f"{target_role} history must be strictly chronological")
        previous_kickoff = kickoff
        venue = match.get("venue")
        if venue not in {"home", "away"}:
            raise HomeAwayEvidenceError(f"{target_role} history venue is unresolved")
        opponent_id = str(match.get("canonical_opponent_id") or "").strip()
        if not opponent_id or opponent_id == canonical_team_id:
            raise HomeAwayEvidenceError(f"{target_role} history opponent identity is unresolved")
        goals_for = match.get("goals_for")
        goals_against = match.get("goals_against")
        if (
            isinstance(goals_for, bool) or not isinstance(goals_for, int) or goals_for < 0
            or isinstance(goals_against, bool) or not isinstance(goals_against, int) or goals_against < 0
        ):
            raise HomeAwayEvidenceError(f"{target_role} history score must use non-negative integers")
        points = 3 if goals_for > goals_against else 1 if goals_for == goals_against else 0
        outcome = "W" if points == 3 else "D" if points == 1 else "L"
        source_rows = match.get("source_provenance")
        if not isinstance(source_rows, list) or len(source_rows) < 2:
            raise HomeAwayEvidenceError(f"{target_role} history requires fixture and result provenance")
        provenance: list[dict[str, Any]] = []
        for evidence_index, source in enumerate(source_rows):
            if not isinstance(source, Mapping):
                raise HomeAwayEvidenceError("history provenance rows must be objects")
            source_id = str(source.get("source_id") or "").strip()
            source_record_id = str(source.get("source_record_id") or "").strip()
            if not source_record_id and evidence_index == 0:
                # The retained fixture row source_fixture_id is its exact native record key.
                source_record_id = fixture_id
            source_url = str(source.get("source_url") or "").strip()
            if not source_id or not source_record_id or not source_url.startswith("https://"):
                raise HomeAwayEvidenceError("history provenance requires source IDs and HTTPS URLs")
            retrieved = _instant(source.get("retrieved_at_utc"), "history evidence retrieval")
            if retrieved >= target_kickoff:
                raise HomeAwayEvidenceError("history evidence was retrieved at or after target kickoff")
            role = "fixture" if evidence_index == 0 else "result" if evidence_index == 1 else "team_statistics"
            provenance.append({
                "evidence_role": role,
                "source_id": source_id,
                "source_record_id": source_record_id,
                "source_url": source_url,
                "retrieved_at_utc": retrieved.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "parser_version": source.get("parser_version"),
                "payload_sha256": source.get("payload_sha256"),
                "validation_status": source.get("validation_status"),
                "raw_evidence_ref": source.get("raw_evidence_ref"),
            })
        normalized.append({
            "source_fixture_id": fixture_id,
            "competition_id": str(target["competition_id"]),
            "season_id": str(target["season_id"]),
            "kickoff_at_utc": kickoff.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "venue": venue,
            "canonical_opponent_id": opponent_id,
            "goals_for": goals_for,
            "goals_against": goals_against,
            "outcome": outcome,
            "points": points,
            "source_provenance": provenance,
        })

    home_matches = [row for row in normalized if row["venue"] == "home"]
    away_matches = [row for row in normalized if row["venue"] == "away"]
    return {
        "canonical_team_id": canonical_team_id,
        "target_role": target_role,
        "profile_version": profile["profile_version"],
        "history_match_count": len(normalized),
        "history_complete": len(normalized) == 10,
        "matches": normalized,
        "home_venue": _summary(home_matches),
        "away_venue": _summary(away_matches),
        "quality_flags": [] if len(normalized) == 10 else ["INCOMPLETE_LAST_10_HISTORY"],
    }


def build_home_away_performance_evidence(
    target_fixture: Mapping[str, Any],
    home_profile: Mapping[str, Any],
    away_profile: Mapping[str, Any],
) -> dict[str, Any]:
    """Build raw venue-split evidence from two validated canonical history profiles."""
    target = dict(target_fixture)
    required = (
        "canonical_fixture_id", "source_id", "source_fixture_id", "source_record_hash",
        "source_url", "retrieved_at_utc", "competition_id", "season_id", "kickoff_at_utc",
        "canonical_home_team_id", "canonical_away_team_id",
    )
    if any(not str(target.get(field) or "").strip() for field in required):
        raise HomeAwayEvidenceError("target fixture is missing canonical identity or kickoff fields")
    target_kickoff = _instant(target["kickoff_at_utc"], "target kickoff")
    if not str(target["source_url"]).startswith("https://"):
        raise HomeAwayEvidenceError("target fixture provenance requires an HTTPS URL")
    if _instant(target["retrieved_at_utc"], "target fixture retrieval") >= target_kickoff:
        raise HomeAwayEvidenceError("target fixture was retrieved at or after kickoff")
    if target["canonical_home_team_id"] == target["canonical_away_team_id"]:
        raise HomeAwayEvidenceError("target home and away canonical team IDs must differ")
    feature = {
        "feature_version": FEATURE_VERSION,
        "target_fixture": target,
        "history_policy": {
            "history_window": 10,
            "same_competition_and_season_only": True,
            "as_of_target_kickoff_only": True,
            "summary_method": "unweighted descriptive totals and points rate split by venue",
            "missing_data_policy": "preserve incomplete history and empty venue samples; no imputation",
            "model_score_computed": False,
        },
        "home_team": _team_evidence(
            home_profile, target_role="home",
            canonical_team_id=target["canonical_home_team_id"], target=target,
        ),
        "away_team": _team_evidence(
            away_profile, target_role="away",
            canonical_team_id=target["canonical_away_team_id"], target=target,
        ),
    }
    return validate_home_away_performance_evidence(feature)


def validate_home_away_performance_evidence(
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate schema, identities, chronology, provenance and aggregates."""
    import json
    from pathlib import Path

    if not isinstance(payload, Mapping):
        raise HomeAwayEvidenceError("home/away evidence must be an object")
    schema_path = (
        Path(__file__).resolve().parents[2]
        / "contracts"
        / "home-away-performance-evidence.v1.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(dict(payload)),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        error = errors[0]
        path = ".".join(str(part) for part in error.absolute_path) or "<root>"
        raise HomeAwayEvidenceError(f"Schema validation failed at {path}: {error.message}")

    target = payload["target_fixture"]
    target_kickoff = _instant(target["kickoff_at_utc"], "target kickoff")
    if not str(target["source_url"]).startswith("https://"):
        raise HomeAwayEvidenceError("target fixture provenance requires an HTTPS URL")
    if _instant(target["retrieved_at_utc"], "target fixture retrieval") >= target_kickoff:
        raise HomeAwayEvidenceError("target fixture retrieval must predate kickoff")
    if target["canonical_home_team_id"] == target["canonical_away_team_id"]:
        raise HomeAwayEvidenceError("target home and away canonical team IDs must differ")

    for side, role, team_id in (
        ("home_team", "home", target["canonical_home_team_id"]),
        ("away_team", "away", target["canonical_away_team_id"]),
    ):
        team = payload[side]
        if team["target_role"] != role or team["canonical_team_id"] != team_id:
            raise HomeAwayEvidenceError(f"{side} identity/role does not match target fixture")
        count = len(team["matches"])
        if team["history_match_count"] != count:
            raise HomeAwayEvidenceError(f"{side} history count does not match serialized matches")
        if team["history_complete"] is not (count == 10):
            raise HomeAwayEvidenceError(f"{side} history completeness contradicts match count")
        seen: set[str] = set()
        previous: datetime | None = None
        for match in team["matches"]:
            fixture_id = match["source_fixture_id"]
            if fixture_id in seen:
                raise HomeAwayEvidenceError(f"{side} history contains duplicate fixture IDs")
            seen.add(fixture_id)
            kickoff = _instant(match["kickoff_at_utc"], "history kickoff")
            if kickoff >= target_kickoff:
                raise HomeAwayEvidenceError(f"{side} history contains same-time or future match")
            if previous is not None and kickoff <= previous:
                raise HomeAwayEvidenceError(f"{side} history must be strictly chronological")
            previous = kickoff
            if (
                match["competition_id"] != target["competition_id"]
                or match["season_id"] != target["season_id"]
            ):
                raise HomeAwayEvidenceError(
                    f"{side} history crosses the declared competition/season scope"
                )
            if match["canonical_opponent_id"] == team_id:
                raise HomeAwayEvidenceError(f"{side} history opponent identity equals the team")
            expected_points = (
                3 if match["goals_for"] > match["goals_against"]
                else 1 if match["goals_for"] == match["goals_against"] else 0
            )
            expected_outcome = "W" if expected_points == 3 else "D" if expected_points == 1 else "L"
            if match["points"] != expected_points or match["outcome"] != expected_outcome:
                raise HomeAwayEvidenceError(f"{side} match outcome/points contradict score")
            roles = [row["evidence_role"] for row in match["source_provenance"]]
            if roles[:2] != ["fixture", "result"]:
                raise HomeAwayEvidenceError(
                    f"{side} match must preserve fixture and result provenance"
                )
            for source in match["source_provenance"]:
                if not str(source["source_url"]).startswith("https://"):
                    raise HomeAwayEvidenceError("history provenance requires HTTPS source URLs")
                if _instant(source["retrieved_at_utc"], "history evidence retrieval") >= target_kickoff:
                    raise HomeAwayEvidenceError(
                        f"{side} evidence was retrieved at or after target kickoff"
                    )
        for venue in ("home_venue", "away_venue"):
            rows = [
                match for match in team["matches"]
                if match["venue"] == venue.removesuffix("_venue")
            ]
            if team[venue] != _summary(rows):
                raise HomeAwayEvidenceError(
                    f"{side} {venue} summary contradicts match evidence"
                )
    if payload["history_policy"]["model_score_computed"] is not False:
        raise HomeAwayEvidenceError("home/away evidence must not contain a model score")
    return dict(payload)
