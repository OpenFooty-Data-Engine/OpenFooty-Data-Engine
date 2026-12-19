"""Per-market prediction readiness (ANDE gap G2).

Each prediction market declares the fields it needs. This module evaluates every
canonical fixture against those declarations and reports, per market, which
mandatory inputs are present, which are missing, how much history exists before
the market's cutoff, and whether optional inputs are available.

It wraps ``prediction_readiness.assess_fixture_readiness`` and never replaces
its tiers. It never fills a missing value, never treats an estimate as a fact,
and never declares a non-implemented market ready.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator, SchemaError

from ..csv_store import CsvStore
from ..prediction_readiness import (
    CURRENT_SEASON_ALIASES,
    DEFAULT_FRESHNESS_HOURS,
    assess_fixture_readiness,
)

CONTRACT_NAME = "openfooty-ande-market-requirements"
CONTRACT_VERSION = "1.0.0"
REPORT_VERSION = "ande-market-readiness-v1"
DEFAULT_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "ande"
    / "contracts"
    / "ande_market_requirements.v1.schema.json"
)
SUPPORTED_DATASETS = {
    "fixtures",
    "results",
    "team_performance",
    "match_statistics",
    "fixture_field_provenance",
}
STATUS_VALUES = ("CORE_READY", "ENHANCED_READY", "FULL_READY", "NOT_READY")
SEASON_ALIASES = set(CURRENT_SEASON_ALIASES)


class MarketContractError(ValueError):
    """The market requirements contract is missing, malformed or inconsistent."""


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


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _current(value: object, aliases: set[str]) -> bool:
    text = _text(value)
    return text in aliases or any(
        text.endswith(separator + alias)
        for alias in aliases
        for separator in (":", "/", "_")
    )


def _non_negative_int(value: object, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise MarketContractError(f"{context} must be a non-negative integer")
    return value


def _read_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise MarketContractError(f"{label} is unreadable: {path}") from None
    except json.JSONDecodeError as exc:
        raise MarketContractError(f"{label} is not valid JSON: {path}: {exc.msg}") from None


@dataclass(frozen=True)
class RequirementField:
    dataset: str
    field: str
    min_coverage: float | None = None
    freshness_hours: int | None = None

    @property
    def key(self) -> str:
        return f"{self.dataset}.{self.field}"


@dataclass(frozen=True)
class MarketRequirement:
    market_id: str
    label: str
    implementation_status: str
    source_of_truth: str
    mandatory_fields: tuple[RequirementField, ...]
    optional_fields: tuple[RequirementField, ...]
    min_history_matches: int
    prediction_cutoff_hours: int
    evidence_requirement: str
    notes: str = ""


@dataclass(frozen=True)
class MarketRequirements:
    contract: str
    contract_version: str
    markets: tuple[MarketRequirement, ...]

    def by_id(self) -> dict[str, MarketRequirement]:
        return {market.market_id: market for market in self.markets}


def _build_field(raw: object, context: str) -> RequirementField:
    if not isinstance(raw, Mapping):
        raise MarketContractError(f"{context} must be an object")
    dataset = _text(raw.get("dataset"))
    field = _text(raw.get("field"))
    if not dataset or not field:
        raise MarketContractError(f"{context} requires dataset and field")
    coverage = raw.get("min_coverage")
    if coverage is not None:
        if isinstance(coverage, bool) or not isinstance(coverage, (int, float)):
            raise MarketContractError(f"{context}.min_coverage must be a number")
        coverage = float(coverage)
        if not 0.0 <= coverage <= 1.0:
            raise MarketContractError(f"{context}.min_coverage must be between 0 and 1")
    freshness = raw.get("freshness_hours")
    if freshness is not None:
        freshness = _non_negative_int(freshness, f"{context}.freshness_hours")
    return RequirementField(
        dataset=dataset,
        field=field,
        min_coverage=coverage,
        freshness_hours=freshness,
    )


def _build_market(raw: object, context: str) -> MarketRequirement:
    if not isinstance(raw, Mapping):
        raise MarketContractError(f"{context} must be an object")
    market_id = _text(raw.get("market_id"))
    if not market_id:
        raise MarketContractError(f"{context}.market_id is required")
    status = _text(raw.get("implementation_status"))
    if status not in {"IMPLEMENTED", "NOT_IMPLEMENTED", "UNRESOLVED"}:
        raise MarketContractError(f"{context}.implementation_status is invalid")
    for attribute in ("label", "source_of_truth", "evidence_requirement"):
        if not _text(raw.get(attribute)):
            raise MarketContractError(f"{context}.{attribute} is required")
    mandatory_raw = raw.get("mandatory_fields")
    optional_raw = raw.get("optional_fields")
    if not isinstance(mandatory_raw, list) or not isinstance(optional_raw, list):
        raise MarketContractError(f"{context} must declare mandatory_fields and optional_fields arrays")
    mandatory = tuple(
        _build_field(item, f"{context}.mandatory_fields[{position}]")
        for position, item in enumerate(mandatory_raw)
    )
    optional = tuple(
        _build_field(item, f"{context}.optional_fields[{position}]")
        for position, item in enumerate(optional_raw)
    )
    keys = [item.key for item in mandatory + optional]
    if len(keys) != len(set(keys)):
        raise MarketContractError(f"{context} declares the same field twice")
    return MarketRequirement(
        market_id=market_id,
        label=_text(raw.get("label")),
        implementation_status=status,
        source_of_truth=_text(raw.get("source_of_truth")),
        mandatory_fields=mandatory,
        optional_fields=optional,
        min_history_matches=_non_negative_int(
            raw.get("min_history_matches"), f"{context}.min_history_matches"
        ),
        prediction_cutoff_hours=_non_negative_int(
            raw.get("prediction_cutoff_hours"), f"{context}.prediction_cutoff_hours"
        ),
        evidence_requirement=_text(raw.get("evidence_requirement")),
        notes=_text(raw.get("notes")),
    )


def load_market_requirements(
    path: str | Path,
    *,
    schema_path: str | Path | None = None,
) -> MarketRequirements:
    """Load a per-market requirements contract and validate it fail-closed."""
    payload = _read_json(Path(path), "market requirements")
    if not isinstance(payload, Mapping):
        raise MarketContractError("market requirements root must be an object")
    if schema_path is not None:
        schema_source = Path(schema_path)
        if not schema_source.exists():
            raise MarketContractError(f"schema is unreadable: {schema_source}")
    else:
        schema_source = DEFAULT_SCHEMA_PATH
    if schema_source.exists():
        schema = _read_json(schema_source, "market requirements schema")
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as exc:
            raise MarketContractError(
                f"market requirements schema is invalid: {exc.message}"
            ) from None
        errors = sorted(
            Draft202012Validator(schema).iter_errors(payload),
            key=lambda error: tuple(str(part) for part in error.absolute_path),
        )
        if errors:
            first = errors[0]
            location = ".".join(str(part) for part in first.absolute_path) or "<root>"
            raise MarketContractError(f"{location}: {first.message}")
    if _text(payload.get("contract")) != CONTRACT_NAME:
        raise MarketContractError(f"contract must be {CONTRACT_NAME}")
    if _text(payload.get("contract_version")) != CONTRACT_VERSION:
        raise MarketContractError(f"contract_version must be {CONTRACT_VERSION}")
    raw_markets = payload.get("markets")
    if not isinstance(raw_markets, list) or not raw_markets:
        raise MarketContractError("markets must be a non-empty array")
    markets: list[MarketRequirement] = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_markets):
        market = _build_market(raw, f"markets[{index}]")
        if market.market_id in seen:
            raise MarketContractError(f"duplicate market_id: {market.market_id}")
        seen.add(market.market_id)
        markets.append(market)
    return MarketRequirements(
        contract=CONTRACT_NAME,
        contract_version=CONTRACT_VERSION,
        markets=tuple(markets),
    )


def _newest(rows: list[Mapping[str, str]]) -> Mapping[str, str] | None:
    if not rows:
        return None
    return max(rows, key=lambda row: _text(row.get("retrieved_at_utc")))


class _FieldResolver:
    def __init__(
        self,
        fixture: Mapping[str, str],
        *,
        results_by_fixture: Mapping[str, Mapping[str, str]],
        performance_by_team: Mapping[str, list[Mapping[str, str]]],
        statistics_by_fixture: Mapping[str, list[Mapping[str, str]]],
        provenance_by_fixture: Mapping[str, list[Mapping[str, str]]],
    ) -> None:
        self.fixture = fixture
        self.fixture_id = _text(fixture.get("fixture_id"))
        self.team_ids = (_text(fixture.get("home_team_id")), _text(fixture.get("away_team_id")))
        self.results_by_fixture = results_by_fixture
        self.performance_by_team = performance_by_team
        self.statistics_by_fixture = statistics_by_fixture
        self.provenance_by_fixture = provenance_by_fixture

    def resolve(
        self, requirement: RequirementField
    ) -> tuple[float, list[Mapping[str, str]], str | None]:
        """Return (coverage over required sides, supporting rows, unsupported dataset)."""
        dataset = requirement.dataset
        if dataset == "fixtures":
            present = 1.0 if _text(self.fixture.get(requirement.field)) else 0.0
            return present, [self.fixture], None
        if dataset == "results":
            row = self.results_by_fixture.get(self.fixture_id) or {}
            present = 1.0 if _text(row.get(requirement.field)) else 0.0
            return present, [row] if row else [], None
        if dataset == "team_performance":
            present = 0
            rows: list[Mapping[str, str]] = []
            for team_id in self.team_ids:
                matching = [
                    row
                    for row in self.performance_by_team.get(team_id, [])
                    if _text(row.get(requirement.field))
                ]
                newest = _newest(matching)
                if newest is not None:
                    present += 1
                    rows.append(newest)
            return present / 2.0, rows, None
        if dataset == "match_statistics":
            fixture_rows = self.statistics_by_fixture.get(self.fixture_id, [])
            present = 0
            rows = []
            for team_id in self.team_ids:
                matching = [
                    row
                    for row in fixture_rows
                    if _text(row.get("team_id")) == team_id
                    and _text(row.get("statistic")) == requirement.field
                    and _text(row.get("value"))
                ]
                newest = _newest(matching)
                if newest is not None:
                    present += 1
                    rows.append(newest)
            return present / 2.0, rows, None
        if dataset == "fixture_field_provenance":
            matching = [
                row
                for row in self.provenance_by_fixture.get(self.fixture_id, [])
                if _text(row.get("field_name")) == requirement.field
                and _text(row.get("provenance_status")).upper() == "VERIFIED"
            ]
            newest = _newest(matching)
            return (1.0 if newest is not None else 0.0), ([newest] if newest else []), None
        return 0.0, [], dataset


def _freshness_blockers(
    requirement: RequirementField,
    rows: list[Mapping[str, str]],
    now: datetime,
) -> list[str]:
    if not requirement.freshness_hours:
        return []
    stamps: list[datetime] = []
    for row in rows:
        stamp = (
            _parse_utc(row.get("retrieved_at_utc"))
            or _parse_utc(row.get("verified_at_utc"))
            or _parse_utc(row.get("observed_at_utc"))
        )
        if stamp is None:
            return [f"FRESHNESS_UNVERIFIED:{requirement.key}"]
        stamps.append(stamp)
    if not stamps:
        return [f"FRESHNESS_UNVERIFIED:{requirement.key}"]
    if any((now - stamp).total_seconds() > requirement.freshness_hours * 3600 for stamp in stamps):
        return [f"FRESHNESS_EXCEEDED:{requirement.key}"]
    return []


def _history_count(rows: list[Mapping[str, str]], cutoff: datetime | None) -> int:
    count = 0
    for row in rows:
        kickoff = _parse_utc(row.get("kickoff_utc"))
        if cutoff is not None and kickoff is not None and kickoff >= cutoff:
            continue
        if _text(row.get("result_status")) or (
            _text(row.get("home_score")) and _text(row.get("away_score"))
        ):
            count += 1
    return count


def evaluate_market_readiness(
    fixture: Mapping[str, str],
    market: MarketRequirement,
    *,
    tier_assessment: Mapping[str, Any],
    results_by_fixture: Mapping[str, Mapping[str, str]] | None = None,
    performance_by_team: Mapping[str, list[Mapping[str, str]]] | None = None,
    historical_matches_by_team: Mapping[str, list[Mapping[str, str]]] | None = None,
    statistics_by_fixture: Mapping[str, list[Mapping[str, str]]] | None = None,
    provenance_by_fixture: Mapping[str, list[Mapping[str, str]]] | None = None,
    now_utc: str | datetime | None = None,
) -> dict[str, Any]:
    """Evaluate one fixture against one market without filling any value."""
    now = _parse_utc(now_utc) if not isinstance(now_utc, datetime) else now_utc
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    resolver = _FieldResolver(
        fixture,
        results_by_fixture=results_by_fixture or {},
        performance_by_team=performance_by_team or {},
        statistics_by_fixture=statistics_by_fixture or {},
        provenance_by_fixture=provenance_by_fixture or {},
    )
    blockers: list[str] = []
    if market.implementation_status == "NOT_IMPLEMENTED":
        blockers.append("MARKET_NOT_IMPLEMENTED")
    elif market.implementation_status == "UNRESOLVED":
        blockers.append("MARKET_REQUIREMENTS_UNRESOLVED")

    kickoff = _parse_utc((tier_assessment.get("evidence") or {}).get("kickoff_utc"))
    cutoff: datetime | None = None
    if kickoff is None:
        blockers.append("CUTOFF_UNRESOLVED")
    else:
        cutoff = kickoff - timedelta(hours=market.prediction_cutoff_hours)

    def assess(items: tuple[RequirementField, ...], *, mandatory: bool):
        present: list[str] = []
        missing: list[str] = []
        for requirement in items:
            coverage, rows, unsupported = resolver.resolve(requirement)
            if unsupported is not None:
                missing.append(requirement.key)
                if mandatory:
                    blockers.append(f"MANDATORY_DATASET_UNSUPPORTED:{unsupported}")
                continue
            if coverage <= 0:
                missing.append(requirement.key)
                if mandatory:
                    blockers.append(f"MANDATORY_FIELD_MISSING:{requirement.key}")
                continue
            if requirement.min_coverage is not None and coverage < requirement.min_coverage:
                missing.append(requirement.key)
                if mandatory:
                    blockers.append(
                        f"MANDATORY_COVERAGE_BELOW_MINIMUM:{requirement.key}:{coverage:g}"
                    )
                continue
            present.append(requirement.key)
            if mandatory:
                blockers.extend(_freshness_blockers(requirement, rows, now))
        return present, missing

    mandatory_present, mandatory_missing = assess(market.mandatory_fields, mandatory=True)
    optional_present, optional_missing = assess(market.optional_fields, mandatory=False)

    history_matches: int | None = None
    if historical_matches_by_team is not None:
        home_history = _history_count(
            historical_matches_by_team.get(resolver.team_ids[0], []), cutoff
        )
        away_history = _history_count(
            historical_matches_by_team.get(resolver.team_ids[1], []), cutoff
        )
        history_matches = min(home_history, away_history)
        if market.min_history_matches > 0 and history_matches < market.min_history_matches:
            blockers.append(f"HISTORY_BELOW_MINIMUM:{history_matches}/{market.min_history_matches}")
    elif market.min_history_matches > 0:
        blockers.append("HISTORY_UNVERIFIED")

    if not tier_assessment.get("outcome_prediction_ready"):
        blockers.append("FIXTURE_TIER_NOT_OUTCOME_READY")

    deduped = list(dict.fromkeys(blockers))
    if deduped:
        status = "NOT_READY"
    elif not market.optional_fields:
        status = "CORE_READY"
    elif optional_missing:
        status = "ENHANCED_READY" if optional_present else "CORE_READY"
    else:
        status = "FULL_READY"

    return {
        "fixture_id": resolver.fixture_id,
        "competition_id": _text(fixture.get("competition_id")),
        "season_id": _text(fixture.get("season_id")),
        "market_id": market.market_id,
        "label": market.label,
        "implementation_status": market.implementation_status,
        "status": status,
        "mandatory_present": mandatory_present,
        "mandatory_missing": mandatory_missing,
        "optional_present": optional_present,
        "optional_missing": optional_missing,
        "history_matches": history_matches,
        "min_history_matches": market.min_history_matches,
        "cutoff_utc": _stamp(cutoff) if cutoff is not None else None,
        "blockers": deduped,
        "tier_blockers": list(tier_assessment.get("blockers") or []),
        "fixture_readiness_level": tier_assessment.get("readiness_level"),
        "evidence_requirement": market.evidence_requirement,
        "source_of_truth": market.source_of_truth,
    }


def _group_by_fixture(
    rows: list[dict[str, str]], fixture_ids: set[str]
) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        fixture_id = _text(row.get("fixture_id"))
        if fixture_id in fixture_ids:
            grouped[fixture_id].append(row)
    return grouped


def build_market_readiness_report(
    store: CsvStore,
    requirements: MarketRequirements,
    *,
    current_season: str = "2026-27",
    generated_at_utc: str | None = None,
    freshness_hours: int = DEFAULT_FRESHNESS_HOURS,
) -> dict[str, Any]:
    """Assess every current-season fixture against every declared market."""
    now = _parse_utc(generated_at_utc) or datetime.now(timezone.utc)
    aliases = set(SEASON_ALIASES) | {current_season}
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
    fixture_ids = {_text(row.get("fixture_id")) for row in fixtures}
    results_by_fixture = {
        _text(row.get("fixture_id")): row
        for row in store.read("results")
        if _text(row.get("fixture_id")) in fixture_ids
    }
    team_ids = {
        _text(row.get("team_id"))
        for row in store.read("teams")
        if _text(row.get("team_id"))
    }
    performance_by_team: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    for row in store.read("team_performance"):
        team_id = _text(row.get("team_id"))
        if team_id:
            performance_by_team[team_id].append(row)
    statistics_by_fixture = _group_by_fixture(store.read("match_statistics"), fixture_ids)
    provenance_by_fixture = _group_by_fixture(
        store.read("fixture_field_provenance"), fixture_ids
    )
    fixture_by_id = {_text(row.get("fixture_id")): row for row in store.read("fixtures")}
    historical_matches_by_team: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    for result in store.read("results"):
        fixture = fixture_by_id.get(_text(result.get("fixture_id")))
        if fixture is None:
            continue
        match = {**fixture, **result}
        for team_id in (
            _text(fixture.get("home_team_id")),
            _text(fixture.get("away_team_id")),
        ):
            if team_id:
                historical_matches_by_team[team_id].append(match)

    assessments: list[dict[str, Any]] = []
    for fixture in fixtures:
        for market in requirements.markets:
            tier = assess_fixture_readiness(
                fixture,
                results_by_fixture=results_by_fixture,
                team_ids=team_ids,
                performance_by_team=performance_by_team,
                historical_matches_by_team=historical_matches_by_team,
                now_utc=now,
                freshness_hours=freshness_hours,
                min_historical_matches=market.min_history_matches,
            )
            assessments.append(
                evaluate_market_readiness(
                    fixture,
                    market,
                    tier_assessment=tier,
                    results_by_fixture=results_by_fixture,
                    performance_by_team=performance_by_team,
                    historical_matches_by_team=historical_matches_by_team,
                    statistics_by_fixture=statistics_by_fixture,
                    provenance_by_fixture=provenance_by_fixture,
                    now_utc=now,
                )
            )

    by_market: dict[str, dict[str, Any]] = {}
    for market in requirements.markets:
        rows = [
            assessment
            for assessment in assessments
            if assessment["market_id"] == market.market_id
        ]
        status_counts = Counter(row["status"] for row in rows)
        blocker_counts = Counter(
            blocker for row in rows for blocker in row["blockers"]
        )
        by_market[market.market_id] = {
            "label": market.label,
            "implementation_status": market.implementation_status,
            "fixtures": len(rows),
            "ready": sum(1 for row in rows if row["status"] != "NOT_READY"),
            "blocked": sum(1 for row in rows if row["status"] == "NOT_READY"),
            "by_status": {
                status: status_counts.get(status, 0) for status in STATUS_VALUES
            },
            "blockers": dict(sorted(blocker_counts.items())),
        }
    status_counts = Counter(row["status"] for row in assessments)
    return {
        "report_version": REPORT_VERSION,
        "contract": requirements.contract,
        "contract_version": requirements.contract_version,
        "generated_at_utc": _stamp(now),
        "current_season": current_season,
        "markets": [market.market_id for market in requirements.markets],
        "assessments": assessments,
        "summary": {
            "fixtures": len(fixtures),
            "markets": len(requirements.markets),
            "assessments": len(assessments),
            "ready": sum(1 for row in assessments if row["status"] != "NOT_READY"),
            "blocked": sum(1 for row in assessments if row["status"] == "NOT_READY"),
            "by_status": {
                status: status_counts.get(status, 0) for status in STATUS_VALUES
            },
            "by_market": by_market,
        },
    }
