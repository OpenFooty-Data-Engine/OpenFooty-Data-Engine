"""Rule-evidence-gated ranking for supported Layer 6 table scopes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from .layer6_standings_reconstruction import _valid_provenance
from .layer6_competition_rules import (
    rank_dfl_two_club_tie,
    rank_primera_two_club_tie,
    rank_segunda_two_club_tie,
)


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _rule_scope(competition: str, season: str) -> str | None:
    if competition in {"Bundesliga", "2. Bundesliga"} and season == "2026/27":
        return "DFL_2026_27"
    if competition == "Primera División" and season == "2026/27":
        return "RFEF_PRIMERA_2026_27"
    if competition == "Segunda División" and season == "2026/27":
        return "RFEF_SEGUNDA_2026_27"
    return None


def _blocked(reconstruction: Mapping[str, Any], reasons: list[str]) -> dict[str, Any]:
    return {
        "contract_version": "openfooty-table-ranking-v1",
        "competition": reconstruction.get("competition"),
        "season": reconstruction.get("season"),
        "as_of_utc": reconstruction.get("as_of_utc"),
        "ranking_status": "BLOCKED_RULE_EVIDENCE_OR_INPUT",
        "blocked_reasons": sorted(set(reasons)),
        "rows": [],
        "rule_evidence_ref": None,
        "rule_id": None,
        "classification_stage": None,
        "canonical_standings_eligible": False,
        "model_feature_eligible": False,
    }


def _validate_rule_evidence(
    reconstruction: Mapping[str, Any], evidence: Mapping[str, Any], expected_rule_id: str
) -> list[str]:
    reasons: list[str] = []
    if evidence.get("rule_id") != expected_rule_id or evidence.get("status") != "OFFICIAL_RULE_VERIFIED":
        reasons.append("official_rule_id_or_status_not_verified")
    if evidence.get("source_authority") not in {"competition_organiser", "governing_body"}:
        reasons.append("rule_source_authority_not_primary")
    for field in ("source_publisher", "retained_artifact_ref", "reviewer_id", "evidence_ref"):
        if not isinstance(evidence.get(field), str) or not evidence[field].strip():
            reasons.append(f"missing_rule_{field}")
    if not isinstance(evidence.get("source_url"), str) or not evidence["source_url"].startswith("https://"):
        reasons.append("rule_source_url_not_https")
    digest = evidence.get("payload_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        reasons.append("rule_payload_sha256_invalid")
    if evidence.get("review_status") != "APPROVED":
        reasons.append("rule_review_not_approved")
    as_of = _instant(reconstruction.get("as_of_utc"))
    knowledge = _instant(reconstruction.get("knowledge_cutoff_utc"))
    published = _instant(evidence.get("official_published_at_utc"))
    effective = _instant(evidence.get("effective_from_utc"))
    retrieved = _instant(evidence.get("retrieved_at_utc"))
    reviewed = _instant(evidence.get("reviewed_at_utc"))
    if any(value is None for value in (as_of, knowledge, published, effective, retrieved, reviewed)):
        reasons.append("rule_timestamps_invalid")
    elif (
        published > as_of or effective > as_of or retrieved > knowledge
        or reviewed > knowledge or reviewed < retrieved
    ):
        reasons.append("rule_evidence_not_valid_at_asof_or_knowledge_cutoff")
    return reasons


def rank_standings_asof(
    reconstruction: Mapping[str, Any],
    matches: list[dict[str, Any]],
    *,
    ranking_rules: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Rank a fully reconciled table only for a supported, verified rule scope.

    DFL two-club criteria are evaluated with direct-fixture evidence. RFEF
    two-club and unique mini-table-points criteria are supported for the named
    2026/27 scopes. Unsupported/multi-way unresolved ties stay unranked.
    """
    if not isinstance(reconstruction, Mapping) or not isinstance(matches, list):
        raise ValueError("reconstruction must be an object and matches must be a list")
    competition = reconstruction.get("competition")
    season = reconstruction.get("season")
    expected_rule_id = _rule_scope(str(competition or ""), str(season or ""))
    if expected_rule_id is None:
        return _blocked(reconstruction, ["unsupported_competition_or_season_rule_scope"])
    if (reconstruction.get("reconciliation_status") != "RESULTS_AND_POINTS_RECONCILED" or reconstruction.get("points_system_status") != "OFFICIAL_RULE_VERIFIED" or reconstruction.get("result_coverage_status") != "OFFICIAL_RESULT_REGISTER_COMPLETE" or reconstruction.get("event_coverage_status") != "OFFICIAL_REGISTER_COMPLETE"):
        return _blocked(reconstruction, ["standings_results_and_points_not_fully_reconciled"])
    if reconstruction.get("excluded_fixtures"):
        return _blocked(reconstruction, ["reconstruction_contains_excluded_fixtures"])
    if not isinstance(ranking_rules, Mapping):
        return _blocked(reconstruction, ["official_rule_evidence_missing"])
    reasons = _validate_rule_evidence(reconstruction, ranking_rules, expected_rule_id)
    if reasons:
        return _blocked(reconstruction, reasons)

    stage = ranking_rules.get("classification_stage")
    if expected_rule_id.startswith("RFEF_") and stage != "final_classification":
        return _blocked(reconstruction, ["rfef_final_classification_rule_not_applicable_to_live_table"])
    if expected_rule_id == "DFL_2026_27" and stage not in {"ongoing_season", "final_classification"}:
        return _blocked(reconstruction, ["unknown_dfl_classification_stage"])

    rows = reconstruction.get("rows")
    if not isinstance(rows, list) or not rows:
        return _blocked(reconstruction, ["reconstructed_team_rows_missing"])
    row_map: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            return _blocked(reconstruction, ["reconstructed_team_row_invalid"])
        team_id = str(row.get("team_id") or "")
        if not team_id or team_id in row_map or not isinstance(row.get("points"), int) or isinstance(row.get("points"), bool):
            return _blocked(reconstruction, ["reconstructed_team_identity_or_points_invalid"])
        row_map[team_id] = row

    included_ids = reconstruction.get("included_fixture_ids")
    match_ids: set[str] = set()
    match_rows: list[Mapping[str, Any]] = []
    for match in matches:
        if not isinstance(match, Mapping):
            return _blocked(reconstruction, ["ranking_match_row_invalid"])
        fixture_id = str(match.get("fixture_id") or "")
        if not fixture_id or fixture_id in match_ids:
            return _blocked(reconstruction, ["ranking_match_ids_missing_or_duplicate"])
        match_ids.add(fixture_id)
        if match.get("competition") != competition or match.get("season") != season:
            return _blocked(reconstruction, ["ranking_match_scope_mismatch"])
        if str(match.get("fixture_status") or "").casefold() not in {"finished", "completed", "played", "ft"}:
            return _blocked(reconstruction, ["ranking_match_not_final"])
        if str(match.get("result_status") or "").casefold() not in {"final", "finished", "completed", "ft"}:
            return _blocked(reconstruction, ["ranking_result_not_final"])
        kickoff = _instant(match.get("kickoff_at_utc"))
        published = _instant(match.get("result_published_at_utc"))
        cutoff = _instant(reconstruction.get("as_of_utc"))
        if kickoff is None or published is None or cutoff is None or kickoff >= cutoff or published > cutoff:
            return _blocked(reconstruction, ["ranking_match_outside_asof_cutoff"])
        knowledge = _instant(reconstruction.get("knowledge_cutoff_utc"))
        if knowledge is None or not _valid_provenance(match.get("source_provenance"), cutoff, knowledge):
            return _blocked(reconstruction, ["ranking_match_provenance_unverified_or_out_of_time"])
        home_id, away_id = str(match.get("home_team_id") or ""), str(match.get("away_team_id") or "")
        if home_id not in row_map or away_id not in row_map or home_id == away_id:
            return _blocked(reconstruction, ["ranking_match_team_identity_unresolved"])
        for field in ("home_goals", "away_goals"):
            score = match.get(field)
            if not isinstance(score, int) or isinstance(score, bool) or score < 0:
                return _blocked(reconstruction, ["ranking_match_score_invalid"])
        match_rows.append(match)
    if not isinstance(included_ids, list) or len(included_ids) != len(set(included_ids)) or match_ids != set(included_ids):
        return _blocked(reconstruction, ["ranking_matches_do_not_match_reconstruction_fixture_set"])

    points_groups: dict[int, list[str]] = {}
    for team_id, row in row_map.items():
        points_groups.setdefault(row["points"], []).append(team_id)
    ordered_groups = sorted(points_groups.items(), key=lambda item: item[0], reverse=True)
    ranked_rows: list[dict[str, Any]] = []
    current_position = 1
    unresolved = False
    rule_id = expected_rule_id
    points_system = reconstruction.get("points_system")
    if not isinstance(points_system, Mapping) or any(not isinstance(points_system.get(key), int) or isinstance(points_system.get(key), bool) for key in ("win", "draw", "loss")):
        return _blocked(reconstruction, ["verified_points_system_values_missing"])
    fair_play = ranking_rules.get("fair_play_rank_by_team") or {}
    if not isinstance(fair_play, Mapping):
        return _blocked(reconstruction, ["fair_play_rank_evidence_invalid"])

    for points, team_ids in ordered_groups:
        team_ids = sorted(team_ids)
        result_status = "ORDERED_BY_POINTS"
        criteria: list[str] = ["points"]
        ordered_ids: list[str] = []
        shared_position = False
        if len(team_ids) == 1:
            ordered_ids = team_ids
        elif expected_rule_id == "DFL_2026_27":
            if len(team_ids) != 2:
                result_status = "UNRESOLVED_DFL_MULTI_CLUB_TIE"
            else:
                first, second = team_ids
                pair_matches = [
                    match for match in match_rows
                    if {str(match["home_team_id"]), str(match["away_team_id"])} == {first, second}
                ]
                tie_rows = []
                for team_id in team_ids:
                    h2h_gd = 0
                    h2h_away_goals = 0
                    for match in pair_matches:
                        home_id, away_id = str(match["home_team_id"]), str(match["away_team_id"])
                        home_goals, away_goals = match["home_goals"], match["away_goals"]
                        if team_id == home_id:
                            h2h_gd += home_goals - away_goals
                        else:
                            h2h_gd += away_goals - home_goals
                            h2h_away_goals += away_goals
                    tie_rows.append({
                        "team_id": team_id,
                        "overall_goal_difference": row_map[team_id]["overall"]["goal_difference"],
                        "overall_goals_scored": row_map[team_id]["overall"]["goals_for"],
                        "head_to_head_goal_difference": h2h_gd,
                        "head_to_head_away_goals": h2h_away_goals,
                        "total_away_goals": row_map[team_id]["away"]["goals_for"],
                    })
                ranked = rank_dfl_two_club_tie(
                    tie_rows,
                    both_direct_fixtures_played=len(pair_matches) == 2,
                    classification_stage=stage,
                )
                result_status = ranked["status"]
                ordered_ids = ranked.get("ordered_team_ids", [])
                criteria = ranked.get("criteria_applied", ["points"])
                shared_position = result_status in {"SHARED_TABLE_POSITION_BOTH_DIRECT_FIXTURES_NOT_COMPLETED", "SHARED_TABLE_POSITION_ALL_IN_SEASON_CRITERIA_EXHAUSTED"}
        elif expected_rule_id.startswith("RFEF_"):
            mini_points: dict[str, int] = {team_id: 0 for team_id in team_ids}
            for match in match_rows:
                home_id, away_id = str(match["home_team_id"]), str(match["away_team_id"])
                if home_id not in mini_points or away_id not in mini_points:
                    continue
                home_goals, away_goals = match["home_goals"], match["away_goals"]
                if home_goals > away_goals:
                    mini_points[home_id] += int(points_system["win"])
                    mini_points[away_id] += int(points_system["loss"])
                elif home_goals == away_goals:
                    mini_points[home_id] += int(points_system["draw"])
                    mini_points[away_id] += int(points_system["draw"])
                else:
                    mini_points[away_id] += int(points_system["win"])
                    mini_points[home_id] += int(points_system["loss"])
            if len(team_ids) == 2:
                pair_matches = [match for match in match_rows if {str(match["home_team_id"]), str(match["away_team_id"])} == set(team_ids)]
                if len(pair_matches) != 2:
                    result_status = "UNRESOLVED_DIRECT_FIXTURE_EVIDENCE_MISSING"
                tie_rows = []
                for team_id in team_ids:
                    h2h_gd = 0
                    for match in match_rows:
                        home_id, away_id = str(match["home_team_id"]), str(match["away_team_id"])
                        if {home_id, away_id} != set(team_ids):
                            continue
                        home_goals, away_goals = match["home_goals"], match["away_goals"]
                        h2h_gd += home_goals - away_goals if team_id == home_id else away_goals - home_goals
                    tie_rows.append({
                        "team_id": team_id,
                        "head_to_head_goal_difference": h2h_gd,
                        "overall_goal_difference": row_map[team_id]["overall"]["goal_difference"],
                        "overall_goals_scored": row_map[team_id]["overall"]["goals_for"],
                        "fair_play_rank": fair_play.get(team_id),
                    })
                if result_status != "UNRESOLVED_DIRECT_FIXTURE_EVIDENCE_MISSING":
                    if expected_rule_id == "RFEF_PRIMERA_2026_27":
                        ranked = rank_primera_two_club_tie(tie_rows, competition=competition, season=season)
                    else:
                        ranked = rank_segunda_two_club_tie(tie_rows)
                    result_status = ranked["status"]
                    ordered_ids = ranked.get("ordered_team_ids", [])
                criteria = ["points", "head_to_head_goal_difference", "overall_goal_difference", "overall_goals_scored", "fair_play_rank"]
            else:
                pair_coverage = all(sum(1 for match in match_rows if {str(match["home_team_id"]), str(match["away_team_id"])} == {left, right}) == 2 for index, left in enumerate(team_ids) for right in team_ids[index + 1:])
                grouped: dict[int, list[str]] = {}
                for team_id, mini in mini_points.items():
                    grouped.setdefault(mini, []).append(team_id)
                if pair_coverage and all(len(group) == 1 for group in grouped.values()):
                    ordered_ids = [team for mini in sorted(grouped, reverse=True) for team in grouped[mini]]
                    result_status = "ORDERED_BY_UNIQUE_MINI_TABLE_POINTS"
                    criteria = ["points", "mini_table_points"]
                elif not pair_coverage:
                    result_status = "UNRESOLVED_DIRECT_FIXTURE_EVIDENCE_MISSING"
                    criteria = ["points", "direct_fixture_completeness"]
                else:
                    result_status = "UNRESOLVED_RFEF_MULTI_CLUB_MINI_TABLE_TIE"
                    criteria = ["points", "mini_table_points"]

        if ordered_ids:
            for team_id in ordered_ids:
                ranked_rows.append({
                    "team_id": team_id, "points": points, "table_position": current_position,
                    "position_range_start": current_position, "position_range_end": current_position,
                    "tie_break_status": result_status, "criteria_applied": criteria,
                })
                current_position += 1
        elif shared_position:
            for team_id in team_ids:
                ranked_rows.append({
                    "team_id": team_id, "points": points, "table_position": current_position,
                    "position_range_start": current_position, "position_range_end": current_position,
                    "tie_break_status": result_status, "criteria_applied": criteria,
                })
            current_position += len(team_ids)
        else:
            unresolved = True
            end_position = current_position + len(team_ids) - 1
            for team_id in team_ids:
                ranked_rows.append({
                    "team_id": team_id, "points": points, "table_position": None,
                    "position_range_start": current_position, "position_range_end": end_position,
                    "tie_break_status": result_status, "criteria_applied": criteria,
                })
            current_position = end_position + 1

    return {
        "contract_version": "openfooty-table-ranking-v1",
        "competition": competition, "season": season,
        "as_of_utc": reconstruction["as_of_utc"],
        "ranking_status": "RANKED_WITH_UNRESOLVED_TIES" if unresolved else "RANKED",
        "blocked_reasons": [],
        "rows": ranked_rows,
        "rule_evidence_ref": ranking_rules["evidence_ref"],
        "rule_id": rule_id,
        "classification_stage": stage,
        "canonical_standings_eligible": False,
        "model_feature_eligible": False,
    }
