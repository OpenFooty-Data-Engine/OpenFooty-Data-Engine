"""Build model-feature observations from immutable OpenLigaDB provider rows."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .openligadb import apply_correction_overlay, normalize_match


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _record_hash(record: Mapping[str, object]) -> str:
    return hashlib.sha256(_json(dict(record)).encode("utf-8")).hexdigest()




WORLD_CUP_REFERENCE_PATH = Path(
    "data/reference/openfootball_worldcup_2026_cc0.json"
)
WORLD_CUP_SOURCE_URL = (
    "https://github.com/openfootball/worldcup.json/blob/master/2026/worldcup.json"
)
WORLD_CUP_TEAM_ALIASES = {
    "mexiko": "mexico",
    "sudafrika": "south africa",
    "sudkorea": "south korea",
    "tschechien": "czech republic",
    "kanada": "canada",
    "bosnien und herzegowina": "bosnia herzegovina",
    "katar": "qatar",
    "schweiz": "switzerland",
    "brasilien": "brazil",
    "marokko": "morocco",
    "schottland": "scotland",
    "australien": "australia",
    "turkei": "turkey",
    "deutschland": "germany",
    "elfenbeinkuste": "ivory coast",
    "niederlande": "netherlands",
    "schweden": "sweden",
    "tunesien": "tunisia",
    "belgien": "belgium",
    "agypten": "egypt",
    "neuseeland": "new zealand",
    "spanien": "spain",
    "kap verde": "cape verde",
    "saudi arabien": "saudi arabia",
    "frankreich": "france",
    "irak": "iraq",
    "norwegen": "norway",
    "argentinien": "argentina",
    "algerien": "algeria",
    "osterreich": "austria",
    "jordanien": "jordan",
    "dr kongo": "dr congo",
    "usbekistan": "uzbekistan",
    "kolumbien": "colombia",
    "kroatien": "croatia",
}


def _worldcup_team_key(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value))
    normalized = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    normalized = re.sub(r"[^a-z0-9]+", " ", normalized).strip()
    return WORLD_CUP_TEAM_ALIASES.get(normalized, normalized)


def _worldcup_score_pair(value: object) -> tuple[int, int] | None:
    if not isinstance(value, list) or len(value) != 2:
        return None
    try:
        return int(value[0]), int(value[1])
    except (TypeError, ValueError):
        return None


def _worldcup_utc_from_offset(date_value: str, time_value: str) -> tuple[str, str]:
    match = re.fullmatch(r"(\d{1,2}):(\d{2}) UTC([+-])(\d{1,2})", str(time_value).strip())
    if not match:
        raise ValueError(f"OpenFootball World Cup time has no explicit UTC offset: {time_value}")
    hour, minute, sign, offset_hours = match.groups()
    offset = int(offset_hours) * (1 if sign == "+" else -1)
    local = datetime.fromisoformat(
        f"{date_value}T{int(hour):02d}:{minute}:00"
    )
    utc = local - timedelta(hours=offset)
    return (
        utc.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
        f"UTC{sign}{offset_hours}",
    )


def _normalise_utc_timestamp(value: str) -> str:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Kickoff timestamp is not timezone-aware: {value}")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _worldcup_result_kind_map(results: list[dict]) -> dict[str, list[tuple[int, int]]]:
    by_kind: dict[str, list[tuple[int, int]]] = {}
    for item in results:
        kind = str(item.get("resultTypeKind") or "MISSING")
        score = item.get("pointsTeam1"), item.get("pointsTeam2")
        try:
            pair = int(score[0]), int(score[1])
        except (TypeError, ValueError):
            continue
        by_kind.setdefault(kind, []).append(pair)
    return by_kind


def apply_worldcup_reference_overlay(
    rows: list[dict],
    provider_rows: list[dict[str, str]],
    *,
    project_root: str | Path | None = None,
) -> dict:
    """Resolve World Cup regulation scores from the CC0 reference, preserving raw results."""
    root = (
        Path(project_root)
        if project_root is not None
        else Path(__file__).resolve().parents[2]
    )
    reference_path = root / WORLD_CUP_REFERENCE_PATH
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    if (
        reference.get("competition_id") != "wm26"
        or reference.get("season_id") != "2026"
        or reference.get("license") != "CC0-1.0"
    ):
        raise ValueError("Unsupported OpenFootball World Cup reference")
    reference_matches = reference.get("matches")
    if not isinstance(reference_matches, list):
        raise ValueError("OpenFootball World Cup reference must contain a matches array")

    reference_by_pair = {}
    for item in reference_matches:
        key = (
            _worldcup_team_key(item["home_team"]),
            _worldcup_team_key(item["away_team"]),
        )
        if key in reference_by_pair:
            raise ValueError(f"Duplicate ordered pairing in OpenFootball World Cup reference: {key}")
        reference_by_pair[key] = item

    provider_by_id = {
        str(item.get("match_id")): item
        for item in provider_rows
        if item.get("league_shortcut") == "wm26"
    }
    matched_ids = set()
    semantics_counts = Counter()
    explicit_counts = Counter()
    kickoff_exact = 0
    score_rows = 0
    unmatched_provider = []
    unmatched_reference = set(reference_by_pair)

    for row in rows:
        if row.get("league_shortcut") != "wm26":
            continue
        match_id = str(row["source_event_id"])
        provider = provider_by_id.get(match_id)
        if provider is None:
            row["model_feature_quality_flags"] = list(
                row.get("model_feature_quality_flags") or []
            ) + ["worldcup_provider_observation_missing"]
            continue
        key = (
            _worldcup_team_key(row["home_team"]),
            _worldcup_team_key(row["away_team"]),
        )
        item = reference_by_pair.get(key)
        if item is None:
            unmatched_provider.append(match_id)
            row["model_feature_quality_flags"] = list(
                row.get("model_feature_quality_flags") or []
            ) + ["worldcup_cc0_reference_pairing_not_found"]
            continue

        reference_utc, utc_offset = _worldcup_utc_from_offset(
            item["date"], item["time"]
        )
        provider_utc = _normalise_utc_timestamp(row["kickoff_utc"])
        if provider_utc != reference_utc:
            row["model_feature_quality_flags"] = list(
                row.get("model_feature_quality_flags") or []
            ) + ["worldcup_cc0_reference_kickoff_mismatch"]
            continue

        ft = _worldcup_score_pair(item.get("score", {}).get("ft"))
        ht = _worldcup_score_pair(item.get("score", {}).get("ht"))
        et = _worldcup_score_pair(item.get("score", {}).get("et"))
        penalties = _worldcup_score_pair(item.get("score", {}).get("p"))
        if ft is None or ht is None:
            row["model_feature_quality_flags"] = list(
                row.get("model_feature_quality_flags") or []
            ) + ["worldcup_cc0_reference_score_missing"]
            continue

        raw_results = json.loads(provider.get("match_results_json") or "[]")
        by_kind = _worldcup_result_kind_map(raw_results)
        et_plus_penalties = (
            (et[0] + penalties[0], et[1] + penalties[1])
            if et is not None and penalties is not None
            else None
        )

        for kind, expected in (
            ("After90Minutes", ft),
            ("AfterExtraTime", et),
            ("AfterPenalties", et_plus_penalties),
        ):
            if kind not in by_kind:
                continue
            actual = set(by_kind[kind])
            if expected is None or actual != {expected}:
                raise ValueError(
                    f"OpenLigaDB {kind} result mismatch for World Cup event {match_id}"
                )
            explicit_counts[kind] += 1

        unknown_scores = set(by_kind.get("Unknown", []))
        unknown_semantics = "NO_UNKNOWN_RESULT"
        if len(unknown_scores) > 1:
            raise ValueError(
                f"Conflicting OpenLigaDB Unknown result rows for World Cup event {match_id}"
            )
        if unknown_scores:
            unknown_score = next(iter(unknown_scores))
            if "AfterPenalties" in by_kind and et_plus_penalties == unknown_score:
                unknown_semantics = "AFTER_PENALTIES"
            elif "AfterExtraTime" in by_kind and et == unknown_score:
                unknown_semantics = "AFTER_EXTRA_TIME"
            elif unknown_score == ft:
                unknown_semantics = "REGULATION_TIME"
            elif et is not None and unknown_score == et:
                unknown_semantics = "AFTER_EXTRA_TIME"
            else:
                raise ValueError(
                    f"OpenLigaDB Unknown result cannot be reconciled for World Cup event {match_id}"
                )
            semantics_counts[unknown_semantics] += 1

        row["model_feature_status"] = "completed"
        row["model_feature_score"] = {
            "home": ft[0],
            "away": ft[1],
            "result_type": "After90Minutes",
            "result_order_id": None,
        }
        row["model_feature_half_time_score"] = {
            "home": ht[0],
            "away": ht[1],
            "result_type": "HalfTime",
            "result_order_id": None,
        }
        quality_flags = list(row.get("model_feature_quality_flags") or [])
        quality_flags.extend(
            [
                "worldcup_regulation_score_resolved_from_openfootball_cc0_reference",
                "worldcup_kickoff_utc_cross_checked_with_explicit_offset",
            ]
        )
        row["model_feature_quality_flags"] = sorted(set(quality_flags))
        row["model_feature_correction"] = {
            "correction_id": f"openfootball-wm26-2026-{item['source_match_number']}",
            "basis": (
                "CC0 World Cup reference with explicit UTC offset and distinct "
                "regulation, extra-time and penalty score fields"
            ),
            "source_id": reference["source_id"],
            "source_license": reference["license"],
            "source_urls": [reference["source_url"]],
            "source_blob_sha": reference["source_blob_sha"],
            "source_match_number": item["source_match_number"],
            "verified_at_utc": reference["retrieved_at_utc"],
            "openfootball_kickoff_utc": reference_utc,
            "openfootball_utc_offset": utc_offset,
            "regulation_score": list(ft),
            "half_time_score": list(ht),
            "extra_time_score": list(et) if et is not None else None,
            "penalty_shootout_score": list(penalties) if penalties is not None else None,
            "openligadb_result_kind_counts": {
                kind: len(scores) for kind, scores in sorted(by_kind.items())
            },
            "openligadb_unknown_result_semantics": unknown_semantics,
            "openligadb_unknown_result_scores": [
                list(score) for score in sorted(unknown_scores)
            ],
        }
        matched_ids.add(match_id)
        unmatched_reference.discard(key)
        kickoff_exact += 1
        score_rows += 1

    return {
        "reference_rows": len(reference_matches),
        "provider_worldcup_rows": len(provider_by_id),
        "matched_rows": len(matched_ids),
        "kickoff_utc_exact_matches": kickoff_exact,
        "regulation_score_rows": score_rows,
        "unmatched_provider_match_ids": sorted(unmatched_provider),
        "unmatched_reference_pairings": [
            {"home": key[0], "away": key[1]}
            for key in sorted(unmatched_reference)
        ],
        "unknown_result_semantics_counts": dict(sorted(semantics_counts.items())),
        "explicit_result_semantics_counts": dict(sorted(explicit_counts.items())),
        "raw_provider_observations_mutated": False,
    }


def summarize_worldcup_model_features(
    feature_rows: list[dict[str, str]],
    *,
    project_root: str | Path | None = None,
) -> dict:
    """Summarize World Cup rows whose regulation features were CC0-reconciled."""
    root = (
        Path(project_root)
        if project_root is not None
        else Path(__file__).resolve().parents[2]
    )
    reference = json.loads(
        (root / WORLD_CUP_REFERENCE_PATH).read_text(encoding="utf-8")
    )
    worldcup_rows = [
        row for row in feature_rows if row.get("league_shortcut") == "wm26"
    ]
    semantics = Counter()
    explicit = Counter()
    reconciled = 0
    for row in worldcup_rows:
        correction = json.loads(row.get("model_feature_correction_json") or "null")
        if not isinstance(correction, dict) or correction.get("source_id") != "openfootball":
            continue
        reconciled += 1
        semantics[correction.get("openligadb_unknown_result_semantics", "NO_UNKNOWN_RESULT")] += 1
        for kind, count in correction.get("openligadb_result_kind_counts", {}).items():
            explicit[kind] += int(count)
    return {
        "reference_rows": len(reference.get("matches", [])),
        "provider_worldcup_rows": len(worldcup_rows),
        "reference_reconciled_rows": reconciled,
        "not_reference_reconciled_rows": len(worldcup_rows) - reconciled,
        "unknown_result_semantics_counts": dict(sorted(semantics.items())),
        "explicit_result_kind_row_counts": dict(sorted(explicit.items())),
    }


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
    apply_worldcup_reference_overlay(corrected, provider_rows)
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
            "model_feature_kickoff_utc": str(row.get("model_feature_kickoff_utc") or row.get("kickoff_utc") or ""),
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
