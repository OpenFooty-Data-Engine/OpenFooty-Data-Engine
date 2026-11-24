"""Build model-feature observations from immutable OpenLigaDB provider rows."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping

from .openligadb import apply_correction_overlay, normalize_match


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _record_hash(record: Mapping[str, object]) -> str:
    return hashlib.sha256(_json(dict(record)).encode("utf-8")).hexdigest()


def build_openligadb_model_feature_rows(
    provider_rows: list[dict[str, str]],
    fixture_identity_rows: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    """Apply source-linked corrections to a separate feature dataset.

    The provider-native observations are read-only inputs. Raw status, scores,
    result payloads and quality flags remain available in their own dataset.
    """
    normalized = []
    for provider in provider_rows:
        if provider.get("source_id") != "openligadb":
            continue
        results = json.loads(provider.get("match_results_json") or "[]")
        if not isinstance(results, list):
            raise ValueError(
                f"OpenLigaDB match_results_json must be an array for event {provider.get('match_id')}"
            )
        try:
            match_id = int(provider["match_id"])
            season = int(provider["league_season"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("OpenLigaDB model-feature input has an invalid event or season ID") from error
        match = {
            "matchID": match_id,
            "matchDateTimeUTC": provider.get("kickoff_utc") or "",
            "leagueShortcut": provider.get("league_shortcut") or "",
            "leagueSeason": season,
            "leagueId": provider.get("league_id"),
            "leagueName": provider.get("league_name"),
            "team1": {
                "teamId": provider.get("team1_id") or "",
                "teamName": provider.get("team1_name") or "",
            },
            "team2": {
                "teamId": provider.get("team2_id") or "",
                "teamName": provider.get("team2_name") or "",
            },
            "matchIsFinished": provider.get("match_finished_flag") == "true",
            "matchResults": results,
        }
        normalized_row = normalize_match(
            match,
            expected_shortcut=str(provider.get("league_shortcut") or ""),
        )
        normalized_row["retrieved_at_utc"] = provider.get("retrieved_at_utc") or ""
        normalized_row["source_url"] = provider.get("source_url") or ""
        normalized_row["source_record_id"] = provider.get("source_record_id") or str(match_id)
        normalized.append(normalized_row)

    corrected = apply_correction_overlay(normalized)
    identity_by_id = {
        str(row["match_id"]): row
        for row in (fixture_identity_rows or [])
        if row.get("league_shortcut") == "la1"
    }
    output = []
    for row in corrected:
        identity = identity_by_id.get(str(row["source_event_id"]), {})
        record = {
            "source_id": "openligadb",
            "league_shortcut": str(row["league_shortcut"]),
            "league_season": str(row["season"]),
            "match_id": str(row["source_event_id"]),
            "home_team": str(row["home_team"]),
            "away_team": str(row["away_team"]),
            "kickoff_utc": str(row["kickoff_utc"]),
            "raw_status": str(row["status"]),
            "raw_match_is_finished": str(row["match_is_finished"]).lower(),
            "raw_full_time_score_json": _json(row["full_time_score"]),
            "raw_half_time_score_json": _json(row["half_time_score"]),
            "raw_result_quality_flags_json": _json(row["result_quality_flags"]),
            "fixture_identity_status": str(
                identity.get("fixture_identity_status")
                or ("NOT_APPLICABLE" if row["league_shortcut"] != "la1" else "UNRESOLVED")
            ),
            "model_feature_status": str(row["model_feature_status"]),
            "model_feature_score_json": _json(row["model_feature_score"]),
            "model_feature_half_time_score_json": _json(
                row["model_feature_half_time_score"]
            ),
            "model_feature_correction_json": _json(row["model_feature_correction"]),
            "model_feature_quality_flags_json": _json(
                row["model_feature_quality_flags"]
            ),
            "source_url": str(row["source_url"]),
            "retrieved_at_utc": str(row["retrieved_at_utc"]),
            "parser_version": "openligadb-model-feature-overlay-1",
            "source_record_id": str(row["source_record_id"]),
        }
        record["record_hash"] = _record_hash(record)
        output.append(record)
    return output
