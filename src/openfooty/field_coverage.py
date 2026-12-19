"""Field-level coverage split: raw, verified, fresh, model-eligible.

The existing ``coverage.py`` inventory answers "does a dataset exist for this
competition?". This module answers a stricter question per field: how many
eligible records have a value, how many are backed by an explicit VERIFIED
provenance row, how many of those are fresh at the reference cutoff, and how
many are usable together with the companion fields a model requires.

A row's presence is never treated as verification. Verification requires a
``fixture_field_provenance`` row with ``provenance_status == "VERIFIED"`` for the
same fixture and field. Datasets without a verification path report
``verification_supported: False`` and zero verified coverage instead of being
silently upgraded.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore, SCHEMAS
from .prediction_data_adapter import _kickoff_utc

REPORT_VERSION = "field-coverage-v1"
CURRENT_SEASON_ALIASES = {"2026-27", "2026/27", "2026", "2627"}
DEFAULT_CUTOFF_HOURS = 168
COMPLETED_STATUSES = {"completed", "finished", "ft", "played"}
SUPPORTED_DATASETS = {
    "fixtures",
    "results",
    "team_performance",
    "match_statistics",
    "standings",
    "fixture_field_provenance",
}
UNVERIFIABLE_DATASETS = {"team_performance", "standings"}
WIDE_DATASETS = {"fixtures", "results", "team_performance", "standings"}
DEFAULT_FIELDS = (
    ("fixtures", "kickoff_date"),
    ("fixtures", "kickoff_time_local"),
    ("fixtures", "kickoff_timezone"),
    ("fixtures", "status"),
    ("results", "home_score"),
    ("results", "away_score"),
    ("results", "result_status"),
    ("team_performance", "matches_played"),
    ("team_performance", "average_goals_for"),
    ("team_performance", "average_goals_against"),
    ("team_performance", "clean_sheets"),
    ("team_performance", "failed_to_score"),
    ("team_performance", "form_last_5"),
    ("match_statistics", "corners"),
    ("match_statistics", "yellow_cards"),
    ("match_statistics", "red_cards"),
    ("standings", "points"),
)
TIME_FIELDS = ("verified_at_utc", "valid_from_utc")


def _text(value: object) -> str:
    return str(value or "").strip()


def _parse_utc(value: object) -> datetime | None:
    text = _text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _stamp(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _current(value: object, aliases: set[str]) -> bool:
    text = _text(value)
    return text in aliases or any(
        text.endswith(separator + alias)
        for alias in aliases
        for separator in (":", "/", "_")
    )


def _ratio(value: int, denominator: int) -> float:
    return round(value / denominator, 4) if denominator else 0.0


@dataclass(frozen=True)
class _Eligible:
    competition_id: str
    season_id: str
    fixture_id: str = ""
    team_id: str = ""


@dataclass
class _Context:
    fixtures_by_id: Mapping[str, Mapping[str, str]]
    results_by_fixture: Mapping[str, Mapping[str, str]]
    performance_by_team: Mapping[str, list[Mapping[str, str]]]
    statistics_by_fixture_team: Mapping[tuple[str, str], list[Mapping[str, str]]]
    standings_by_team: Mapping[tuple[str, str], list[Mapping[str, str]]]
    provenance_by_fixture: Mapping[str, list[Mapping[str, str]]]
    reference: datetime
    cutoff_hours: int


def _present(dataset: str, field: str, row: _Eligible, context: _Context) -> bool:
    if dataset == "fixtures":
        return bool(_text(context.fixtures_by_id.get(row.fixture_id, {}).get(field)))
    if dataset == "results":
        return bool(_text(context.results_by_fixture.get(row.fixture_id, {}).get(field)))
    if dataset == "team_performance":
        return any(
            _text(item.get(field))
            for item in context.performance_by_team.get(row.team_id, [])
        )
    if dataset == "match_statistics":
        return any(
            _text(item.get("statistic")) == field and _text(item.get("value"))
            for item in context.statistics_by_fixture_team.get(
                (row.fixture_id, row.team_id), []
            )
        )
    if dataset == "standings":
        return any(
            _text(item.get(field))
            for item in context.standings_by_team.get(
                (row.competition_id, row.team_id), []
            )
        )
    if dataset == "fixture_field_provenance":
        return any(
            _text(item.get("field_name")) == field
            for item in context.provenance_by_fixture.get(row.fixture_id, [])
        )
    return False


def _verified(
    dataset: str, field: str, row: _Eligible, context: _Context
) -> tuple[bool, datetime | None]:
    if dataset in UNVERIFIABLE_DATASETS:
        return False, None
    stamps: list[datetime] = []
    for item in context.provenance_by_fixture.get(row.fixture_id, []):
        if _text(item.get("field_name")) != field:
            continue
        if _text(item.get("provenance_status")).upper() != "VERIFIED":
            continue
        for name in TIME_FIELDS:
            stamp = _parse_utc(item.get(name))
            if stamp is not None:
                stamps.append(stamp)
                break
    if not stamps:
        return False, None
    return True, max(stamps)


def _fresh(
    stamp: datetime | None, context: _Context
) -> bool:
    if stamp is None:
        return False
    lower = context.reference - timedelta(hours=context.cutoff_hours)
    return lower <= stamp <= context.reference


def _assess(
    dataset: str, field: str, row: _Eligible, context: _Context
) -> tuple[bool, bool, bool]:
    if not _present(dataset, field, row, context):
        return False, False, False
    verified, stamp = _verified(dataset, field, row, context)
    if not verified:
        return True, False, False
    return True, True, _fresh(stamp, context)


def _status_is_completed(value: object) -> bool:
    return _text(value).casefold() in COMPLETED_STATUSES


def _kickoff(fixture: Mapping[str, str]) -> datetime | None:
    text, reason = _kickoff_utc(dict(fixture))
    if reason:
        return None
    return _parse_utc(text)


def _load_context(
    store: CsvStore,
    *,
    current_season: str,
    reference: datetime,
    cutoff_hours: int,
) -> tuple[dict[str, list[_Eligible]], _Context]:
    aliases = set(CURRENT_SEASON_ALIASES) | {current_season}
    season_ids = {
        _text(row.get("season_id"))
        for row in store.read("seasons")
        if _text(row.get("season_id"))
        and (
            _current(row.get("season_name"), aliases)
            or _current(row.get("season_id"), aliases)
        )
    }
    fixtures = [
        row
        for row in store.read("fixtures")
        if _text(row.get("season_id")) in season_ids
        or _current(row.get("season_id"), aliases)
    ]
    fixtures_by_id = {_text(row.get("fixture_id")): row for row in fixtures}
    fixture_ids = set(fixtures_by_id)
    results_by_fixture = {
        _text(row.get("fixture_id")): row
        for row in store.read("results")
        if _text(row.get("fixture_id")) in fixture_ids
    }
    performance_by_team: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    for row in store.read("team_performance"):
        team_id = _text(row.get("team_id"))
        if team_id:
            performance_by_team[team_id].append(row)
    statistics_by_fixture_team: dict[tuple[str, str], list[Mapping[str, str]]] = defaultdict(list)
    for row in store.read("match_statistics"):
        fixture_id = _text(row.get("fixture_id"))
        if fixture_id in fixture_ids:
            statistics_by_fixture_team[(fixture_id, _text(row.get("team_id")))].append(row)
    standings_by_team: dict[tuple[str, str], list[Mapping[str, str]]] = defaultdict(list)
    for row in store.read("standings"):
        standings_by_team[(_text(row.get("competition_id")), _text(row.get("team_id")))].append(row)
    provenance_by_fixture: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    for row in store.read("fixture_field_provenance"):
        fixture_id = _text(row.get("fixture_id"))
        if fixture_id in fixture_ids:
            provenance_by_fixture[fixture_id].append(row)

    eligible: dict[str, list[_Eligible]] = {
        "fixtures": [],
        "results": [],
        "team_performance": [],
        "match_statistics": [],
        "standings": [],
        "fixture_field_provenance": [],
    }
    teams_seen: set[tuple[str, str, str]] = set()
    for fixture in fixtures:
        fixture_id = _text(fixture.get("fixture_id"))
        competition_id = _text(fixture.get("competition_id")) or "unknown"
        season_id = _text(fixture.get("season_id"))
        item = _Eligible(competition_id, season_id, fixture_id)
        eligible["fixtures"].append(item)
        eligible["fixture_field_provenance"].append(item)
        for team_id in (
            _text(fixture.get("home_team_id")),
            _text(fixture.get("away_team_id")),
        ):
            if team_id:
                key = (competition_id, season_id, team_id)
                if key not in teams_seen:
                    teams_seen.add(key)
                    eligible["team_performance"].append(
                        _Eligible(competition_id, season_id, team_id=team_id)
                    )
                    eligible["standings"].append(
                        _Eligible(competition_id, season_id, team_id=team_id)
                    )
        kickoff = _kickoff(fixture)
        completed = _status_is_completed(fixture.get("status"))
        if completed and (kickoff is None or kickoff <= reference):
            eligible["results"].append(item)
            for team_id in (
                _text(fixture.get("home_team_id")),
                _text(fixture.get("away_team_id")),
            ):
                if team_id:
                    eligible["match_statistics"].append(
                        _Eligible(competition_id, season_id, fixture_id, team_id)
                    )

    context = _Context(
        fixtures_by_id=fixtures_by_id,
        results_by_fixture=results_by_fixture,
        performance_by_team=performance_by_team,
        statistics_by_fixture_team=statistics_by_fixture_team,
        standings_by_team=standings_by_team,
        provenance_by_fixture=provenance_by_fixture,
        reference=reference,
        cutoff_hours=cutoff_hours,
    )
    return eligible, context

def _field_rows(
    dataset: str,
    field: str,
    eligible: list[_Eligible],
    context: _Context,
    *,
    required: tuple[str, ...],
) -> list[dict[str, Any]]:
    counts: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"eligible": 0, "raw": 0, "verified": 0, "fresh": 0, "model_eligible": 0}
    )
    for item in eligible:
        bucket = counts[(item.competition_id, item.season_id)]
        bucket["eligible"] += 1
        raw, verified, fresh = _assess(dataset, field, item, context)
        bucket["raw"] += int(raw)
        bucket["verified"] += int(verified)
        bucket["fresh"] += int(fresh)
        if fresh and all(
            _assess(dataset, other, item, context)[2] for other in required
        ):
            bucket["model_eligible"] += 1
    rows = []
    for (competition_id, season_id), values in sorted(counts.items()):
        rows.append(
            {
                "dataset": dataset,
                "field": field,
                "competition_id": competition_id,
                "season_id": season_id,
                "supported": True,
                "verification_supported": dataset not in UNVERIFIABLE_DATASETS,
                "eligible": values["eligible"],
                "raw": values["raw"],
                "verified": values["verified"],
                "fresh": values["fresh"],
                "model_eligible": values["model_eligible"],
                "coverage": {
                    name: _ratio(values[name], values["eligible"])
                    for name in ("raw", "verified", "fresh", "model_eligible")
                },
            }
        )
    return rows


def _unsupported_row(dataset: str, field: str, note: str) -> dict[str, Any]:
    return {
        "dataset": dataset,
        "field": field,
        "competition_id": None,
        "season_id": None,
        "supported": False,
        "verification_supported": False,
        "eligible": 0,
        "raw": 0,
        "verified": 0,
        "fresh": 0,
        "model_eligible": 0,
        "coverage": {name: 0.0 for name in ("raw", "verified", "fresh", "model_eligible")},
        "note": note,
    }


def build_field_coverage_report(
    store: CsvStore,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
    cutoff_hours: int = DEFAULT_CUTOFF_HOURS,
    fields: Iterable[tuple[str, str]] | None = None,
    required_fields: Mapping[str, Iterable[str]] | None = None,
    as_of_utc: str | None = None,
) -> dict[str, Any]:
    """Report raw/verified/fresh/model-eligible coverage per field and competition."""
    now = _parse_utc(generated_at_utc) or datetime.now(timezone.utc)
    reference = _parse_utc(as_of_utc) or now
    eligible, context = _load_context(
        store,
        current_season=current_season,
        reference=reference,
        cutoff_hours=cutoff_hours,
    )
    required = {
        dataset: tuple(dict.fromkeys(values))
        for dataset, values in (required_fields or {}).items()
    }
    rows: list[dict[str, Any]] = []
    for dataset, field in fields or DEFAULT_FIELDS:
        if dataset not in SUPPORTED_DATASETS:
            rows.append(
                _unsupported_row(dataset, field, "dataset has no field-level coverage adapter")
            )
            continue
        if (
            dataset in WIDE_DATASETS
            and dataset in SCHEMAS
            and field not in SCHEMAS[dataset]
        ):
            rows.append(
                _unsupported_row(dataset, field, "field is not in the dataset schema")
            )
            continue
        rows.extend(
            _field_rows(
                dataset,
                field,
                eligible.get(dataset, []),
                context,
                required=required.get(dataset, ()),
            )
        )

    by_dataset: dict[str, dict[str, Any]] = {}
    for row in rows:
        bucket = by_dataset.setdefault(
            row["dataset"],
            {
                "fields": 0,
                "eligible": 0,
                "raw": 0,
                "verified": 0,
                "fresh": 0,
                "model_eligible": 0,
            },
        )
        bucket["fields"] += 1
        for name in ("eligible", "raw", "verified", "fresh", "model_eligible"):
            bucket[name] += row[name]
    for bucket in by_dataset.values():
        bucket["coverage"] = {
            name: _ratio(bucket[name], bucket["eligible"])
            for name in ("raw", "verified", "fresh", "model_eligible")
        }

    return {
        "report_version": REPORT_VERSION,
        "generated_at_utc": _stamp(now),
        "current_season": current_season,
        "cutoff_hours": cutoff_hours,
        "as_of_utc": _stamp(reference),
        "fields": rows,
        "summary": {
            "field_rows": len(rows),
            "unsupported_field_rows": sum(1 for row in rows if not row["supported"]),
            "by_dataset": by_dataset,
            "important_limit": (
                "VERIFIED requires an explicit VERIFIED fixture_field_provenance row. "
                "team_performance and standings have no verification path and report "
                "zero verified coverage rather than treating row presence as proof."
            ),
        },
    }
