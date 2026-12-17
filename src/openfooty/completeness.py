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
}


def _clean(value: object) -> str:
    return str(value or "").strip()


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
) -> list[dict[str, Any]]:
    fixture_ids = {
        _clean(row.get("fixture_id")) for row in fixtures if _clean(row.get("fixture_id"))
    }
    by_fixture: dict[str, set[str]] = defaultdict(set)
    provenance_by_fixture: dict[str, int] = defaultdict(int)
    fresh_by_fixture: dict[str, int] = defaultdict(int)
    verified_by_fixture: dict[str, int] = defaultdict(int)
    for row in statistics:
        fixture_id = _clean(row.get("fixture_id"))
        if fixture_id not in fixture_ids:
            continue
        by_fixture[fixture_id].add(_clean(row.get("statistic")))
        if _clean(row.get("source_url")):
            provenance_by_fixture[fixture_id] += 1
        age = _age_days(row.get("retrieved_at_utc"), now)
        if age is not None and age <= freshness_days:
            fresh_by_fixture[fixture_id] += 1
        if _clean(row.get("record_hash")):
            verified_by_fixture[fixture_id] += 1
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
    cells: list[dict[str, Any]] = []
    for competition_id in sorted(competition_ids):
        dataset_rows = grouped.get(competition_id, {})
        for dataset in FIELD_GROUPS:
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
        ))

    provider_cells = _provider_cells(
        observations, now=now, freshness_days=freshness_days
    )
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
            "note": (
                "Completeness is measured from rows in this snapshot. It is not "
                "official verification, provider coverage or prediction readiness."
            ),
        },
        "competition_field_matrix": cells,
        "provider_observation_matrix": provider_cells,
        "gaps": gaps[:200],
    }
    payload["report_sha256"] = _sha256({
        "report_version": REPORT_VERSION,
        "current_season": current_season,
        "summary": payload["summary"],
        "competition_field_matrix": cells,
        "provider_observation_matrix": provider_cells,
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
