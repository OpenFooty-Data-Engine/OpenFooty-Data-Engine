"""Evidence-based inventory of current-season data coverage across providers."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from .csv_store import CsvStore

EXPECTED_DATASETS = (
    "teams",
    "fixtures",
    "results",
    "match_details",
    "goals",
    "goalgetters",
    "matchdays",
    "result_types",
    "standings",
    "group_standings",
    "team_performance",
    "match_statistics",
    "player_statistics",
    "lineups",
    "injuries",
    "suspensions",
)
CURRENT_SEASON_ALIASES = {"2026-27", "2026/27", "2026", "2627"}
FRESHNESS_DAYS = 21


def _is_current(value: object, aliases: set[str]) -> bool:
    text = str(value or "").strip()
    return text in aliases or any(text.endswith(separator + alias) for alias in aliases for separator in (":", "/", "_"))


def _age_days(value: str, now: datetime) -> int | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return max(0, (now - parsed.astimezone(timezone.utc)).days)
    except ValueError:
        return None


def build_current_season_coverage(
    store: CsvStore,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
    freshness_days: int = FRESHNESS_DAYS,
) -> dict[str, Any]:
    """Build competition × dataset and provider × competition × dataset inventories.

    Missing means no matching row exists in this local collection snapshot; it does
    not assert that a provider offers the dataset. Verification is never inferred
    from HTTP success, row presence, or provenance alone.
    """
    now = datetime.fromisoformat(
        (generated_at_utc or datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
    )
    aliases = set(CURRENT_SEASON_ALIASES) | {current_season}
    datasets = {
        name: store.read(name)
        for name in (
            "competitions", "seasons", "teams", "fixtures", "results",
            "standings", "team_performance", "match_statistics",
            "source_observations", "provider_match_observations",
        )
    }

    current_seasons = [
        row for row in datasets["seasons"]
        if _is_current(row.get("season_name"), aliases)
        or _is_current(row.get("season_id"), aliases)
        or row.get("is_current", "").lower() == "true"
    ]
    season_ids = {row.get("season_id", "") for row in current_seasons if row.get("season_id")}
    current_fixtures = [
        row for row in datasets["fixtures"]
        if row.get("season_id") in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    fixture_ids = {row.get("fixture_id", "") for row in current_fixtures}
    current_results = [
        row for row in datasets["results"] if row.get("fixture_id") in fixture_ids
    ]
    current_standings = [
        row for row in datasets["standings"]
        if row.get("season_id") in season_ids or _is_current(row.get("season_id"), aliases)
    ]
    current_performance = [
        row for row in datasets["team_performance"]
        if row.get("season_id") in season_ids or _is_current(row.get("season_id"), aliases)
    ]
    current_stats = [
        row for row in datasets["match_statistics"] if row.get("fixture_id") in fixture_ids
    ]

    # Build a current-season competition index from normalized records and raw shared
    # observations. Provider-native IDs/names remain visible; no identity matching occurs.
    competitions: dict[str, dict[str, str]] = {}
    for row in current_seasons:
        cid = row.get("competition_id", "")
        if cid:
            competitions.setdefault(cid, {"competition_id": cid, "competition_name": cid})
    for row in datasets["competitions"]:
        cid = row.get("competition_id", "")
        if cid and cid in competitions:
            competitions[cid]["competition_name"] = row.get("name") or cid

    observation_groups: dict[tuple[str, str, str], dict[str, str]] = defaultdict(dict)
    observation_rows: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in datasets["source_observations"]:
        key = (row.get("source_id", ""), row.get("dataset", ""), row.get("entity_key", ""))
        observation_groups[key][row.get("field_name", "")] = row.get("observed_value", "")
        observation_rows[key].append(row)

    current_observation_groups = []
    fixture_observation_fields = {
        (source_id, entity_key): fields
        for (source_id, dataset, entity_key), fields in observation_groups.items()
        if dataset == "fixtures"
    }
    for key, fields in observation_groups.items():
        source_id, dataset, entity_key = key
        fixture_fields = fixture_observation_fields.get((source_id, entity_key), {})
        season_value = (
            fields.get("season_id") or fields.get("season")
            or fixture_fields.get("season_id") or fixture_fields.get("season")
        )
        if not _is_current(season_value, aliases):
            continue
        competition_id = (
            fields.get("competition_id") or fields.get("competition_shortcut")
            or fields.get("competition_name") or fixture_fields.get("competition_id")
            or fixture_fields.get("competition_shortcut") or fixture_fields.get("competition_name")
            or "unknown"
        )
        competition_name = fields.get("competition_name") or fields.get("competition_shortcut") or competition_id
        competitions.setdefault(
            competition_id,
            {"competition_id": competition_id, "competition_name": competition_name},
        )
        current_observation_groups.append({
            "source_id": source_id,
            "dataset": dataset,
            "competition_id": competition_id,
            "entity_key": entity_key,
            "rows": observation_rows[key],
            "fields": fields,
        })

    current_provider_matches = [
        row for row in datasets["provider_match_observations"]
        if _is_current(row.get("league_season"), aliases)
    ]
    for row in current_provider_matches:
        cid = row.get("league_shortcut") or row.get("league_id") or "unknown"
        competitions.setdefault(
            cid,
            {"competition_id": cid, "competition_name": row.get("league_name") or cid},
        )

    teams_by_id = {
        row.get("team_id", ""): row for row in datasets["teams"] if row.get("team_id")
    }
    competition_team_ids: dict[str, set[str]] = defaultdict(set)
    for fixture in current_fixtures:
        cid = fixture.get("competition_id", "")
        for team_id in (fixture.get("home_team_id", ""), fixture.get("away_team_id", "")):
            if cid and team_id:
                competition_team_ids[cid].add(team_id)
    normalized_team_rows = [
        {**teams_by_id[team_id], "competition_id": cid}
        for cid, team_ids in competition_team_ids.items()
        for team_id in sorted(team_ids)
        if team_id in teams_by_id
    ]

    normalized_by_competition = {
        "teams": normalized_team_rows,
        "fixtures": current_fixtures,
        "results": current_results,
        "standings": current_standings,
        "team_performance": current_performance,
        "match_statistics": current_stats,
    }
    normalized_counts: Counter[tuple[str, str]] = Counter()
    normalized_sources: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    fixture_competitions = {
        row.get("fixture_id", ""): row.get("competition_id", "")
        for row in current_fixtures
    }
    for dataset, rows in normalized_by_competition.items():
        for row in rows:
            cid = row.get("competition_id") or fixture_competitions.get(row.get("fixture_id", ""), "")
            if not cid:
                continue
            normalized_counts[(cid, dataset)] += 1
            normalized_sources[(row.get("source_id", "unknown"), cid, dataset)].append(row)

    observation_counts: Counter[tuple[str, str, str]] = Counter()
    observation_source_rows: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for item in current_observation_groups:
        key = (item["source_id"], item["competition_id"], item["dataset"])
        observation_counts[key] += 1
        observation_source_rows[key].extend(item["rows"])

    for row in current_provider_matches:
        source_id = row.get("source_id", "openligadb")
        cid = row.get("league_shortcut") or row.get("league_id") or "unknown"
        fixture_key = (source_id, cid, "fixtures")
        result_key = (source_id, cid, "results")
        # provider_match_observations is a compatibility export. Prefer the shared
        # ledger when present so the same OpenLigaDB match is not counted twice.
        if observation_counts[fixture_key] == 0:
            observation_counts[fixture_key] += 1
            observation_source_rows[fixture_key].append(row)
        if row.get("match_results_json") not in ("", "[]", None) and observation_counts[result_key] == 0:
            observation_counts[result_key] += 1
            observation_source_rows[result_key].append(row)

    matrix = []
    for cid, comp in sorted(competitions.items()):
        for dataset in EXPECTED_DATASETS:
            count = normalized_counts[(cid, dataset)]
            # Shared provider observations are counted separately from canonical rows.
            provider_counts = sum(
                value for (source, competition, category), value in observation_counts.items()
                if competition == cid and category == dataset
            )
            source_keys = {
                source for source, competition, category in normalized_sources
                if competition == cid and category == dataset
            } | {
                source for source, competition, category in observation_source_rows
                if competition == cid and category == dataset
            }
            total = sum(
                max(
                    len(normalized_sources.get((source, cid, dataset), [])),
                    observation_counts.get((source, cid, dataset), 0),
                )
                for source in source_keys
            )
            relevant_rows = [
                row for (source, competition, category), rows in normalized_sources.items()
                if competition == cid and category == dataset for row in rows
            ] + [
                row for (source, competition, category), rows in observation_source_rows.items()
                if competition == cid and category == dataset for row in rows
            ]
            timestamps = [
                row.get("retrieved_at_utc", "") for row in relevant_rows
                if row.get("retrieved_at_utc")
            ]
            latest = max(timestamps) if timestamps else ""
            age = _age_days(latest, now)
            verification_values = {
                (row.get("result_verification_status") or row.get("verification_status") or "").lower()
                for row in relevant_rows
            }
            if total == 0:
                status = "MISSING"
            elif verification_values & {"held", "conflict", "failed", "stale"}:
                status = "HELD"
            elif "verified" in verification_values:
                status = "VERIFIED"
            elif age is None:
                status = "FRESHNESS_UNKNOWN"
            elif age > freshness_days:
                status = "STALE"
            else:
                status = "PRESENT_UNVERIFIED"
            matrix.append({
                "competition_id": cid,
                "competition_name": comp["competition_name"],
                "dataset": dataset,
                "normalized_rows": count,
                "provider_observation_rows": provider_counts,
                "total_rows": total,
                "latest_retrieved_at_utc": latest or None,
                "age_days": age,
                "status": status,
            })

    provider_inventory = []
    provider_keys = set(normalized_sources) | set(observation_source_rows)
    for source_id, cid, dataset in sorted(provider_keys):
        rows = normalized_sources.get((source_id, cid, dataset), []) + observation_source_rows.get((source_id, cid, dataset), [])
        timestamps = [row.get("retrieved_at_utc", "") for row in rows if row.get("retrieved_at_utc")]
        latest = max(timestamps) if timestamps else ""
        age = _age_days(latest, now)
        verification = sorted({
            (row.get("result_verification_status") or row.get("verification_status") or "unverified").lower()
            for row in rows
        })
        provider_inventory.append({
            "source_id": source_id,
            "competition_id": cid,
            "dataset": dataset,
            "rows": max(
                len(normalized_sources.get((source_id, cid, dataset), [])),
                observation_counts.get((source_id, cid, dataset), 0),
            ),
            "latest_retrieved_at_utc": latest or None,
            "age_days": age,
            "verification_statuses": verification or ["unverified"],
            "status": (
                "HELD" if set(verification) & {"held", "conflict", "failed"}
                else "STALE" if age is not None and age > freshness_days
                else "PRESENT_UNVERIFIED"
            ),
        })

    summary = {
        "current_season": current_season,
        "competitions_observed": len(competitions),
        "competition_dataset_cells": len(matrix),
        "present_cells": sum(item["status"] in {"PRESENT_UNVERIFIED", "VERIFIED", "FRESHNESS_UNKNOWN"} for item in matrix),
        "verified_cells": sum(item["status"] == "VERIFIED" for item in matrix),
        "held_cells": sum(item["status"] == "HELD" for item in matrix),
        "stale_cells": sum(item["status"] == "STALE" for item in matrix),
        "missing_cells": sum(item["status"] == "MISSING" for item in matrix),
        "normalized_rows": {name: len(rows) for name, rows in normalized_by_competition.items()},
        "shared_observation_rows_current_season": sum(
            len(item["rows"]) for item in current_observation_groups
        ),
        "provider_native_match_rows_current_season": len(current_provider_matches),
        "freshness_threshold_days": freshness_days,
        "important_limit": (
            "MISSING means no matching row exists in this local snapshot; it does not mean "
            "the provider offers the dataset. VERIFIED is reported only when an explicit "
            "verification field says verified."
        ),
    }
    return {
        "report_version": "1",
        "generated_at_utc": now.isoformat().replace("+00:00", "Z"),
        "summary": summary,
        "competition_dataset_matrix": matrix,
        "provider_competition_dataset_inventory": provider_inventory,
    }
