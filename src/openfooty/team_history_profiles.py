"""Read-only canonical team history profiles for prediction response v2.

Only completed, provenance-backed results are included. Team and opponent
identities must resolve through approved source links in the exact
source/competition/season scope. No collection, writes, imputation or promotion.
"""
from __future__ import annotations

from collections import defaultdict
import json
from datetime import datetime
from math import isfinite
import re
from typing import Any

from .identity_registry import validate_identity_registry_snapshot
from .prediction_data_adapter import _kickoff_utc, _provenance

PROFILE_VERSION = "openfooty-canonical-team-history-profile-v1"
MINIMUM_HISTORY_MATCHES = 10


def _history_provenance(row: dict[str, str]) -> dict[str, Any] | None:
    """Require stable source identity, HTTPS location, retrieval time and row hash.

    OpenFootball publishes no provider-native match ID, so its normalized
    fixture ID is the stable record identifier. The kind is recorded explicitly
    rather than presenting the normalized ID as a provider-native value.
    """
    provenance = _provenance(row)
    record_hash = (row.get("record_hash") or "").strip().lower()
    source_record_id = (row.get("source_record_id") or "").strip()
    if not source_record_id and row.get("source_id") == "openfootball_football_json":
        source_record_id = (row.get("fixture_id") or "").strip()
    source_url = (row.get("source_url") or "").strip()
    if (
        provenance is None
        or not source_record_id
        or not source_url.startswith(("https://", "http://"))
        or not re.fullmatch(r"[0-9a-f]{64}", record_hash)
    ):
        return None
    return {
        **provenance,
        "source_record_id": source_record_id,
        "record_hash": record_hash,
        "payload_sha256": (row.get("payload_sha256") or "").strip() or None,
        "raw_evidence_ref": (row.get("raw_evidence_ref") or row.get("correction_ref") or "").strip() or None,
    }


def _source_unchanged_as_of(provenance: dict[str, Any], target_kickoff: datetime) -> bool:
    """Reject source rows updated at or after the target kickoff."""
    value = provenance.get("source_updated_at_utc")
    if not value:
        return True
    try:
        updated = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return updated.tzinfo is not None and updated.utcoffset() is not None and updated < target_kickoff


def _retrieved_before(provenance: dict[str, Any], cutoff: datetime) -> bool:
    """Reject a result whose source row was retrieved at or after the cutoff."""
    value = provenance.get("retrieved_at_utc")
    if not value:
        return False
    try:
        retrieved = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return retrieved.tzinfo is not None and retrieved.utcoffset() is not None and retrieved < cutoff


def _approved_links(registry: dict[str, Any]) -> dict[tuple[str, str, str, str], list[str]]:
    validate_identity_registry_snapshot(registry)
    teams = {row["canonical_team_id"]: row for row in registry["canonical_teams"]}
    links: dict[tuple[str, str, str, str], list[str]] = defaultdict(list)
    for row in registry["source_links"]:
        team = teams.get(row.get("canonical_team_id"))
        if row.get("link_status") != "approved" or not team:
            continue
        if team.get("identity_status") != "evidence_reviewed":
            continue
        key = (
            str(row.get("source_id") or "").strip(),
            str(row.get("source_team_id") or "").strip(),
            str(row.get("source_competition_id") or "").strip(),
            str(row.get("source_season_id") or "").strip(),
        )
        links[key].append(row["canonical_team_id"])
    return links


