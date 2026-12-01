"""Deterministic offline reconstruction of competition standings from validated results.

No collection or writes occur here. Missing rule or event evidence remains unresolved.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

FINAL_FIXTURE_STATES = {"finished", "completed", "played", "ft"}
FINAL_RESULT_STATES = {"final", "finished", "completed", "ft"}
PROVENANCE_REQUIRED = ("source_id", "source_record_id", "record_sha256", "source_url", "retrieved_at_utc", "validation_status")


class StandingsReconstructionError(ValueError):
    """Input cannot be safely interpreted within the requested scope."""


def _instant(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise StandingsReconstructionError(f"{field} must be a timezone-aware ISO timestamp")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise StandingsReconstructionError(f"{field} must be a timezone-aware ISO timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise StandingsReconstructionError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _valid_provenance(value: Any, cutoff: datetime, knowledge: datetime) -> bool:
    if not isinstance(value, list) or not value:
        return False
    for item in value:
        if not isinstance(item, Mapping):
            return False
        if any(not isinstance(item.get(key), str) or not item[key].strip() for key in PROVENANCE_REQUIRED):
            return False
        digest = item["record_sha256"]
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            return False
        if not item["source_url"].startswith("https://") or item["validation_status"] != "VERIFIED":
            return False
        try:
            retrieved = _instant(item["retrieved_at_utc"], "retrieved_at_utc")
            updated = _instant(item["source_updated_at_utc"], "source_updated_at_utc") if item.get("source_updated_at_utc") else None
        except StandingsReconstructionError:
            return False
        if retrieved > knowledge or (updated is not None and updated > cutoff):
            return False
    return True


def _empty_stats() -> dict[str, int]:
    return {"played": 0, "wins": 0, "draws": 0, "losses": 0, "goals_for": 0, "goals_against": 0, "goal_difference": 0, "clean_sheets": 0}


def _apply_match(stats: dict[str, int], goals_for: int, goals_against: int) -> None:
    stats["played"] += 1
    stats["goals_for"] += goals_for
    stats["goals_against"] += goals_against
    stats["goal_difference"] += goals_for - goals_against
    stats["clean_sheets"] += int(goals_against == 0)
    if goals_for > goals_against:
        stats["wins"] += 1
    elif goals_for == goals_against:
        stats["draws"] += 1
    else:
        stats["losses"] += 1


def reconstruct_standings_asof(
    teams: list[dict[str, Any]],
    matches: list[dict[str, Any]],
    *,
    competition: str,
    season: str,
    as_of_utc: str,
    knowledge_cutoff_utc: str,
    points_system: Mapping[str, Any] | None = None,
    events: list[dict[str, Any]] | None = None,
    event_coverage_status: str = "UNKNOWN",
    event_coverage_evidence: dict[str, Any] | None = None,
    result_coverage_status: str = "UNKNOWN",
    result_coverage_evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Reconstruct match-derived performance at an explicit cutoff.

    Any number of teams and fixtures is accepted. Invalid or out-of-scope
    matches are excluded with reasons; no missing result is imputed. Ranking
    remains withheld until a separately reviewed competition rule is applied.
    """
    if not competition or not season:
        raise StandingsReconstructionError("exact competition and season are required")
    if not isinstance(teams, list) or not isinstance(matches, list):
        raise StandingsReconstructionError("teams and matches must be lists")
    if not teams:
        raise StandingsReconstructionError("at least one competition team is required")
    cutoff = _instant(as_of_utc, "as_of_utc")
    knowledge = _instant(knowledge_cutoff_utc, "knowledge_cutoff_utc")
    if knowledge < cutoff:
        raise StandingsReconstructionError("knowledge_cutoff_utc cannot precede as_of_utc")
    if event_coverage_status not in {"OFFICIAL_REGISTER_COMPLETE", "PARTIAL", "UNKNOWN"}:
        raise StandingsReconstructionError("invalid event_coverage_status")
    if result_coverage_status not in {"OFFICIAL_RESULT_REGISTER_COMPLETE", "PARTIAL", "UNKNOWN"}:
        raise StandingsReconstructionError("invalid result_coverage_status")
    if result_coverage_status == "OFFICIAL_RESULT_REGISTER_COMPLETE":
        evidence = result_coverage_evidence
        if not isinstance(evidence, Mapping):
            raise StandingsReconstructionError("complete result coverage requires official coverage evidence")
        if evidence.get("competition") != competition or evidence.get("season") != season:
            raise StandingsReconstructionError("result coverage competition/season mismatch")
        if evidence.get("coverage_status") != "OFFICIAL_RESULT_REGISTER_COMPLETE":
            raise StandingsReconstructionError("result coverage status evidence mismatch")
        if _instant(evidence.get("coverage_as_of_utc"), "result_coverage_as_of_utc") != cutoff:
            raise StandingsReconstructionError("result coverage evidence must match as_of_utc")
        if evidence.get("source_authority") not in {"competition_organiser", "governing_body"}:
            raise StandingsReconstructionError("result coverage evidence requires primary authority")
        for field in ("source_publisher", "retained_artifact_ref", "reviewer_id"):
            if not isinstance(evidence.get(field), str) or not evidence[field].strip():
                raise StandingsReconstructionError(f"result coverage evidence requires {field}")
        if not isinstance(evidence.get("source_url"), str) or not evidence["source_url"].startswith("https://"):
            raise StandingsReconstructionError("result coverage evidence requires HTTPS source_url")
        digest = evidence.get("payload_sha256")
        if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise StandingsReconstructionError("result coverage evidence requires SHA-256")
        refs = evidence.get("evidence_refs")
        if not isinstance(refs, list) or not refs or not all(isinstance(ref, str) and ref.strip() for ref in refs):
            raise StandingsReconstructionError("result coverage evidence requires evidence_refs")
        if evidence.get("review_status") != "APPROVED":
            raise StandingsReconstructionError("result coverage evidence requires APPROVED review")
        retrieved = _instant(evidence.get("retrieved_at_utc"), "result_coverage_retrieved_at_utc")
        reviewed = _instant(evidence.get("reviewed_at_utc"), "result_coverage_reviewed_at_utc")
        if reviewed < retrieved or retrieved > knowledge or reviewed > knowledge:
            raise StandingsReconstructionError("result coverage evidence is not reviewed by knowledge cutoff")

    team_map: dict[str, dict[str, Any]] = {}
    stats: dict[str, dict[str, dict[str, int]]] = {}
    for team in teams:
        if not isinstance(team, dict):
            raise StandingsReconstructionError("team entries must be objects")
        team_id, name = str(team.get("team_id") or ""), team.get("team_name")
        if not team_id or team_id in team_map or not isinstance(name, str) or not name.strip():
            raise StandingsReconstructionError("teams require unique IDs and non-empty names")
        team_map[team_id] = {"team_id": team_id, "team_name": name}
        stats[team_id] = {"overall": _empty_stats(), "home": _empty_stats(), "away": _empty_stats()}

    seen: set[str] = set()
    included: list[str] = []
    opponents: dict[str, list[str]] = {team_id: [] for team_id in team_map}
    excluded: list[dict[str, Any]] = []
    for match in matches:
        if not isinstance(match, dict):
            excluded.append({"fixture_id": None, "reason": "match_not_object"})
            continue
        fixture_id = str(match.get("fixture_id") or "")
        if not fixture_id:
            excluded.append({"fixture_id": None, "reason": "missing_fixture_id"})
            continue
        if fixture_id in seen:
            excluded.append({"fixture_id": fixture_id, "reason": "duplicate_fixture_id"})
            continue
        seen.add(fixture_id)
        if match.get("competition") != competition or match.get("season") != season:
            excluded.append({"fixture_id": fixture_id, "reason": "competition_or_season_mismatch"})
            continue
        if str(match.get("fixture_status") or "").casefold() not in FINAL_FIXTURE_STATES:
            excluded.append({"fixture_id": fixture_id, "reason": "fixture_not_final"})
            continue
        if str(match.get("result_status") or "").casefold() not in FINAL_RESULT_STATES:
            excluded.append({"fixture_id": fixture_id, "reason": "result_not_final"})
            continue
        home_id, away_id = str(match.get("home_team_id") or ""), str(match.get("away_team_id") or "")
        if not home_id or not away_id or home_id == away_id or home_id not in team_map or away_id not in team_map:
            excluded.append({"fixture_id": fixture_id, "reason": "team_identity_unresolved"})
            continue
        try:
            kickoff = _instant(match.get("kickoff_at_utc"), "kickoff_at_utc")
            published = _instant(match.get("result_published_at_utc"), "result_published_at_utc")
        except StandingsReconstructionError:
            excluded.append({"fixture_id": fixture_id, "reason": "invalid_result_timestamps"})
            continue
        if kickoff >= cutoff:
            excluded.append({"fixture_id": fixture_id, "reason": "kickoff_not_before_as_of"})
            continue
        if published > cutoff:
            excluded.append({"fixture_id": fixture_id, "reason": "result_not_published_by_as_of"})
            continue
        if not _valid_provenance(match.get("source_provenance"), cutoff, knowledge):
            excluded.append({"fixture_id": fixture_id, "reason": "result_provenance_unverified_or_out_of_time"})
            continue
        scores = (match.get("home_goals"), match.get("away_goals"))
        if any(not isinstance(score, int) or isinstance(score, bool) or score < 0 for score in scores):
            excluded.append({"fixture_id": fixture_id, "reason": "invalid_final_score"})
            continue
        home_goals, away_goals = scores
        _apply_match(stats[home_id]["overall"], home_goals, away_goals)
        _apply_match(stats[home_id]["home"], home_goals, away_goals)
        _apply_match(stats[away_id]["overall"], away_goals, home_goals)
        _apply_match(stats[away_id]["away"], away_goals, home_goals)
        opponents[home_id].append(away_id)
        opponents[away_id].append(home_id)
        included.append(fixture_id)

    points_valid = (
        isinstance(points_system, Mapping)
        and points_system.get("status") == "OFFICIAL_RULE_VERIFIED"
        and isinstance(points_system.get("evidence_ref"), str)
        and bool(points_system.get("evidence_ref").strip())
        and all(isinstance(points_system.get(key), int) and not isinstance(points_system.get(key), bool) and points_system[key] >= 0 for key in ("win", "draw", "loss"))
    )
    rows: list[dict[str, Any]] = []
    base_rows: list[dict[str, Any]] = []
    for team_id in sorted(team_map):
        overall = stats[team_id]["overall"]
        points_before = overall["wins"] * points_system["win"] + overall["draws"] * points_system["draw"] + overall["losses"] * points_system["loss"] if points_valid else None
        base_rows.append({"team_id": team_id, "points_before_deductions": points_before})
        rows.append({
            **team_map[team_id], "overall": overall, "home": stats[team_id]["home"], "away": stats[team_id]["away"],
            "points_before_deductions": points_before, "points_after_explicit_deductions": None, "points": None,
            "deduction_status": "NOT_EVALUATED_RULES_UNVERIFIED" if not points_valid else "NOT_EVALUATED",
            "table_position": None, "ranking_status": "NOT_RANKED_OFFICIAL_TIE_BREAK_EVIDENCE_REQUIRED",
            "opponent_strength": None, "opponent_strength_status": "NOT_COMPUTED",
        })

    deduction_result = None
    if points_valid:
        from .layer6_competition_rules import apply_explicit_points_deduction_events
        deduction_result = apply_explicit_points_deduction_events(
            base_rows, events or [], competition=competition, season=season,
            as_of_utc=as_of_utc, knowledge_cutoff_utc=knowledge_cutoff_utc,
            event_coverage_status=event_coverage_status, event_coverage_evidence=event_coverage_evidence,
        )
        deduction_by_team = {row["team_id"]: row for row in deduction_result["rows"]}
        for row in rows:
            event_row = deduction_by_team[row["team_id"]]
            row["points_after_explicit_deductions"] = (
                int(event_row["points_after_explicit_deductions"])
                if event_coverage_status == "OFFICIAL_REGISTER_COMPLETE"
                else None
            )
            row["deduction_status"] = event_row["deduction_event_status"]
            if (
                event_coverage_status == "OFFICIAL_REGISTER_COMPLETE"
                and result_coverage_status == "OFFICIAL_RESULT_REGISTER_COMPLETE"
                and deduction_result["model_feature_eligible"]
                and not excluded
            ):
                row["points"] = int(event_row["points"])
                row["deduction_status"] = "OFFICIAL_ASOF_POINTS_RECONCILED"

    fully_reconciled = (
        bool(points_valid)
        and result_coverage_status == "OFFICIAL_RESULT_REGISTER_COMPLETE"
        and event_coverage_status == "OFFICIAL_REGISTER_COMPLETE"
        and deduction_result is not None
        and deduction_result["model_feature_eligible"]
        and not excluded
    )
    row_by_team = {row["team_id"]: row for row in rows}
    for row in rows:
        opponent_ids = sorted(opponents[row["team_id"]])
        if not fully_reconciled:
            row["opponent_strength_status"] = "NOT_COMPUTED_REQUIRES_COMPLETE_VALIDATED_TABLE"
            continue
        opponent_rows = [row_by_team[opponent_id] for opponent_id in opponent_ids]
        if not opponent_rows or any(
            opponent["points"] is None or opponent["overall"]["played"] <= 0
            for opponent in opponent_rows
        ):
            row["opponent_strength_status"] = "INSUFFICIENT_OPPONENT_HISTORY"
            continue
        rates = [
            opponent["points"] / opponent["overall"]["played"]
            for opponent in opponent_rows
        ]
        row["opponent_strength"] = {
            "method": "MEAN_OPPONENT_POINTS_PER_MATCH",
            "opponent_match_count": len(opponent_ids),
            "unique_opponent_count": len(set(opponent_ids)),
            "opponent_team_ids": opponent_ids,
            "mean_opponent_points_per_match": round(sum(rates) / len(rates), 6),
        }
        row["opponent_strength_status"] = "MEAN_OPPONENT_POINTS_PER_MATCH"
    opponent_strength_status = (
        "NOT_COMPUTED_REQUIRES_COMPLETE_VALIDATED_TABLE"
        if not fully_reconciled
        else (
            "COMPUTED_FOR_ALL_TEAMS"
            if all(row["opponent_strength"] is not None for row in rows)
            else "PARTIAL_INSUFFICIENT_OPPONENT_HISTORY"
        )
    )
    return {
        "contract_version": "openfooty-standings-reconstruction-v1",
        "competition": competition, "season": season,
        "as_of_utc": cutoff.isoformat().replace("+00:00", "Z"),
        "knowledge_cutoff_utc": knowledge.isoformat().replace("+00:00", "Z"),
        "evidence_knowledge_mode": "AS_OF_KNOWN_EVIDENCE" if knowledge == cutoff else "RETROSPECTIVE_OFFICIAL_RECONSTRUCTION",
        "included_fixture_ids": included, "excluded_fixtures": excluded, "rows": rows,
        "points_system_status": "OFFICIAL_RULE_VERIFIED" if points_valid else "UNVERIFIED",
        "points_system_evidence_ref": points_system.get("evidence_ref") if points_valid else None,
        "points_system": (
            {"win": points_system["win"], "draw": points_system["draw"], "loss": points_system["loss"], "evidence_ref": points_system["evidence_ref"]}
            if points_valid else None
        ),
        "event_coverage_status": event_coverage_status,
        "result_coverage_status": result_coverage_status,
        "result_coverage_evidence_ref": result_coverage_evidence.get("retained_artifact_ref") if isinstance(result_coverage_evidence, Mapping) else None,
        "applied_events": deduction_result["applied_events"] if deduction_result else [],
        "excluded_events": deduction_result["excluded_events"] if deduction_result else [],
        "table_ranking_status": "NOT_APPLIED_OFFICIAL_COMPETITION_RULE_REQUIRED",
        "opponent_strength_status": opponent_strength_status,
        "standings_status": "RECONSTRUCTED_WITH_UNRESOLVED_EVIDENCE",
        "reconciliation_status": "RESULTS_AND_POINTS_RECONCILED" if fully_reconciled else "INCOMPLETE_EVIDENCE_OR_EXCLUSIONS",
        "canonical_standings_eligible": False,
        "model_feature_eligible": False,
        "policy": "VALIDATED_FINAL_RESULTS_ONLY_EXPLICIT_ASOF_NO_IMPUTATION_NO_UNVERIFIED_RANKING",
    }
