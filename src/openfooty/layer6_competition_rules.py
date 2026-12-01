"""Pure, offline evaluators for the explicitly transcribed RFEF Primera and Segunda rules.

This module is not wired into ingestion, canonical standings, feature generation,
training or prediction. It only evaluates supplied evidence and returns unresolved
states whenever the rule text or required inputs do not decide an order.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def rank_segunda_two_club_tie(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply Article 17's two-club final-classification order."""
    if len(rows) != 2:
        return {"status": "INVALID_TWO_CLUB_INPUT", "ordered_team_ids": []}
    if any(not isinstance(row, dict) for row in rows):
        return {"status": "INVALID_TWO_CLUB_INPUT", "ordered_team_ids": []}
    ids = [str(row.get("team_id") or "") for row in rows]
    if not all(ids) or len(set(ids)) != 2:
        return {"status": "INVALID_TEAM_IDENTITY", "ordered_team_ids": []}
    fields = (
        "head_to_head_goal_difference",
        "overall_goal_difference",
        "overall_goals_scored",
        "fair_play_rank",
    )
    if any(not all(_number(row.get(field)) for field in fields) for row in rows):
        return {
            "status": "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING",
            "ordered_team_ids": [],
        }
    ranked = sorted(
        rows,
        key=lambda row: (
            -row["head_to_head_goal_difference"],
            -row["overall_goal_difference"],
            -row["overall_goals_scored"],
            row["fair_play_rank"],
        ),
    )
    first_key = (
        -ranked[0]["head_to_head_goal_difference"],
        -ranked[0]["overall_goal_difference"],
        -ranked[0]["overall_goals_scored"],
        ranked[0]["fair_play_rank"],
    )
    second_key = (
        -ranked[1]["head_to_head_goal_difference"],
        -ranked[1]["overall_goal_difference"],
        -ranked[1]["overall_goals_scored"],
        ranked[1]["fair_play_rank"],
    )
    if first_key == second_key:
        return {
            "status": "NEUTRAL_VENUE_DECIDER_REQUIRED",
            "ordered_team_ids": [],
            "decider": "RFEF_DESIGNATED_NEUTRAL_VENUE_MATCH",
        }
    return {
        "status": "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA",
        "ordered_team_ids": [str(row["team_id"]) for row in ranked],
        "decider": None,
    }