def build_team_history_profile(
    *,
    canonical_team_id: str,
    team_name: str,
    source_id: str,
    competition_id: str,
    season_id: str,
    selected_kickoff_utc: str,
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    statistics: list[dict[str, str]],
    teams: list[dict[str, str]],
    team_registry: dict[str, Any],
    history_season_ids: list[str] | None = None,
    model_feature_observations: list[dict[str, str]] | None = None,
) -> tuple[dict[str, Any] | None, list[str], list[dict[str, str]]]:
    """Build a profile from the target season and, when supplied, its immediate predecessor."""
    links = _approved_links(team_registry)
    active_season_ids = list(dict.fromkeys(history_season_ids or [season_id]))
    if season_id not in active_season_ids or len(active_season_ids) > 2:
        raise ValueError("history_season_ids must contain the target season and at most one preceding season")
    if any(not isinstance(value, str) or not value.strip() for value in active_season_ids):
        raise ValueError("history_season_ids must contain non-empty season IDs")
    active_season_ids = [value.strip() for value in active_season_ids]
    diagnostics: list[str] = []
    invalid: list[dict[str, str]] = []
    team_names = {row.get("team_id", ""): row.get("name") or None for row in teams}
    canonical_names = {
        row.get("canonical_team_id", ""): row.get("canonical_name") or None
        for row in team_registry.get("canonical_teams") or []
    }
    selected = datetime.fromisoformat(selected_kickoff_utc.replace("Z", "+00:00"))
    if selected.tzinfo is None or selected.utcoffset() is None:
        raise ValueError("selected_kickoff_utc must be timezone-aware")

    # Canonical fixtures and results are provider-neutral. A target fixture
    # collected from one provider may have history from another provider, so
    # history is joined on canonical fixture identity, not on fixture source.
    result_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in results:
        result_rows[row.get("fixture_id", "")].append(row)
    # Canonical statistics are provider-neutral and keyed by canonical fixture.
    # A fixture collected from one provider may legitimately carry statistics
    # promoted from another provider, so do not filter on the fixture source.
    stats_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in statistics:
        stats_rows[row.get("fixture_id", "")].append(row)
    model_feature_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in model_feature_observations or []:
        if row.get("source_id") == source_id:
            model_feature_rows[(row.get("source_record_id") or row.get("match_id") or "").strip()].append(row)

    history: list[tuple[str, dict[str, Any]]] = []
    fixture_id_counts: dict[tuple[str, str], int] = defaultdict(int)
    for fixture in fixtures:
        if (
            fixture.get("competition_id") == competition_id
            and fixture.get("season_id") in active_season_ids
        ):
            fixture_id_counts[(fixture.get("season_id"), (fixture.get("fixture_id") or "").strip())] += 1
    for fixture in fixtures:
        fixture_season_id = fixture.get("season_id")
        if (
            fixture.get("competition_id") != competition_id
            or fixture_season_id not in active_season_ids
        ):
            continue
        fixture_id = (fixture.get("fixture_id") or "").strip()
        if not fixture_id or fixture_id_counts[(fixture_season_id, fixture_id)] != 1:
            if fixture_id and fixture_id_counts[(fixture_season_id, fixture_id)] > 1:
                invalid.append({"field": "history.fixture_id", "reason": "Duplicate fixture identity in the requested scope."})
            continue
        home_source = fixture.get("home_team_id", "")
        away_source = fixture.get("away_team_id", "")
        fixture_source_id = (fixture.get("source_id") or "").strip()
        home_canonical_ids = links.get(
            (fixture_source_id, home_source, competition_id, fixture_season_id), []
        )
        away_canonical_ids = links.get(
            (fixture_source_id, away_source, competition_id, fixture_season_id), []
        )
        is_home = canonical_team_id in home_canonical_ids
        is_away = canonical_team_id in away_canonical_ids
        if is_home == is_away:
            continue
        if (fixture.get("status") or "").strip().casefold() not in {"finished", "completed", "played", "ft"}:
            continue
        kickoff, kickoff_error = _kickoff_utc(fixture)
        if not kickoff or kickoff_error:
            diagnostics.append("history_fixture_kickoff_unresolved")
            continue
        kickoff_dt = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        if kickoff_dt >= selected:
            continue
        matching_results = result_rows.get(fixture_id, [])
        if len(matching_results) != 1:
            if len(matching_results) > 1:
                invalid.append({"field": "history.result", "reason": f"Multiple result rows exist for fixture {fixture_id}."})
            else:
                diagnostics.append("history_completed_fixture_result_missing")
            continue
        result = matching_results[0]
        if (result.get("result_status") or "").strip().casefold() not in {"final", "completed", "finished", "ft"}:
            continue
        result_provenance = _history_provenance(result)
        fixture_provenance = _history_provenance(fixture)
        if result_provenance is None or fixture_provenance is None:
            diagnostics.append("history_result_or_fixture_provenance_missing")
            continue
        if not _source_unchanged_as_of(result_provenance, selected) or not _source_unchanged_as_of(fixture_provenance, selected):
            invalid.append({"field": "history.source_updated_at_utc", "reason": f"Source evidence for fixture {fixture_id} was updated at or after target kickoff."})
            continue
        if not _retrieved_before(result_provenance, selected):
            diagnostics.append("history_result_retrieved_at_or_after_forecast_time")
            continue
        score_semantics = (result.get("score_semantics") or "provider_final").strip()
        score_correction = None
        score_provenance = None
        if source_id == "openligadb":
            native_record_id = (fixture.get("source_record_id") or fixture_id).strip()
            feature_matches = model_feature_rows.get(native_record_id, [])
            if len(feature_matches) != 1:
                diagnostics.append(
                    "history_openligadb_model_feature_score_missing_or_ambiguous"
                )
                continue
            feature_row = feature_matches[0]
            score_provenance = _history_provenance(feature_row)
            if score_provenance is None:
                diagnostics.append("history_openligadb_model_feature_provenance_missing")
                continue
            if not _source_unchanged_as_of(score_provenance, selected):
                diagnostics.append("history_openligadb_model_feature_updated_after_target")
                continue
            if (feature_row.get("model_feature_status") or "").strip().casefold() != "completed":
                diagnostics.append("history_openligadb_model_feature_status_not_completed")
                continue
            identity_status = (feature_row.get("fixture_identity_status") or "").strip().upper()
            if identity_status not in {"MATCHED", "NOT_APPLICABLE"}:
                diagnostics.append("history_openligadb_fixture_identity_not_verified")
                continue
            score_provenance["validation_status"] = identity_status
            try:
                feature_score = json.loads(feature_row.get("model_feature_score_json") or "null")
            except json.JSONDecodeError:
                feature_score = None
            if not isinstance(feature_score, dict) or feature_score.get("result_type") != "After90Minutes":
                diagnostics.append("history_openligadb_regulation_score_semantics_unverified")
                continue
            score_semantics = "After90Minutes"
            try:
                home_goals = int(feature_score["home"])
                away_goals = int(feature_score["away"])
                if home_goals < 0 or away_goals < 0:
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                invalid.append({"field": "history.model_feature_score", "reason": f"Missing or invalid regulation-time score for fixture {fixture_id}."})
                continue
            try:
                score_correction = json.loads(feature_row.get("model_feature_correction_json") or "null")
            except json.JSONDecodeError:
                score_correction = None
                invalid.append({"field": "history.score_correction", "reason": f"Malformed score correction JSON for fixture {fixture_id}."})
                continue
            if score_correction is not None:
                correction_urls = score_correction.get("source_urls") if isinstance(score_correction, dict) else None
                correction_id = score_correction.get("correction_id") if isinstance(score_correction, dict) else None
                correction_basis = score_correction.get("basis") if isinstance(score_correction, dict) else None
                if (
                    not correction_id or not correction_basis
                    or not isinstance(correction_urls, list) or not correction_urls
                    or not score_correction.get("verified_at_utc")
                ):
                    diagnostics.append("history_score_correction_lineage_incomplete")
                    continue
                try:
                    correction_time = datetime.fromisoformat(
                        str(score_correction["verified_at_utc"]).replace("Z", "+00:00")
                    )
                except (TypeError, ValueError):
                    diagnostics.append("history_score_correction_timestamp_invalid")
                    continue
                if correction_time.tzinfo is None or correction_time.utcoffset() is None or correction_time >= selected:
                    diagnostics.append("history_score_correction_not_verified_before_target")
                    continue
        else:
            if score_semantics != "provider_final":
                diagnostics.append("history_result_score_semantics_unverified")
                continue
            try:
                home_goals = int(result["home_score"])
                away_goals = int(result["away_score"])
                if home_goals < 0 or away_goals < 0:
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                invalid.append({"field": "history.score", "reason": f"Missing or invalid non-negative integer score for fixture {fixture_id}."})
                continue

        opponent_source = away_source if is_home else home_source
        opponent_key = (fixture_source_id, opponent_source, competition_id, fixture_season_id)
        opponent_ids = links.get(opponent_key, [])
        if len(opponent_ids) != 1:
            diagnostics.append("history_opponent_identity_unresolved_or_ambiguous")
            continue
        opponent_id = opponent_ids[0]
        stat_values: dict[str, float] = {}
        stat_provenance: list[dict[str, Any]] = []
        accepted_team_ids = set(home_canonical_ids if is_home else away_canonical_ids)
        accepted_team_ids.add(home_source if is_home else away_source)
        rejected_team_ids = set(away_canonical_ids if is_home else home_canonical_ids)
        rejected_team_ids.add(away_source if is_home else home_source)
        for stat in stats_rows.get(fixture_id, []):
            stat_team_id = (stat.get("team_id") or "").strip()
            if stat_team_id not in accepted_team_ids:
                if stat_team_id and stat_team_id not in rejected_team_ids:
                    diagnostics.append("history_statistic_team_identity_not_resolved")
                continue
            try:
                value = float(stat.get("value", ""))
            except (TypeError, ValueError):
                invalid.append({"field": "history.statistics", "reason": f"Invalid statistic value for fixture {fixture_id}."})
                continue
            stat_name = (stat.get("statistic") or "").strip()
            provenance = _history_provenance(stat)
            if not stat_name or provenance is None or not _source_unchanged_as_of(provenance, selected):
                diagnostics.append("history_statistic_provenance_or_name_missing_or_updated_after_target")
                continue
            if not isfinite(value):
                invalid.append({"field": "history.statistics", "reason": f"Non-finite statistic value for fixture {fixture_id}."})
                continue
            if stat_name in stat_values:
                invalid.append({"field": "history.statistics", "reason": f"Duplicate statistic {stat_name!r} for fixture {fixture_id}."})
                stat_values.pop(stat_name, None)
                continue
            stat_values[stat_name] = value
            stat_provenance.append(provenance)

        goals_for = home_goals if is_home else away_goals
        goals_against = away_goals if is_home else home_goals
        match = {
            "source_fixture_id": fixture_id,
            "competition_id": competition_id,
            "season_id": fixture_season_id,
            "kickoff_at_utc": kickoff,
            "venue": "home" if is_home else "away",
            "canonical_opponent_id": opponent_id,
            "opponent_name": canonical_names.get(opponent_id) or team_names.get(opponent_source),
            "goals_for": goals_for,
            "goals_against": goals_against,
            "score_semantics": score_semantics,
            "score_correction": score_correction,
            "score_provenance": score_provenance,
            "statistics": stat_values,
            "source_provenance": [fixture_provenance, result_provenance, *stat_provenance],
        }
        history.append((kickoff, match))

    history.sort(key=lambda item: item[0])
    recent = [row for _, row in history[-MINIMUM_HISTORY_MATCHES:]]
    if len(recent) < MINIMUM_HISTORY_MATCHES:
        diagnostics.append("history_fewer_than_10_verified_completed_matches")
    profile = {
        "canonical_team_id": canonical_team_id,
        "team_name": team_name,
        "profile_version": PROFILE_VERSION,
        "history_match_count": len(recent),
        "history_complete": len(recent) == MINIMUM_HISTORY_MATCHES,
        "recent_matches": recent,
        "availability": None,
        "source_provenance": [
            provenance
            for match in recent
            for provenance in match["source_provenance"]
        ],
    }
    return profile, sorted(set(diagnostics)), invalid
