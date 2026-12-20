"""Versioned two-season pre-kickoff home/away evidence.

The contract is descriptive evidence only: it preserves source identities,
result provenance, season membership, chronology and the agreed 60/40 form
window. It never computes a prediction score or imputes missing values.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping
import json

from jsonschema import Draft202012Validator, FormatChecker

FEATURE_VERSION = "home-away-performance-evidence-v2"
PROFILE_VERSION = "openfooty-canonical-team-history-profile-v1"


class HomeAwayEvidenceV2Error(ValueError):
    """Two-season history evidence is malformed or temporally unsafe."""


def _instant(value: object, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise HomeAwayEvidenceV2Error(f"{field} must be a timezone-aware timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise HomeAwayEvidenceV2Error(f"{field} must be a timezone-aware timestamp")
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


def _component(matches: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not matches:
        return None
    count = len(matches)
    points = sum(row["points"] for row in matches)
    goals_for = sum(row["goals_for"] for row in matches)
    goals_against = sum(row["goals_against"] for row in matches)
    return {
        "match_count": count,
        "form": "".join(row["outcome"] for row in matches),
        "points": points,
        "points_rate": round(points / (3 * count), 6),
        "goals_for": goals_for,
        "goals_against": goals_against,
        "goals_for_per_match": round(goals_for / count, 6),
        "goals_against_per_match": round(goals_against / count, 6),
        "goal_difference_per_match": round((goals_for - goals_against) / count, 6),
    }


def _form_evidence(matches: list[dict[str, Any]]) -> dict[str, Any]:
    latest_five = _component(matches[-5:])
    preceding_five = _component(matches[:-5][-5:])
    weighted = None
    if len(matches) == 10 and latest_five is not None and preceding_five is not None:
        weighted = {
            "latest_five_weight": 0.60,
            "preceding_five_weight": 0.40,
            "weighted_points_rate": round(
                0.60 * latest_five["points_rate"] + 0.40 * preceding_five["points_rate"], 6
            ),
            "weighted_goals_for_per_match": round(
                0.60 * latest_five["goals_for_per_match"]
                + 0.40 * preceding_five["goals_for_per_match"], 6
            ),
            "weighted_goals_against_per_match": round(
                0.60 * latest_five["goals_against_per_match"]
                + 0.40 * preceding_five["goals_against_per_match"], 6
            ),
            "weighted_goal_difference_per_match": round(
                0.60 * latest_five["goal_difference_per_match"]
                + 0.40 * preceding_five["goal_difference_per_match"], 6
            ),
        }
    return {
        "form_last_10": "".join(row["outcome"] for row in matches),
        "latest_five": latest_five,
        "preceding_five": preceding_five,
        "weighted_features": weighted,
    }


def _team_evidence(
    profile: Mapping[str, Any],
    *,
    target_role: str,
    canonical_team_id: str,
    target: Mapping[str, Any],
    history_season_ids: list[str],
) -> dict[str, Any]:
    if profile.get("canonical_team_id") != canonical_team_id:
        raise HomeAwayEvidenceV2Error(f"{target_role} profile canonical team ID mismatch")
    if profile.get("profile_version") != PROFILE_VERSION:
        raise HomeAwayEvidenceV2Error(f"{target_role} profile version is unsupported")
    matches = profile.get("recent_matches")
    if not isinstance(matches, list) or len(matches) > 10:
        raise HomeAwayEvidenceV2Error(f"{target_role} profile must contain at most ten matches")
    if profile.get("history_match_count") != len(matches):
        raise HomeAwayEvidenceV2Error(f"{target_role} profile history count mismatch")
    if profile.get("history_complete") is not (len(matches) == 10):
        raise HomeAwayEvidenceV2Error(f"{target_role} profile completeness metadata mismatch")

    target_kickoff = _instant(target["kickoff_at_utc"], "target kickoff")
    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    previous_kickoff: datetime | None = None
    for match in matches:
        fixture_id = str(match.get("source_fixture_id") or "").strip()
        if not fixture_id or fixture_id in seen_ids:
            raise HomeAwayEvidenceV2Error(
                f"{target_role} history has missing or duplicate source fixture ID"
            )
        seen_ids.add(fixture_id)
        kickoff = _instant(match.get("kickoff_at_utc"), "history kickoff")
        if kickoff >= target_kickoff:
            raise HomeAwayEvidenceV2Error(
                f"{target_role} history contains same-time or future match"
            )
        if previous_kickoff is not None and kickoff <= previous_kickoff:
            raise HomeAwayEvidenceV2Error(f"{target_role} history must be strictly chronological")
        previous_kickoff = kickoff
        season_id = str(match.get("season_id") or "").strip()
        competition_id = str(match.get("competition_id") or "").strip()
        if season_id not in history_season_ids or competition_id != target["competition_id"]:
            raise HomeAwayEvidenceV2Error(
                f"{target_role} history crosses the declared competition/season scope"
            )
        venue = match.get("venue")
        if venue not in {"home", "away"}:
            raise HomeAwayEvidenceV2Error(f"{target_role} history venue is unresolved")
        opponent_id = str(match.get("canonical_opponent_id") or "").strip()
        if not opponent_id or opponent_id == canonical_team_id:
            raise HomeAwayEvidenceV2Error(f"{target_role} history opponent identity is unresolved")
        goals_for = match.get("goals_for")
        goals_against = match.get("goals_against")
        if (
            isinstance(goals_for, bool) or not isinstance(goals_for, int) or goals_for < 0
            or isinstance(goals_against, bool) or not isinstance(goals_against, int) or goals_against < 0
        ):
            raise HomeAwayEvidenceV2Error(
                f"{target_role} history score must use non-negative integers"
            )
        points = 3 if goals_for > goals_against else 1 if goals_for == goals_against else 0
        outcome = "W" if points == 3 else "D" if points == 1 else "L"
        source_rows = match.get("source_provenance")
        if not isinstance(source_rows, list) or len(source_rows) < 2:
            raise HomeAwayEvidenceV2Error(
                f"{target_role} history requires fixture and result provenance"
            )
        provenance: list[dict[str, Any]] = []
        if match.get("score_provenance") is not None:
            score_source = dict(match["score_provenance"])
            score_source["evidence_role"] = "model_feature_score"
            source_rows = [*source_rows, score_source]
        for evidence_index, source in enumerate(source_rows):
            if not isinstance(source, Mapping):
                raise HomeAwayEvidenceV2Error("history provenance rows must be objects")
            source_id = str(source.get("source_id") or "").strip()
            source_record_id = str(source.get("source_record_id") or "").strip()
            if not source_record_id and evidence_index == 0:
                source_record_id = fixture_id
            source_url = str(source.get("source_url") or "").strip()
            if not source_id or not source_record_id or not source_url.startswith(("https://", "http://")):
                raise HomeAwayEvidenceV2Error(
                    "history provenance requires source IDs and HTTPS URLs"
                )
            retrieved = _instant(source.get("retrieved_at_utc"), "history evidence retrieval")
            if retrieved >= target_kickoff:
                raise HomeAwayEvidenceV2Error(
                    "history evidence was retrieved at or after target kickoff"
                )
            role = source.get("evidence_role") or ("fixture" if evidence_index == 0 else "result" if evidence_index == 1 else "team_statistics")
            provenance.append({
                "evidence_role": role,
                "source_id": source_id,
                "source_record_id": source_record_id,
                "record_hash": source.get("record_hash"),
                "source_url": source_url,
                "retrieved_at_utc": retrieved.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "source_updated_at_utc": source.get("source_updated_at_utc"),
                "parser_version": source.get("parser_version"),
                "payload_sha256": source.get("payload_sha256"),
                "validation_status": source.get("validation_status"),
                "raw_evidence_ref": source.get("raw_evidence_ref"),
            })
        # Statistics may come from an independent approved source. The profile
        # contract still requires exactly one fixture and one result row, first,
        # and both must share the target fixture's source.
        roles = [source["evidence_role"] for source in provenance]
        fixture_result_rows = [
            source for source in provenance
            if source["evidence_role"] in {"fixture", "result"}
        ]
        if (
            len(fixture_result_rows) != 2
            or roles[:2] != ["fixture", "result"]
        ):
            raise HomeAwayEvidenceV2Error(
                "history provenance must contain exactly one fixture and one result row, first"
            )
        if any(
            source["source_id"] != target["source_id"]
            for source in fixture_result_rows
        ):
            raise HomeAwayEvidenceV2Error(
                "fixture and result history provenance must come from the same source"
            )
        normalized.append({
            "source_fixture_id": fixture_id,
            "competition_id": competition_id,
            "season_id": season_id,
            "kickoff_at_utc": kickoff.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "venue": venue,
            "canonical_opponent_id": opponent_id,
            "goals_for": goals_for,
            "goals_against": goals_against,
            "score_semantics": match.get("score_semantics") or "provider_final",
            "score_correction": match.get("score_correction"),
            "outcome": outcome,
            "points": points,
            "source_provenance": provenance,
        })

    home_matches = [row for row in normalized if row["venue"] == "home"]
    away_matches = [row for row in normalized if row["venue"] == "away"]
    return {
        "canonical_team_id": canonical_team_id,
        "target_role": target_role,
        "profile_version": PROFILE_VERSION,
        "history_match_count": len(normalized),
        "history_complete": len(normalized) == 10,
        "matches": normalized,
        "home_venue": _summary(home_matches),
        "away_venue": _summary(away_matches),
        **_form_evidence(normalized),
        "quality_flags": [] if len(normalized) == 10 else ["INCOMPLETE_LAST_10_HISTORY"],
    }


def build_home_away_performance_evidence_v2(
    target_fixture: Mapping[str, Any],
    home_profile: Mapping[str, Any],
    away_profile: Mapping[str, Any],
    *,
    history_season_ids: list[str],
    previous_season_id: str | None,
) -> dict[str, Any]:
    """Build two-season, as-of-target history and exact 60/40 form evidence."""
    target = dict(target_fixture)
    required = (
        "canonical_fixture_id", "source_id", "source_fixture_id", "source_record_hash",
        "source_url", "retrieved_at_utc", "competition_id", "season_id", "kickoff_at_utc",
        "canonical_home_team_id", "canonical_away_team_id",
    )
    if any(not str(target.get(field) or "").strip() for field in required):
        raise HomeAwayEvidenceV2Error("target fixture is missing canonical identity or kickoff fields")
    active = list(dict.fromkeys(history_season_ids))
    if target["season_id"] not in active or len(active) > 2:
        raise HomeAwayEvidenceV2Error(
            "history_season_ids must contain the target season and at most one previous season"
        )
    if previous_season_id is not None and (
        previous_season_id == target["season_id"] or previous_season_id not in active
    ):
        raise HomeAwayEvidenceV2Error("previous_season_id is inconsistent with history_season_ids")
    if previous_season_id is None and active != [target["season_id"]]:
        raise HomeAwayEvidenceV2Error("missing previous season cannot have an active extra season")
    target_kickoff = _instant(target["kickoff_at_utc"], "target kickoff")
    if not str(target["source_url"]).startswith(("https://", "http://")):
        raise HomeAwayEvidenceV2Error("target fixture provenance requires an HTTPS URL")
    if _instant(target["retrieved_at_utc"], "target fixture retrieval") >= target_kickoff:
        raise HomeAwayEvidenceV2Error("target fixture was retrieved at or after kickoff")
    if target.get("source_updated_at_utc") and _instant(target["source_updated_at_utc"], "target fixture source update") >= target_kickoff:
        raise HomeAwayEvidenceV2Error("target fixture source was updated at or after kickoff")
    if target["canonical_home_team_id"] == target["canonical_away_team_id"]:
        raise HomeAwayEvidenceV2Error("target home and away canonical team IDs must differ")
    feature = {
        "feature_version": FEATURE_VERSION,
        "target_fixture": target,
        "history_policy": {
            "current_season_id": target["season_id"],
            "previous_season_id": previous_season_id,
            "history_season_ids": active,
            "history_window": 10,
            "latest_five_weight": 0.60,
            "preceding_five_weight": 0.40,
            "same_competition_only": True,
            "as_of_target_kickoff_only": True,
            "missing_data_policy": "preserve incomplete history and empty venue samples; no imputation",
            "model_score_computed": False,
        },
        "home_team": _team_evidence(
            home_profile, target_role="home",
            canonical_team_id=target["canonical_home_team_id"], target=target,
            history_season_ids=active,
        ),
        "away_team": _team_evidence(
            away_profile, target_role="away",
            canonical_team_id=target["canonical_away_team_id"], target=target,
            history_season_ids=active,
        ),
    }
    return validate_home_away_performance_evidence_v2(feature)


def validate_home_away_performance_evidence_v2(
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate v2 schema and independently recompute chronology and form aggregates."""
    if not isinstance(payload, Mapping):
        raise HomeAwayEvidenceV2Error("home/away evidence must be an object")
    schema_path = Path(__file__).resolve().parents[2] / "contracts" / "home-away-performance-evidence.v2.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(dict(payload)),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        error = errors[0]
        path = ".".join(str(part) for part in error.absolute_path) or "<root>"
        raise HomeAwayEvidenceV2Error(f"Schema validation failed at {path}: {error.message}")

    target = payload["target_fixture"]
    target_kickoff = _instant(target["kickoff_at_utc"], "target kickoff")
    policy = payload["history_policy"]
    active = policy["history_season_ids"]
    expected_active = [target["season_id"]]
    if policy["previous_season_id"] is not None:
        expected_active.append(policy["previous_season_id"])
    if active != expected_active or policy["current_season_id"] != target["season_id"]:
        raise HomeAwayEvidenceV2Error("history policy must contain only current and immediately previous season IDs")
    if _instant(target["retrieved_at_utc"], "target fixture retrieval") >= target_kickoff:
        raise HomeAwayEvidenceV2Error("target fixture retrieval must predate kickoff")
    if target.get("source_updated_at_utc") and _instant(target["source_updated_at_utc"], "target fixture source update") >= target_kickoff:
        raise HomeAwayEvidenceV2Error("target fixture source was updated at or after kickoff")

    for side, role, team_id in (
        ("home_team", "home", target["canonical_home_team_id"]),
        ("away_team", "away", target["canonical_away_team_id"]),
    ):
        team = payload[side]
        if team["target_role"] != role or team["canonical_team_id"] != team_id:
            raise HomeAwayEvidenceV2Error(f"{side} identity/role does not match target fixture")
        matches = team["matches"]
        if team["history_match_count"] != len(matches) or team["history_complete"] is not (len(matches) == 10):
            raise HomeAwayEvidenceV2Error(f"{side} history count/completeness mismatch")
        seen: set[str] = set()
        previous: datetime | None = None
        for match in matches:
            fixture_id = match["source_fixture_id"]
            if fixture_id in seen:
                raise HomeAwayEvidenceV2Error(f"{side} history contains duplicate fixture IDs")
            seen.add(fixture_id)
            kickoff = _instant(match["kickoff_at_utc"], "history kickoff")
            if kickoff >= target_kickoff:
                raise HomeAwayEvidenceV2Error(f"{side} history contains same-time or future match")
            if previous is not None and kickoff <= previous:
                raise HomeAwayEvidenceV2Error(f"{side} history must be strictly chronological")
            previous = kickoff
            if match["competition_id"] != target["competition_id"] or match["season_id"] not in active:
                raise HomeAwayEvidenceV2Error(f"{side} history crosses the declared competition/season scope")
            expected_points = 3 if match["goals_for"] > match["goals_against"] else 1 if match["goals_for"] == match["goals_against"] else 0
            expected_outcome = "W" if expected_points == 3 else "D" if expected_points == 1 else "L"
            if match["points"] != expected_points or match["outcome"] != expected_outcome:
                raise HomeAwayEvidenceV2Error(f"{side} outcome/points contradict score")
            roles = [row["evidence_role"] for row in match["source_provenance"]]
            if roles[:2] != ["fixture", "result"]:
                raise HomeAwayEvidenceV2Error(f"{side} match must preserve fixture and result provenance")
            for source in match["source_provenance"]:
                if source["evidence_role"] == "model_feature_score" and source["validation_status"] not in {"MATCHED", "NOT_APPLICABLE"}:
                    raise HomeAwayEvidenceV2Error("model-feature score fixture identity is not verified")
                if _instant(source["retrieved_at_utc"], "history evidence retrieval") >= target_kickoff:
                    raise HomeAwayEvidenceV2Error(f"{side} evidence was retrieved at or after target kickoff")
                if source.get("source_updated_at_utc") and _instant(source["source_updated_at_utc"], "history source update") >= target_kickoff:
                    raise HomeAwayEvidenceV2Error(f"{side} source evidence was updated at or after target kickoff")
        for match in matches:
            roles = [row["evidence_role"] for row in match["source_provenance"]]
            if match["score_semantics"] == "After90Minutes" and "model_feature_score" not in roles:
                raise HomeAwayEvidenceV2Error("After90Minutes score semantics require model-feature score provenance")
            if match["score_correction"] is not None:
                if match["score_semantics"] != "After90Minutes":
                    raise HomeAwayEvidenceV2Error("score correction must explicitly resolve an After90Minutes score")
                roles = [row["evidence_role"] for row in match["source_provenance"]]
                if "model_feature_score" not in roles:
                    raise HomeAwayEvidenceV2Error("score correction requires model-feature score provenance")
                corrected_at = _instant(match["score_correction"]["verified_at_utc"], "score correction verification")
                if corrected_at >= target_kickoff:
                    raise HomeAwayEvidenceV2Error("score correction was verified at or after target kickoff")
                regulation_score = match["score_correction"].get("regulation_score")
                if regulation_score is not None:
                    expected_pair = (regulation_score[0], regulation_score[1]) if match["venue"] == "home" else (regulation_score[1], regulation_score[0])
                    if expected_pair != (match["goals_for"], match["goals_against"]):
                        raise HomeAwayEvidenceV2Error("corrected regulation score contradicts team-side score")
        if team["home_venue"] != _summary([row for row in matches if row["venue"] == "home"]):
            raise HomeAwayEvidenceV2Error(f"{side} home venue summary contradicts match evidence")
        if team["away_venue"] != _summary([row for row in matches if row["venue"] == "away"]):
            raise HomeAwayEvidenceV2Error(f"{side} away venue summary contradicts match evidence")
        expected_form = _form_evidence(matches)
        for field in ("form_last_10", "latest_five", "preceding_five", "weighted_features"):
            if team[field] != expected_form[field]:
                raise HomeAwayEvidenceV2Error(f"{side} {field} contradicts match evidence")
    if policy["model_score_computed"] is not False:
        raise HomeAwayEvidenceV2Error("home/away evidence must not contain a model score")
    return dict(payload)