def rank_segunda_multi_club_tie(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply the stated mini-table rule without inventing recursive behaviour."""
    if len(rows) < 3 or any(not isinstance(row, dict) for row in rows):
        return {"status": "INVALID_MULTI_CLUB_INPUT", "ordered_team_ids": []}
    ids = [str(row.get("team_id") or "") for row in rows]
    if not all(ids) or len(set(ids)) != len(ids):
        return {"status": "INVALID_TEAM_IDENTITY", "ordered_team_ids": []}
    if not all(_number(row.get("mini_table_points")) for row in rows):
        return {
            "status": "UNRESOLVED_MINI_TABLE_POINTS_MISSING",
            "ordered_team_ids": [],
        }
    grouped: dict[float, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(float(row["mini_table_points"]), []).append(row)
    if all(len(group) == 1 for group in grouped.values()):
        ordered = sorted(rows, key=lambda row: -float(row["mini_table_points"]))
        return {
            "status": "ORDERED_BY_UNIQUE_MINI_TABLE_POINTS",
            "ordered_team_ids": [str(row["team_id"]) for row in ordered],
        }
    tied_groups = [group for group in grouped.values() if len(group) > 1]
    if len(tied_groups) != 1 or len(tied_groups[0]) != 2:
        return {
            "status": "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE",
            "ordered_team_ids": [],
        }
    pair_result = rank_segunda_two_club_tie(tied_groups[0])
    if pair_result["status"] != "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA":
        return {
            "status": pair_result["status"],
            "ordered_team_ids": [],
            "decider": pair_result.get("decider"),
        }
    tied_ids = set(pair_result["ordered_team_ids"])
    ordered_ids: list[str] = []
    for points in sorted(grouped, reverse=True):
        group = grouped[points]
        if len(group) == 2:
            ordered_ids.extend(pair_result["ordered_team_ids"])
        else:
            ordered_ids.append(str(group[0]["team_id"]))
    if not tied_ids.issubset(set(ordered_ids)):
        return {"status": "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE", "ordered_team_ids": []}
    return {
        "status": "ORDERED_BY_MINI_TABLE_THEN_TWO_CLUB_CRITERIA",
        "ordered_team_ids": ordered_ids,
    }



def rank_primera_two_club_tie(
    rows: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
) -> dict[str, Any]:
    """Apply RFEF Circular 84 Article 10 to Primera División 2026/27 only.

    Article 10 has the same ordered criteria as Segunda Article 17. The explicit
    scope arguments prevent the Segunda evaluator from being silently reused for
    another competition or season.
    """
    if competition != "Primera División" or season != "2026/27":
        return {
            "status": "UNSUPPORTED_COMPETITION_OR_SEASON_SCOPE",
            "ordered_team_ids": [],
        }
    result = rank_segunda_two_club_tie(rows)
    if result["status"] == "ORDERED_BY_ARTICLE_17_TWO_CLUB_CRITERIA":
        result["status"] = "ORDERED_BY_ARTICLE_10_TWO_CLUB_CRITERIA"
    return result


def rank_primera_multi_club_tie(
    rows: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
) -> dict[str, Any]:
    """Apply RFEF Circular 84 Article 10's multi-club clause to Primera 2026/27."""
    if competition != "Primera División" or season != "2026/27":
        return {
            "status": "UNSUPPORTED_COMPETITION_OR_SEASON_SCOPE",
            "ordered_team_ids": [],
        }
    result = rank_segunda_multi_club_tie(rows)
    if result["status"] == "UNRESOLVED_ARTICLE_17_MULTI_CLUB_MINI_TABLE_TIE":
        result["status"] = "UNRESOLVED_ARTICLE_10_MULTI_CLUB_MINI_TABLE_TIE"
    return result


def classify_primera_table_scope(
    competition: str, season: str, stage: str
) -> dict[str, Any]:
    """Keep the single-group Primera regular league scope explicit."""
    if competition != "Primera División" or season != "2026/27":
        return {"status": "UNKNOWN_COMPETITION_OR_SEASON_SCOPE", "table_scope": None}
    if stage != "regular_league":
        return {"status": "UNKNOWN_STAGE_NOT_INFERRED", "table_scope": None}
    return {
        "status": "VERIFIED_REGULAR_LEAGUE_SCOPE",
        "table_scope": "SINGLE_GROUP_20_CLUBS_38_MATCHDAYS_HOME_AND_AWAY",
        "promotion_playoff_positions": [],
    }


def _parse_aware_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def apply_explicit_points_deduction_events(
    standings: list[dict[str, Any]],
    events: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
    as_of_utc: str,
    knowledge_cutoff_utc: str | None = None,
    event_coverage_status: str = "UNKNOWN",
    event_coverage_evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Apply only verified official deduction events eligible at an explicit as-of cutoff.

    as_of_utc is the standings-state cutoff. knowledge_cutoff_utc is when the
    evidence was available to the system; it defaults to the same instant to
    prevent hindsight from entering model features. A later knowledge cutoff
    permits retrospective table reconstruction but never marks the result
    model-feature eligible.
    """
    if not competition or not season:
        raise ValueError("exact competition and season are required")
    if not isinstance(standings, list) or not isinstance(events, list):
        raise ValueError("standings and events must be lists")
    if event_coverage_status not in {"OFFICIAL_REGISTER_COMPLETE", "PARTIAL", "UNKNOWN"}:
        raise ValueError("event_coverage_status must be OFFICIAL_REGISTER_COMPLETE, PARTIAL or UNKNOWN")

    as_of = _parse_aware_utc(as_of_utc, "as_of_utc")
    knowledge_cutoff = _parse_aware_utc(
        knowledge_cutoff_utc if knowledge_cutoff_utc is not None else as_of_utc,
        "knowledge_cutoff_utc",
    )

    if knowledge_cutoff < as_of:
        raise ValueError("knowledge_cutoff_utc cannot precede as_of_utc")

    coverage_evidence_output = None
    if event_coverage_status == "OFFICIAL_REGISTER_COMPLETE":
        evidence = event_coverage_evidence
        if not isinstance(evidence, dict):
            raise ValueError("OFFICIAL_REGISTER_COMPLETE requires explicit official coverage evidence")
        if evidence.get("competition") != competition or evidence.get("season") != season:
            raise ValueError("event coverage evidence competition/season scope mismatch")
        if evidence.get("coverage_status") != "OFFICIAL_REGISTER_COMPLETE":
            raise ValueError("event coverage evidence must confirm OFFICIAL_REGISTER_COMPLETE")
        coverage_as_of = _parse_aware_utc(evidence.get("coverage_as_of_utc"), "coverage_as_of_utc")
        if coverage_as_of != as_of:
            raise ValueError("event coverage evidence must match the exact standings as-of cutoff")
        if evidence.get("source_authority") not in {"competition_organiser", "governing_body"}:
            raise ValueError("official register coverage evidence requires primary authority")
        if not isinstance(evidence.get("source_publisher"), str) or not evidence["source_publisher"].strip():
            raise ValueError("event coverage evidence requires source_publisher")
        if not isinstance(evidence.get("source_url"), str) or not evidence["source_url"].startswith("https://"):
            raise ValueError("event coverage evidence requires an HTTPS source_url")
        coverage_hash = evidence.get("payload_sha256")
        if not isinstance(coverage_hash, str) or len(coverage_hash) != 64 or any(char not in "0123456789abcdef" for char in coverage_hash):
            raise ValueError("event coverage evidence requires a lowercase SHA-256 payload hash")
        for field in ("retained_artifact_ref", "reviewer_id"):
            if not isinstance(evidence.get(field), str) or not evidence[field].strip():
                raise ValueError(f"event coverage evidence requires {field}")
        refs = evidence.get("evidence_refs")
        if not isinstance(refs, list) or not refs or not all(isinstance(ref, str) and ref.strip() for ref in refs):
            raise ValueError("event coverage evidence requires non-empty evidence_refs")
        if evidence.get("review_status") != "APPROVED":
            raise ValueError("event coverage evidence requires APPROVED review_status")
        coverage_retrieved = _parse_aware_utc(evidence.get("retrieved_at_utc"), "coverage_retrieved_at_utc")
        coverage_reviewed = _parse_aware_utc(evidence.get("reviewed_at_utc"), "coverage_reviewed_at_utc")
        if coverage_reviewed < coverage_retrieved:
            raise ValueError("event coverage review cannot predate retrieval")
        if coverage_retrieved > knowledge_cutoff or coverage_reviewed > knowledge_cutoff:
            raise ValueError("event coverage evidence was not retrieved and reviewed by knowledge cutoff")
        coverage_evidence_output = {
            "coverage_status": "OFFICIAL_REGISTER_COMPLETE",
            "coverage_as_of_utc": coverage_as_of.isoformat().replace("+00:00", "Z"),
            "source_authority": evidence["source_authority"],
            "source_publisher": evidence["source_publisher"],
            "source_url": evidence["source_url"],
            "retrieved_at_utc": coverage_retrieved.isoformat().replace("+00:00", "Z"),
            "payload_sha256": coverage_hash,
            "retained_artifact_ref": evidence["retained_artifact_ref"],
            "evidence_refs": list(refs),
            "reviewer_id": evidence["reviewer_id"],
            "reviewed_at_utc": coverage_reviewed.isoformat().replace("+00:00", "Z"),
        }

    base: dict[str, float] = {}
    for row in standings:
        if not isinstance(row, dict):
            raise ValueError("standings rows must be objects")
        team_id = str(row.get("team_id") or "")
        points = row.get("points_before_deductions")
        if not team_id or team_id in base or not _number(points):
            raise ValueError("standings require unique team IDs and numeric points_before_deductions")
        base[team_id] = float(points)

    deltas = {team_id: 0.0 for team_id in base}
    counts = {team_id: 0 for team_id in base}
    applied_events: list[dict[str, Any]] = []
    excluded_events: list[dict[str, Any]] = []
    seen_event_ids: set[str] = set()
    evidence_gap_reasons = {
        "missing_event_id", "duplicate_event_id", "unknown_team_id", "invalid_points_delta",
        "incomplete_official_evidence", "not_official_primary_confirmed",
        "source_authority_not_primary", "source_url_not_https",
        "invalid_event_timestamps", "review_predates_retrieval",
        "retrieval_predates_publication", "not_retrieved_by_knowledge_cutoff",
        "not_reviewed_by_knowledge_cutoff",
    }

    for event in events:
        if not isinstance(event, dict):
            raise ValueError("deduction events must be objects")
        if event.get("competition") != competition or event.get("season") != season:
            raise ValueError("deduction event competition/season scope mismatch")

        event_id = str(event.get("event_id") or "")
        team_id = str(event.get("team_id") or "")
        if not event_id:
            excluded_events.append({"event_id": None, "team_id": team_id or None, "reason": "missing_event_id"})
            continue
        if event_id in seen_event_ids:
            excluded_events.append({"event_id": event_id, "team_id": team_id or None, "reason": "duplicate_event_id"})
            continue
        seen_event_ids.add(event_id)
        if team_id not in base:
            excluded_events.append({"event_id": event_id, "team_id": team_id or None, "reason": "unknown_team_id"})
            continue

        delta = event.get("points_delta")
        if not isinstance(delta, int) or isinstance(delta, bool) or delta >= 0:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "invalid_points_delta"})
            continue
        if event.get("evidence_status") != "OFFICIAL_PRIMARY_CONFIRMED":
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "not_official_primary_confirmed"})
            continue
        if event.get("source_authority") not in {"competition_organiser", "governing_body"}:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "source_authority_not_primary"})
            continue
        source_url = event.get("source_url")
        if not isinstance(source_url, str) or not source_url.startswith("https://"):
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "source_url_not_https"})
            continue

        payload_hash = event.get("payload_sha256")
        evidence_refs = event.get("evidence_refs")
        required_text = (
            "source_publisher", "decision_ref", "retained_artifact_ref",
            "reviewer_id", "review_status",
        )
        complete = all(isinstance(event.get(field), str) and event[field].strip() for field in required_text)
        complete = complete and event.get("review_status") == "APPROVED"
        complete = complete and isinstance(payload_hash, str) and len(payload_hash) == 64
        complete = complete and all(char in "0123456789abcdef" for char in payload_hash or "")
        complete = complete and isinstance(evidence_refs, list) and bool(evidence_refs)
        complete = complete and all(isinstance(ref, str) and ref.strip() for ref in evidence_refs or [])
        if not complete:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "incomplete_official_evidence"})
            continue

        try:
            effective_at = _parse_aware_utc(event.get("effective_at_utc"), "effective_at_utc")
            published_at = _parse_aware_utc(event.get("official_published_at_utc"), "official_published_at_utc")
            retrieved_at = _parse_aware_utc(event.get("retrieved_at_utc"), "retrieved_at_utc")
            reviewed_at = _parse_aware_utc(event.get("reviewed_at_utc"), "reviewed_at_utc")
        except ValueError:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "invalid_event_timestamps"})
            continue
        if reviewed_at < retrieved_at:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "review_predates_retrieval"})
            continue
        if retrieved_at < published_at:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "retrieval_predates_publication"})
            continue
        if effective_at > as_of:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "not_effective_by_as_of"})
            continue
        if published_at > as_of:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "not_published_by_as_of"})
            continue
        if retrieved_at > knowledge_cutoff:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "not_retrieved_by_knowledge_cutoff"})
            continue
        if reviewed_at > knowledge_cutoff:
            excluded_events.append({"event_id": event_id, "team_id": team_id, "reason": "not_reviewed_by_knowledge_cutoff"})
            continue

        deltas[team_id] += delta
        counts[team_id] += 1
        applied_events.append({
            "event_id": event_id,
            "team_id": team_id,
            "points_delta": delta,
            "effective_at_utc": effective_at.isoformat().replace("+00:00", "Z"),
            "official_published_at_utc": published_at.isoformat().replace("+00:00", "Z"),
            "decision_ref": event["decision_ref"],
            "source_url": source_url,
            "payload_sha256": payload_hash,
            "retained_artifact_ref": event["retained_artifact_ref"],
        })

    non_temporal_gaps = any(
        event["reason"] in evidence_gap_reasons for event in excluded_events
    )
    retrospective = knowledge_cutoff != as_of
    model_feature_eligible = (
        event_coverage_status == "OFFICIAL_REGISTER_COMPLETE"
        and not retrospective
        and not non_temporal_gaps
    )
    absence_not_proof = event_coverage_status != "OFFICIAL_REGISTER_COMPLETE" or non_temporal_gaps

    output = []
    for row in standings:
        team_id = str(row["team_id"])
        output.append({
            **row,
            "points_before_deductions": base[team_id],
            "explicit_deduction_points_delta": int(deltas[team_id]),
            "deduction_events_applied": counts[team_id],
            "applied_deduction_event_ids": [
                event["event_id"] for event in applied_events if event["team_id"] == team_id
            ],
            "points_after_explicit_deductions": base[team_id] + deltas[team_id],
            "points": base[team_id] + deltas[team_id],
            "deduction_event_status": (
                "EXPLICIT_EVENTS_APPLIED" if counts[team_id] else "NO_EVENT_APPLIED_AT_AS_OF"
            ),
            "deduction_event_coverage_status": event_coverage_status,
            "model_feature_eligible": model_feature_eligible,
            "absence_of_event_is_not_proof_of_no_deduction": absence_not_proof,
        })

    return {
        "competition": competition,
        "season": season,
        "as_of_utc": as_of.isoformat().replace("+00:00", "Z"),
        "knowledge_cutoff_utc": knowledge_cutoff.isoformat().replace("+00:00", "Z"),
        "evidence_knowledge_mode": (
            "AS_OF_KNOWN_EVIDENCE" if not retrospective
            else "RETROSPECTIVE_OFFICIAL_RECONSTRUCTION"
        ),
        "event_coverage_status": event_coverage_status,
        "event_coverage_evidence": coverage_evidence_output,
        "model_feature_eligible": model_feature_eligible,
        "applied_events": applied_events,
        "excluded_events": excluded_events,
        "rows": output,
        "policy": "AS_OF_OFFICIAL_PRIMARY_CONFIRMED_EVENTS_ONLY_NO_ARITHMETIC_INFERENCE",
    }


def classify_segunda_suspended_match(cause_resolved_within_24h: bool | None) -> dict[str, Any]:
    """Return Article 31 timing treatment; never choose or schedule a new date."""
    if cause_resolved_within_24h is True:
        status = "CONTINUATION_WITHIN_24H_WINDOW_IF_POSSIBLE"
    elif cause_resolved_within_24h is False:
        status = "NEW_DATE_REQUIRES_LALIGA_DECISION_AFTER_HEARING_CLUBS_AND_RFEF"
    else:
        status = "POSTPONEMENT_TIMING_UNRESOLVED"
    return {
        "status": status,
        "auto_schedule": False,
        "article": 31,
        "note": "Away team remains in or near the locality so play can resume within the following 24 hours if the cause ends.",
    }


def classify_segunda_table_scope(
    competition: str, season: str, stage: str
) -> dict[str, Any]:
    """Keep regular league and promotion play-off tables in separate scopes."""
    if competition != "Segunda División" or season != "2026/27":
        return {"status": "UNKNOWN_COMPETITION_OR_SEASON_SCOPE", "table_scope": None}
    if stage == "regular_league":
        return {
            "status": "VERIFIED_REGULAR_LEAGUE_SCOPE",
            "table_scope": "REGULAR_LEAGUE_CLASSIFICATION_42_MATCHDAYS_HOME_AND_AWAY",
            "promotion_playoff_positions": [3, 4, 5, 6],
        }
    if stage == "promotion_playoff":
        return {
            "status": "SEPARATE_PROMOTION_PLAYOFF_SCOPE",
            "table_scope": "PROMOTION_PLAYOFF_SEPARATE_SCOPE",
            "promotion_playoff_positions": [3, 4, 5, 6],
        }
    return {"status": "UNKNOWN_STAGE_NOT_INFERRED", "table_scope": None}


def rank_dfl_two_club_tie(
    rows: list[dict[str, Any]],
    *,
    both_direct_fixtures_played: bool,
    classification_stage: str = "ongoing_season",
) -> dict[str, Any]:
    """Apply the DFL §2(3) two-club tie sequence without inventing missing evidence.

    This evaluator is limited to two clubs in the 2026/27 Bundesliga or
    2. Bundesliga. Before both direct fixtures have been played, only overall
    goal difference and goals scored apply. Later criteria are used only when
    both direct fixtures are confirmed played. The neutral-venue decider is
    available only for final classification, never for a live table.
    """
    if not isinstance(both_direct_fixtures_played, bool):
        return {"status": "INVALID_HEAD_TO_HEAD_COMPLETION_FLAG", "ordered_team_ids": []}
    if classification_stage not in {"ongoing_season", "final_classification"}:
        return {"status": "UNKNOWN_CLASSIFICATION_STAGE", "ordered_team_ids": []}
    if len(rows) != 2 or any(not isinstance(row, dict) for row in rows):
        return {"status": "INVALID_TWO_CLUB_INPUT", "ordered_team_ids": []}
    ids = [str(row.get("team_id") or "") for row in rows]
    if not all(ids) or len(set(ids)) != 2:
        return {"status": "INVALID_TEAM_IDENTITY", "ordered_team_ids": []}

    live_fields = ("overall_goal_difference", "overall_goals_scored")
    if any(not all(_number(row.get(field)) for field in live_fields) for row in rows):
        return {
            "status": "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING",
            "ordered_team_ids": [],
        }

    def key(row: dict[str, Any], fields: tuple[str, ...]) -> tuple[float, ...]:
        return tuple(float(row[field]) for field in fields)

    ranked = sorted(
        rows,
        key=lambda row: (
            -float(row["overall_goal_difference"]),
            -float(row["overall_goals_scored"]),
        ),
    )
    first_live = key(ranked[0], live_fields)
    second_live = key(ranked[1], live_fields)
    if first_live != second_live:
        return {
            "status": "ORDERED_BY_DFL_LIVE_CRITERIA",
            "ordered_team_ids": [str(row["team_id"]) for row in ranked],
            "criteria_applied": ["overall_goal_difference", "overall_goals_scored"],
        }

    if not both_direct_fixtures_played:
        return {
            "status": "SHARED_TABLE_POSITION_BOTH_DIRECT_FIXTURES_NOT_COMPLETED",
            "ordered_team_ids": [],
            "criteria_applied": ["overall_goal_difference", "overall_goals_scored"],
        }

    later_fields = (
        "head_to_head_goal_difference",
        "head_to_head_away_goals",
        "total_away_goals",
    )
    if any(not all(_number(row.get(field)) for field in later_fields) for row in rows):
        return {
            "status": "UNRESOLVED_REQUIRED_TIE_BREAK_EVIDENCE_MISSING",
            "ordered_team_ids": [],
            "criteria_applied": ["overall_goal_difference", "overall_goals_scored"],
        }

    full_fields = live_fields + later_fields
    ranked = sorted(
        rows,
        key=lambda row: tuple(-float(row[field]) for field in full_fields),
    )
    first_key = tuple(float(ranked[0][field]) for field in full_fields)
    second_key = tuple(float(ranked[1][field]) for field in full_fields)
    if first_key != second_key:
        return {
            "status": "ORDERED_BY_DFL_DIRECT_COMPARISON_CRITERIA",
            "ordered_team_ids": [str(row["team_id"]) for row in ranked],
            "criteria_applied": list(full_fields),
        }
    if classification_stage == "final_classification":
        return {
            "status": "NEUTRAL_VENUE_DECIDER_REQUIRED",
            "ordered_team_ids": [],
            "decider": "DFL_DESIGNATED_NEUTRAL_VENUE_MATCH",
            "criteria_applied": list(full_fields),
        }
    return {
        "status": "SHARED_TABLE_POSITION_ALL_IN_SEASON_CRITERIA_EXHAUSTED",
        "ordered_team_ids": [],
        "criteria_applied": list(full_fields),
    }
