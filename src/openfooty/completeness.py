"""Field-level completeness monitoring across canonical and provider layers.

Completeness is measured from actual rows in the current snapshot. It is not a
provider row count and it does not imply verification, promotion or prediction
readiness. Each cell reports its denominator so an empty competition is never
mistaken for complete coverage.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore

REPORT_VERSION = "field-completeness-v1"
CURRENT_SEASON_ALIASES = {"2026-27", "2026/27", "2026", "2627"}
FRESHNESS_DAYS = 21

FIELD_GROUPS: dict[str, tuple[str, ...]] = {
    "fixtures": (
        "home_team_id",
        "away_team_id",
        "kickoff_date",
        "kickoff_time_local",
        "kickoff_timezone",
        "status",
        "venue",
        "round",
    ),
    "results": (
        "home_score",
        "away_score",
        "half_time_home_score",
        "half_time_away_score",
        "result_status",
    ),
    "standings": (
        "position",
        "played",
        "points",
        "goal_difference",
        "goals_for",
        "goals_against",
    ),
    "team_performance": (
        "matches_played",
        "wins",
        "draws",
        "losses",
        "goals_for",
        "goals_against",
        "points",
    ),
    # Long-format rows are measured by _statistics_cells, not by _field_cells.
    "match_statistics": (
        "shots",
        "shots_on_target",
        "possession_percent",
        "corners",
        "fouls",
        "passes",
        "accurate_passes",
        "saves",
        "yellow_cards",
        "red_cards",
    ),
}

STATISTIC_PRIORITY = {
    "shots": 1,
    "shots_on_target": 1,
    "possession_percent": 1,
    "corners": 1,
    "fouls": 1,
    "passes": 2,
    "accurate_passes": 2,
    "saves": 2,
    "yellow_cards": 2,
    "red_cards": 2,
}


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _is_current(value: object, aliases: set[str]) -> bool:
    text = _clean(value)
    return text in aliases or any(
        text.endswith(separator + alias)
        for alias in aliases
        for separator in (":", "/", "_")
    )


def _parse_utc(value: object) -> datetime | None:
    text = _clean(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _age_days(value: object, now: datetime) -> int | None:
    parsed = _parse_utc(value)
    if parsed is None:
        return None
    return max(0, (now - parsed).days)


def _ratio(present: int, total: int) -> float:
    return round(present / total, 4) if total else 0.0


def _status(present: int, total: int) -> str:
    if total == 0:
        return "NO_DENOMINATOR"
    if present == total:
        return "COMPLETE"
    if present == 0:
        return "MISSING"
    return "PARTIAL"


def _current_rows(
    store: CsvStore, aliases: set[str]
) -> tuple[list[dict[str, str]], list[dict[str, str]], set[str]]:
    seasons = store.read("seasons")
    season_ids = {
        _clean(row.get("season_id"))
        for row in seasons
        if _clean(row.get("season_id"))
        and (
            _is_current(row.get("season_name"), aliases)
            or _is_current(row.get("season_id"), aliases)
        )
    }
    fixtures = [
        row for row in store.read("fixtures")
        if _clean(row.get("season_id")) in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    fixture_ids = {_clean(row.get("fixture_id")) for row in fixtures if _clean(row.get("fixture_id"))}
    results = [
        row for row in store.read("results")
        if _clean(row.get("fixture_id")) in fixture_ids
    ]
    return fixtures, results, season_ids


def _rows_by_competition(
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    standings: list[dict[str, str]],
    performance: list[dict[str, str]],
) -> dict[str, dict[str, list[dict[str, str]]]]:
    fixture_competition = {
        _clean(row.get("fixture_id")): _clean(row.get("competition_id"))
        for row in fixtures
    }
    grouped: dict[str, dict[str, list[dict[str, str]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in fixtures:
        grouped[_clean(row.get("competition_id")) or "unknown"]["fixtures"].append(row)
    for row in results:
        competition = fixture_competition.get(_clean(row.get("fixture_id")), "unknown")
        grouped[competition or "unknown"]["results"].append(row)
    for row in standings:
        grouped[_clean(row.get("competition_id")) or "unknown"]["standings"].append(row)
    for row in performance:
        grouped[_clean(row.get("competition_id")) or "unknown"]["team_performance"].append(row)
    return grouped


def _field_cells(
    competition_id: str,
    dataset: str,
    rows: Iterable[Mapping[str, str]],
    *,
    now: datetime,
    freshness_days: int,
) -> list[dict[str, Any]]:
    materialized = list(rows)
    cells: list[dict[str, Any]] = []
    for field_name in FIELD_GROUPS[dataset]:
        present = sum(bool(_clean(row.get(field_name))) for row in materialized)
        provenance = sum(bool(_clean(row.get("source_url"))) for row in materialized)
        fresh = sum(
            (age := _age_days(row.get("retrieved_at_utc"), now)) is not None
            and age <= freshness_days
            for row in materialized
        )
        cells.append({
            "competition_id": competition_id,
            "dataset": dataset,
            "field_name": field_name,
            "rows": len(materialized),
            "present": present,
            "missing": len(materialized) - present,
            "with_source_url": provenance,
            "fresh": fresh,
            "completeness": _ratio(present, len(materialized)),
            "status": _status(present, len(materialized)),
        })
    return cells


def _statistics_cells(
    competition_id: str,
    fixtures: Iterable[Mapping[str, str]],
    statistics: Iterable[Mapping[str, str]],
    *,
    now: datetime,
    freshness_days: int,
    approved_pairs: set[tuple[str, str]] | None = None,
    scope_status: str = "SCOPE_UNAVAILABLE",
) -> list[dict[str, Any]]:
    fixture_ids = {
        _clean(row.get("fixture_id")) for row in fixtures if _clean(row.get("fixture_id"))
    }
    by_fixture: dict[str, set[str]] = defaultdict(set)
    provenance_by_fixture: dict[str, int] = defaultdict(int)
    fresh_by_fixture: dict[str, int] = defaultdict(int)
    verified_by_fixture: dict[str, int] = defaultdict(int)
    values_by_key: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    full_match_by_metric: dict[str, int] = defaultdict(int)
    units: dict[str, str] = {}
    for row in statistics:
        fixture_id = _clean(row.get("fixture_id"))
        if fixture_id not in fixture_ids:
            continue
        statistic = _clean(row.get("statistic"))
        by_fixture[fixture_id].add(statistic)
        values_by_key[(fixture_id, _clean(row.get("team_id")), statistic)].add(
            _clean(row.get("value"))
        )
        if _clean(row.get("source_url")):
            provenance_by_fixture[fixture_id] += 1
        age = _age_days(row.get("retrieved_at_utc"), now)
        if age is not None and age <= freshness_days:
            fresh_by_fixture[fixture_id] += 1
        if _clean(row.get("record_hash")):
            verified_by_fixture[fixture_id] += 1
        if _clean(row.get("parser_version")).startswith("espn-match-statistics-v2"):
            full_match_by_metric[statistic] += 1
        if statistic and _clean(row.get("unit")):
            units.setdefault(statistic, _clean(row.get("unit")))
    statistic_names = sorted({name for names in by_fixture.values() for name in names if name})
    total = len(fixture_ids)
    covered = len(by_fixture)
    provenance = sum(1 for fixture_id in by_fixture if provenance_by_fixture[fixture_id])
    fresh = sum(1 for fixture_id in by_fixture if fresh_by_fixture[fixture_id])
    verified = sum(1 for fixture_id in by_fixture if verified_by_fixture[fixture_id])
    cells = [{
        "competition_id": competition_id,
        "dataset": "match_statistics",
        "field_name": "fixture_statistics_present",
        "rows": total,
        "present": covered,
        "missing": total - covered,
        "with_source_url": provenance,
        "fresh": fresh,
        "verified": verified,
        "completeness": _ratio(covered, total),
        "status": _status(covered, total),
    }]
    for name in statistic_names:
        present = sum(name in names for names in by_fixture.values())
        conflicts = sum(
            1 for (fixture_id, _team_id, statistic), values in values_by_key.items()
            if statistic == name and fixture_id in fixture_ids and len(values) > 1
        )
        pair = (competition_id, name)
        if approved_pairs is None:
            qualification = scope_status
        else:
            qualification = "APPROVED" if pair in approved_pairs else "NOT_APPROVED"
        cells.append({
            "competition_id": competition_id,
            "dataset": "match_statistics",
            "field_name": name,
            "rows": total,
            "present": present,
            "missing": total - present,
            "with_source_url": sum(
                1 for fixture_id, names in by_fixture.items()
                if name in names and provenance_by_fixture[fixture_id]
            ),
            "fresh": sum(
                1 for fixture_id, names in by_fixture.items()
                if name in names and fresh_by_fixture[fixture_id]
            ),
            "verified": sum(
                1 for fixture_id, names in by_fixture.items()
                if name in names and verified_by_fixture[fixture_id]
            ),
            "priority": STATISTIC_PRIORITY.get(name),
            "unit": units.get(name, ""),
            "conflict_count": conflicts,
            "full_match_confirmed": full_match_by_metric.get(name, 0),
            "full_match_confirmation": "promotion_gate",
            "qualification_status": qualification,
            "completeness": _ratio(present, total),
            "status": _status(present, total),
        })
    return cells


def _provider_cells(
    observations: Iterable[Mapping[str, str]],
    *,
    now: datetime,
    freshness_days: int,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, str, str], list[Mapping[str, str]]] = defaultdict(list)
    for row in observations:
        grouped[(
            _clean(row.get("source_id")) or "unknown",
            _clean(row.get("competition_id")) or "unknown",
            _clean(row.get("season_id")) or "unknown",
            _clean(row.get("dataset")) or "unknown",
            _clean(row.get("field_name")) or "unknown",
        )].append(row)
    cells = []
    for (source_id, competition_id, season_id, dataset, field_name), rows in sorted(grouped.items()):
        entities = {_clean(row.get("entity_key")) for row in rows if _clean(row.get("entity_key"))}
        latest = max(
            (_parse_utc(row.get("retrieved_at_utc")) for row in rows),
            default=None,
        )
        age = max(0, (now - latest).days) if latest is not None else None
        cells.append({
            "source_id": source_id,
            "competition_id": competition_id,
            "season_id": season_id,
            "dataset": dataset,
            "field_name": field_name,
            "observations": len(rows),
            "entities": len(entities),
            "latest_retrieved_at_utc": (
                latest.isoformat(timespec="seconds").replace("+00:00", "Z")
                if latest is not None else ""
            ),
            "age_days": age,
            "fresh": age is not None and age <= freshness_days,
        })
    return cells


def load_target_competition_ids(path: str | Path) -> list[str]:
    import tomllib

    payload = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return [
        _clean(item.get("competition_id"))
        for item in payload.get("competitions", [])
        if _clean(item.get("competition_id"))
    ]


def load_target_competitions(path: str | Path) -> list[dict[str, Any]]:
    import tomllib

    payload = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return [dict(item) for item in payload.get("competitions", [])]


def load_espn_qualified_competitions(
    path: str | Path = "config/espn_qualified_competitions.v1.json",
) -> list[dict[str, Any]]:
    target = Path(path)
    if not target.is_file():
        return []
    payload = json.loads(target.read_text(encoding="utf-8"))
    return [dict(item) for item in payload.get("competitions", [])]


def _statistics_scope_snapshot() -> tuple[set[tuple[str, str]] | None, str]:
    try:
        from .espn_statistics_scope import load_scope

        scope = load_scope()
    except Exception:  # noqa: BLE001 - a missing scope is reported, never guessed
        return None, "SCOPE_UNAVAILABLE"
    return {
        (_clean(pair.get("competition_id")), _clean(pair.get("metric")))
        for pair in scope.get("pairs", [])
    }, "SCOPE_EMPTY" if scope.get("is_empty") else "SCOPE_PRESENT"


def build_field_completeness(
    store: CsvStore,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
    freshness_days: int = FRESHNESS_DAYS,
    target_competitions: Iterable[str] | None = None,
    target_seasons: Iterable[str] | None = None,
) -> dict[str, Any]:
    now = _parse_utc(generated_at_utc) or datetime.now(timezone.utc)
    if target_competitions is None and Path("config/target_competitions.toml").exists():
        target_competitions = load_target_competition_ids("config/target_competitions.toml")
    aliases = set(CURRENT_SEASON_ALIASES) | {current_season}
    fixtures, results, season_ids = _current_rows(store, aliases)
    standings = [
        row for row in store.read("standings")
        if _clean(row.get("season_id")) in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    performance = [
        row for row in store.read("team_performance")
        if _clean(row.get("season_id")) in season_ids
        or _is_current(row.get("season_id"), aliases)
    ]
    statistics = store.read("match_statistics")
    observations = store.read("source_observations")

    grouped = _rows_by_competition(fixtures, results, standings, performance)
    # Provider-only competition labels are not canonical identities. They stay in
    # the provider matrix instead of creating a denominator-less competition row.
    configured_competitions = {
        _clean(row.get("competition_id"))
        for row in store.read("competitions")
        if _clean(row.get("competition_id"))
    }
    target_ids = {
        _clean(item) for item in (target_competitions or []) if _clean(item)
    }
    competition_ids = {
        competition_id
        for competition_id in set(grouped) | configured_competitions | target_ids
        if competition_id and competition_id != "unknown"
    }
    configured_seasons = {
        _clean(item) for item in (target_seasons or []) if _clean(item)
    }
    if not configured_seasons:
        configured_seasons = season_ids or {current_season}
    approved_pairs, scope_status = _statistics_scope_snapshot()
    cells: list[dict[str, Any]] = []
    for competition_id in sorted(competition_ids):
        dataset_rows = grouped.get(competition_id, {})
        for dataset in FIELD_GROUPS:
            if dataset == "match_statistics":
                continue
            cells.extend(_field_cells(
                competition_id,
                dataset,
                dataset_rows.get(dataset, []),
                now=now,
                freshness_days=freshness_days,
            ))
        cells.extend(_statistics_cells(
            competition_id,
            dataset_rows.get("fixtures", []),
            statistics,
            now=now,
            freshness_days=freshness_days,
            approved_pairs=approved_pairs,
            scope_status=scope_status,
        ))

    provider_cells = _provider_cells(
        observations, now=now, freshness_days=freshness_days
    )
    statistics_cells = [cell for cell in cells if cell["dataset"] == "match_statistics"]
    statistics_fixture_cells = [
        cell for cell in statistics_cells
        if cell["field_name"] == "fixture_statistics_present"
    ]
    all_fixture_ids = {
        _clean(row.get("fixture_id")) for row in fixtures if _clean(row.get("fixture_id"))
    }
    out_of_scope_statistics_rows = sum(
        1 for row in statistics
        if _clean(row.get("fixture_id")) not in all_fixture_ids
    )
    qualified = {
        _clean(item.get("competition_id")): item
        for item in load_espn_qualified_competitions()
    }
    target_rows = load_target_competitions("config/target_competitions.toml") if Path(
        "config/target_competitions.toml"
    ).exists() else []
    qualification_matrix = []
    for target in target_rows:
        coverage_ids = [_clean(item) for item in target.get("coverage_ids") or []]
        match = next((qualified[item] for item in coverage_ids if item in qualified), None)
        if match is None and _clean(target.get("competition_id")) in qualified:
            match = qualified[_clean(target.get("competition_id"))]
        qualification_matrix.append({
            "competition_id": _clean(target.get("competition_id")),
            "coverage_ids": coverage_ids,
            "espn_status": _clean((match or {}).get("status")) or "UNSUPPORTED_TARGET",
            "espn_slug": _clean((match or {}).get("espn_slug")),
            "evidence_refs": list((match or {}).get("evidence_refs") or []),
        })
    status_counts = Counter(cell["status"] for cell in cells)
    present = sum(cell["present"] for cell in cells)
    denominator = sum(cell["rows"] for cell in cells)
    gaps = sorted(
        (
            {
                "competition_id": cell["competition_id"],
                "dataset": cell["dataset"],
                "field_name": cell["field_name"],
                "missing": cell["missing"],
                "rows": cell["rows"],
                "completeness": cell["completeness"],
            }
            for cell in cells
            if cell["missing"] > 0
        ),
        key=lambda row: (-row["missing"], row["competition_id"], row["dataset"], row["field_name"]),
    )
    generated = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    payload = {
        "report_version": REPORT_VERSION,
        "generated_at_utc": generated,
        "current_season": current_season,
        "freshness_days": freshness_days,
        "summary": {
            "competitions": len(competition_ids),
            "target_competitions": len(target_ids) if target_ids else len(competition_ids),
            "target_seasons": sorted(configured_seasons),
            "competitions_without_fixtures": sum(
                1 for competition_id in competition_ids if not grouped.get(competition_id)
            ),
            "current_season_fixtures": len(fixtures),
            "current_season_results": len(results),
            "field_cells": len(cells),
            "complete_cells": status_counts.get("COMPLETE", 0),
            "partial_cells": status_counts.get("PARTIAL", 0),
            "missing_cells": status_counts.get("MISSING", 0),
            "no_denominator_cells": status_counts.get("NO_DENOMINATOR", 0),
            "present_fields": present,
            "measured_fields": denominator,
            "overall_completeness": _ratio(present, denominator),
            "provider_observation_cells": len(provider_cells),
            "statistics_fixture_cells": len(statistics_fixture_cells),
            "statistics_metric_cells": max(0, len(statistics_cells) - len(statistics_fixture_cells)),
            "statistics_conflict_count": sum(
                cell.get("conflict_count", 0) for cell in statistics_cells
            ),
            "statistics_full_match_confirmed_rows": sum(
                cell.get("full_match_confirmed", 0) for cell in statistics_cells
            ),
            "statistics_out_of_scope_rows": out_of_scope_statistics_rows,
            "statistics_scope_status": scope_status,
            "statistics_approved_pairs": len(approved_pairs or set()),
            "note": (
                "Completeness is measured from rows in this snapshot. It is not "
                "official verification, provider coverage or prediction readiness."
            ),
        },
        "competition_field_matrix": cells,
        "provider_observation_matrix": provider_cells,
        "espn_qualification_matrix": qualification_matrix,
        "gaps": gaps[:200],
    }
    payload["report_sha256"] = _sha256({
        "report_version": REPORT_VERSION,
        "current_season": current_season,
        "summary": payload["summary"],
        "competition_field_matrix": cells,
        "provider_observation_matrix": provider_cells,
        "espn_qualification_matrix": qualification_matrix,
    })
    return payload


def _sha256(payload: Any) -> str:
    import hashlib

    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def write_completeness_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    digest = _clean(report.get("report_sha256"))
    if len(digest) != 64:
        raise ValueError("Completeness report is missing its SHA-256 digest")
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"field_completeness_{digest[:16]}.json"
    payload = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != payload:
            raise FileExistsError(f"Refusing to overwrite a different completeness report: {path}")
        return path
    path.write_text(payload, encoding="utf-8")
    return path


def render_completeness_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Field-level completeness",
        "",
        f"- Season: `{report['current_season']}`",
        f"- Competitions: {summary['competitions']}",
        f"- Current-season fixtures: {summary['current_season_fixtures']}",
        f"- Field cells: {summary['field_cells']} "
        f"(complete {summary['complete_cells']}, partial {summary['partial_cells']}, "
        f"missing {summary['missing_cells']})",
        f"- Overall measured completeness: {summary['overall_completeness']}",
        "",
        "| Competition | Dataset | Field | Rows | Present | Missing | Fresh | Completeness |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for cell in report["competition_field_matrix"]:
        if cell["status"] == "NO_DENOMINATOR":
            continue
        lines.append(
            f"| {cell['competition_id']} | {cell['dataset']} | {cell['field_name']} | "
            f"{cell['rows']} | {cell['present']} | {cell['missing']} | {cell['fresh']} | "
            f"{cell['completeness']} |"
        )
    lines.extend(["", "No value in this report is a promotion or prediction-readiness claim.", ""])
    return "\n".join(lines)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="data/processed")
    parser.add_argument("--season", default="2026-27")
    parser.add_argument("--freshness-days", type=int, default=FRESHNESS_DAYS)
    args = parser.parse_args()
    report = build_field_completeness(
        CsvStore(args.data_dir),
        current_season=args.season,
        freshness_days=args.freshness_days,
    )
    path = write_completeness_report(report, args.output)
    path.with_suffix(".md").write_text(
        render_completeness_markdown(report), encoding="utf-8"
    )
    print(json.dumps({
        "status": "REPORT_WRITTEN",
        "report": str(path),
        "summary": report["summary"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
