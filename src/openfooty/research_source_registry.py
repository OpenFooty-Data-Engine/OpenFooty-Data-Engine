"""ANDE research source registry and multi-source research planning.

The registry is a catalogue, not a qualification bypass. A source may be
selected for research while remaining ineligible as CSV evidence until it is
QUALIFIED, allowlisted and not an aggregator. The planner never qualifies a
source, writes canonical data or promotes its own findings.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

from .completion_evidence import is_aggregator_host, is_allowlisted_host

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY_PATH = ROOT / "docs" / "ande" / "ANDE_SOURCE_REGISTRY.csv"
DEFAULT_COVERAGE_PATH = ROOT / "docs" / "ande" / "ANDE_SOURCE_COVERAGE.csv"
DEFAULT_QUALIFICATION_PATH = ROOT / "docs" / "ande" / "ANDE_SOURCE_QUALIFICATION.csv"
DEFAULT_INDEPENDENCE_PATH = ROOT / "docs" / "ande" / "ANDE_SOURCE_INDEPENDENCE.csv"
DEFAULT_GAPS_PATH = ROOT / "docs" / "ande" / "ANDE_SOURCE_GAPS.csv"

REGISTRY_VERSION = "ande-source-registry-v1"

SOURCE_TYPES = frozenset({
    "OFFICIAL", "COMPETITION", "CLUB", "FEDERATION", "DATASET",
    "STATISTICAL", "MEDIA", "SPECIALIST", "GEOGRAPHIC",
})
QUALIFICATION_STATUSES = frozenset({
    "CANDIDATE", "TESTED", "QUALIFIED", "RESTRICTED", "UNAVAILABLE",
})
EVIDENCE_ROLES = frozenset({"PRIMARY", "CORROBORATING", "RESEARCH_ONLY"})
COVERAGE_STATUSES = frozenset({"VERIFIED", "PARTIAL", "NOT_ASSESSED", "UNAVAILABLE"})
INDEPENDENCE_STATUSES = frozenset({
    "INDEPENDENT", "ASSUMED_INDEPENDENT", "UNKNOWN",
    "PROBABLE_SHARED_UPSTREAM", "CONFIRMED_SHARED_UPSTREAM",
})
ACCESS_METHODS = frozenset({"WEBSITE", "DOWNLOADABLE_DATASET", "API", "MANUAL_RESEARCH"})
COST_STATUSES = frozenset({"FREE", "FREEMIUM", "PAID", "UNKNOWN"})
GAP_STATUSES = frozenset({"OPEN", "RESOLVED", "DEFERRED"})
EVIDENCE_STANDARDS = frozenset({"PRIMARY_OR_INDEPENDENT", "SINGLE_CREDIBLE", "RESEARCH_ONLY"})

REGISTRY_COLUMNS = (
    "source_id", "source_name", "source_url", "source_type",
    "supported_perimeters", "supported_metrics", "competition_coverage",
    "season_coverage", "historical_coverage", "access_method", "cost_status",
    "last_checked_at", "qualification_status", "known_limitations",
    "independence_group", "evidence_role", "source_origin",
)
COVERAGE_COLUMNS = (
    "source_id", "competition_id", "season_id", "perimeter", "metric",
    "coverage_status", "coverage_notes", "last_checked_at",
)
QUALIFICATION_COLUMNS = (
    "source_id", "qualification_status", "qualified_perimeters",
    "qualified_metrics", "decision_reason", "limitations", "qualified_at",
    "reviewer",
)
INDEPENDENCE_COLUMNS = (
    "source_id", "independence_group", "independence_status", "upstream_source",
    "relationship", "notes", "last_checked_at",
)
GAPS_COLUMNS = (
    "gap_id", "competition_id", "season_id", "perimeter", "field_name",
    "reason", "impact", "status", "next_action", "last_updated",
)

_SOURCE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,80}$")
_FIELD_PERIMETERS = {
    "kickoff_utc": "kickoff",
    "kickoff_time_local": "kickoff",
    "kickoff_timezone": "kickoff",
    "venue": "venues",
    "venue_id": "venues",
    "venue_name": "venues",
    "venue_classification": "venues",
    "venue_owner_team_id": "venues",
    "is_neutral_venue": "venues",
    "home_score": "results",
    "away_score": "results",
    "half_time_home_score": "results",
    "half_time_away_score": "results",
    "result_status": "results",
    "status": "status",
    "round": "round",
    "possession": "statistics",
    "shots": "statistics",
    "shots_on_target": "statistics",
    "passes": "statistics",
    "pass_accuracy": "statistics",
    "tackles": "statistics",
    "interceptions": "statistics",
    "clearances": "statistics",
    "saves": "statistics",
    "corners": "statistics",
    "yellow_cards": "statistics",
    "red_cards": "statistics",
    "fouls": "statistics",
    "goals": "statistics",
    "assists": "statistics",
    "minutes_played": "players",
    "player_id": "players",
    "formation": "tactics",
    "tactical_profiles": "tactics",
    "playing_style": "tactics",
    "availability_status": "availability",
    "injury_status": "availability",
    "lineup": "lineups",
    "starting_xi": "lineups",
    "weather": "weather",
    "weather_context": "weather",
    "timezone": "timezones",
    "coordinates": "geography",
    "address": "geography",
    "team_strength": "team_strength",
    "elo": "team_strength",
    "referee": "referee",
    "standings_position": "standings",
    "points": "standings",
    "goal_difference": "standings",
}
_OPEN_SCOPES = frozenset({"ALL", "MULTIPLE", "VARIES", "SELECTED"})
_ROLE_ORDER = {"PRIMARY": 0, "CORROBORATING": 1, "RESEARCH_ONLY": 2}
_STATUS_ORDER = {
    "QUALIFIED": 0, "TESTED": 1, "CANDIDATE": 2, "RESTRICTED": 3, "UNAVAILABLE": 4,
}
_TYPE_ORDER = {
    "COMPETITION": 0, "OFFICIAL": 0, "CLUB": 0, "FEDERATION": 0,
    "DATASET": 1, "STATISTICAL": 2, "SPECIALIST": 3, "MEDIA": 4, "GEOGRAPHIC": 5,
}


class ResearchSourceRegistryError(ValueError):
    """The research source registry is malformed or internally inconsistent."""


@dataclass(frozen=True)
class ResearchSource:
    source_id: str
    source_name: str
    source_url: str
    source_type: str
    supported_perimeters: tuple[str, ...]
    supported_metrics: tuple[str, ...]
    competition_coverage: tuple[str, ...]
    season_coverage: tuple[str, ...]
    historical_coverage: str
    access_method: str
    cost_status: str
    last_checked_at: str
    qualification_status: str
    known_limitations: str
    independence_group: str
    evidence_role: str
    source_origin: str

    def supports(self, perimeter: str) -> bool:
        return "ALL" in self.supported_perimeters or perimeter in self.supported_perimeters

    def covers_competition(self, competition_id: str) -> bool:
        if not self.competition_coverage:
            return True
        if any(scope in _OPEN_SCOPES for scope in self.competition_coverage):
            return True
        return competition_id in self.competition_coverage

    def evidence_eligible(self) -> bool:
        return (
            self.qualification_status == "QUALIFIED"
            and self.evidence_role in {"PRIMARY", "CORROBORATING"}
            and is_allowlisted_host(self.source_url)
            and not is_aggregator_host(self.source_url)
        )


@dataclass(frozen=True)
class CoverageRecord:
    source_id: str
    competition_id: str
    season_id: str
    perimeter: str
    metric: str
    coverage_status: str
    coverage_notes: str
    last_checked_at: str


@dataclass(frozen=True)
class QualificationRecord:
    source_id: str
    qualification_status: str
    qualified_perimeters: tuple[str, ...]
    qualified_metrics: tuple[str, ...]
    decision_reason: str
    limitations: str
    qualified_at: str
    reviewer: str


@dataclass(frozen=True)
class IndependenceRecord:
    source_id: str
    independence_group: str
    independence_status: str
    upstream_source: str
    relationship: str
    notes: str
    last_checked_at: str


@dataclass(frozen=True)
class SourceGap:
    gap_id: str
    competition_id: str
    season_id: str
    perimeter: str
    field_name: str
    reason: str
    impact: str
    status: str
    next_action: str
    last_updated: str


@dataclass(frozen=True)
class ResearchRequest:
    field_name: str
    competition_id: str
    season_id: str
    perimeter: str = ""
    entity_key: str = ""
    evidence_standard: str = "PRIMARY_OR_INDEPENDENT"
    prediction_cutoff: str = ""

    def resolved_perimeter(self) -> str:
        return self.perimeter or _FIELD_PERIMETERS.get(self.field_name, "fixtures")


@dataclass(frozen=True)
class ResearchPlan:
    request: ResearchRequest
    status: str
    selected: tuple[ResearchSource, ...]
    evidence_eligible: tuple[ResearchSource, ...]
    research_only: tuple[ResearchSource, ...]
    independence_groups: tuple[str, ...]
    warnings: tuple[str, ...]
    unresolved_reason: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "registry_version": REGISTRY_VERSION,
            "request": {
                "field_name": self.request.field_name,
                "entity_key": self.request.entity_key,
                "competition_id": self.request.competition_id,
                "season_id": self.request.season_id,
                "perimeter": self.request.resolved_perimeter(),
                "evidence_standard": self.request.evidence_standard,
                "prediction_cutoff": self.request.prediction_cutoff,
            },
            "status": self.status,
            "selected": [source.source_id for source in self.selected],
            "selected_sources": [
                {
                    "source_id": source.source_id,
                    "source_name": source.source_name,
                    "source_url": source.source_url,
                    "source_type": source.source_type,
                    "qualification_status": source.qualification_status,
                    "evidence_role": source.evidence_role,
                    "independence_group": source.independence_group,
                    "evidence_eligible": source.evidence_eligible(),
                }
                for source in self.selected
            ],
            "evidence_eligible": [source.source_id for source in self.evidence_eligible],
            "research_only": [source.source_id for source in self.research_only],
            "independence_groups": list(self.independence_groups),
            "warnings": list(self.warnings),
            "unresolved_reason": self.unresolved_reason,
        }


def _clean(value: object) -> str:
    return str(value or "").strip()


def _split(value: object) -> tuple[str, ...]:
    return tuple(part.strip() for part in _clean(value).split(";") if part.strip())


def _read_rows(path: str | Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    target = Path(path)
    if not target.is_file():
        raise ResearchSourceRegistryError(f"missing registry file: {target}")
    with target.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ResearchSourceRegistryError(f"missing header: {target}")
        missing = [column for column in columns if column not in reader.fieldnames]
        if missing:
            raise ResearchSourceRegistryError(
                f"{target.name} is missing columns: {', '.join(missing)}"
            )
        return [dict(row) for row in reader if any(_clean(value) for value in row.values())]


def _https_url(value: object, field_name: str) -> str:
    text = _clean(value)
    parsed = urlparse(text)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ResearchSourceRegistryError(f"{field_name} must be an absolute HTTPS URL")
    return text


def _enum(value: object, allowed: frozenset[str], field_name: str) -> str:
    text = _clean(value).upper()
    if text not in allowed:
        raise ResearchSourceRegistryError(f"invalid {field_name}: {value}")
    return text


def _optional_date(value: object, field_name: str) -> str:
    text = _clean(value)
    if not text:
        return ""
    try:
        date.fromisoformat(text)
    except ValueError as exc:
        raise ResearchSourceRegistryError(f"{field_name} must be YYYY-MM-DD") from exc
    return text


def load_source_registry(path: str | Path | None = None) -> tuple[ResearchSource, ...]:
    rows = _read_rows(path or DEFAULT_REGISTRY_PATH, REGISTRY_COLUMNS)
    sources: list[ResearchSource] = []
    seen: set[str] = set()
    for row in rows:
        source_id = _clean(row.get("source_id"))
        if not _SOURCE_ID.fullmatch(source_id):
            raise ResearchSourceRegistryError(f"invalid source_id: {source_id}")
        if source_id in seen:
            raise ResearchSourceRegistryError(f"duplicate source_id: {source_id}")
        seen.add(source_id)
        perimeters = _split(row.get("supported_perimeters"))
        metrics = _split(row.get("supported_metrics"))
        if not perimeters or not metrics:
            raise ResearchSourceRegistryError(
                f"supported_perimeters and supported_metrics are required for {source_id}"
            )
        source = ResearchSource(
            source_id=source_id,
            source_name=_clean(row.get("source_name")) or source_id,
            source_url=_https_url(row.get("source_url"), f"source_url for {source_id}"),
            source_type=_enum(row.get("source_type"), SOURCE_TYPES, f"source_type for {source_id}"),
            supported_perimeters=perimeters,
            supported_metrics=metrics,
            competition_coverage=_split(row.get("competition_coverage")),
            season_coverage=_split(row.get("season_coverage")),
            historical_coverage=_clean(row.get("historical_coverage")),
            access_method=_enum(row.get("access_method"), ACCESS_METHODS, f"access_method for {source_id}"),
            cost_status=_enum(row.get("cost_status"), COST_STATUSES, f"cost_status for {source_id}"),
            last_checked_at=_optional_date(row.get("last_checked_at"), f"last_checked_at for {source_id}"),
            qualification_status=_enum(
                row.get("qualification_status"), QUALIFICATION_STATUSES,
                f"qualification_status for {source_id}",
            ),
            known_limitations=_clean(row.get("known_limitations")),
            independence_group=_clean(row.get("independence_group")) or source_id,
            evidence_role=_enum(row.get("evidence_role"), EVIDENCE_ROLES, f"evidence_role for {source_id}"),
            source_origin=_enum(
                row.get("source_origin"), frozenset({"EXISTING", "NEW", "DISCOVERED"}),
                f"source_origin for {source_id}",
            ),
        )
        sources.append(source)
    return tuple(sorted(sources, key=lambda item: item.source_id))


def load_coverage(path: str | Path | None = None) -> tuple[CoverageRecord, ...]:
    rows = _read_rows(path or DEFAULT_COVERAGE_PATH, COVERAGE_COLUMNS)
    records = []
    for row in rows:
        records.append(CoverageRecord(
            source_id=_clean(row.get("source_id")),
            competition_id=_clean(row.get("competition_id")),
            season_id=_clean(row.get("season_id")),
            perimeter=_clean(row.get("perimeter")),
            metric=_clean(row.get("metric")),
            coverage_status=_enum(
                row.get("coverage_status"), COVERAGE_STATUSES, "coverage_status",
            ),
            coverage_notes=_clean(row.get("coverage_notes")),
            last_checked_at=_optional_date(row.get("last_checked_at"), "coverage last_checked_at"),
        ))
    return tuple(records)


def load_qualifications(path: str | Path | None = None) -> tuple[QualificationRecord, ...]:
    rows = _read_rows(path or DEFAULT_QUALIFICATION_PATH, QUALIFICATION_COLUMNS)
    records = []
    for row in rows:
        records.append(QualificationRecord(
            source_id=_clean(row.get("source_id")),
            qualification_status=_enum(
                row.get("qualification_status"), QUALIFICATION_STATUSES, "qualification_status",
            ),
            qualified_perimeters=_split(row.get("qualified_perimeters")),
            qualified_metrics=_split(row.get("qualified_metrics")),
            decision_reason=_clean(row.get("decision_reason")),
            limitations=_clean(row.get("limitations")),
            qualified_at=_optional_date(row.get("qualified_at"), "qualified_at"),
            reviewer=_clean(row.get("reviewer")),
        ))
    return tuple(records)


def load_independence(path: str | Path | None = None) -> tuple[IndependenceRecord, ...]:
    rows = _read_rows(path or DEFAULT_INDEPENDENCE_PATH, INDEPENDENCE_COLUMNS)
    records = []
    for row in rows:
        records.append(IndependenceRecord(
            source_id=_clean(row.get("source_id")),
            independence_group=_clean(row.get("independence_group")),
            independence_status=_enum(
                row.get("independence_status"), INDEPENDENCE_STATUSES, "independence_status",
            ),
            upstream_source=_clean(row.get("upstream_source")),
            relationship=_clean(row.get("relationship")),
            notes=_clean(row.get("notes")),
            last_checked_at=_optional_date(row.get("last_checked_at"), "independence last_checked_at"),
        ))
    return tuple(records)


def load_gaps(path: str | Path | None = None) -> tuple[SourceGap, ...]:
    rows = _read_rows(path or DEFAULT_GAPS_PATH, GAPS_COLUMNS)
    records = []
    for row in rows:
        records.append(SourceGap(
            gap_id=_clean(row.get("gap_id")),
            competition_id=_clean(row.get("competition_id")),
            season_id=_clean(row.get("season_id")),
            perimeter=_clean(row.get("perimeter")),
            field_name=_clean(row.get("field_name")),
            reason=_clean(row.get("reason")),
            impact=_clean(row.get("impact")),
            status=_enum(row.get("status"), GAP_STATUSES, "gap status"),
            next_action=_clean(row.get("next_action")),
            last_updated=_optional_date(row.get("last_updated"), "gap last_updated"),
        ))
    return tuple(records)


def validate_registry(
    registry: Iterable[ResearchSource],
    *,
    coverage: Iterable[CoverageRecord] = (),
    qualifications: Iterable[QualificationRecord] = (),
    independence: Iterable[IndependenceRecord] = (),
    gaps: Iterable[SourceGap] = (),
) -> None:
    sources = {source.source_id: source for source in registry}
    if not sources:
        raise ResearchSourceRegistryError("registry is empty")

    for record in coverage:
        if record.source_id not in sources:
            raise ResearchSourceRegistryError(f"coverage references unknown source: {record.source_id}")
        if not record.competition_id or not record.season_id or not record.perimeter:
            raise ResearchSourceRegistryError(f"coverage row is incomplete for {record.source_id}")
        source = sources[record.source_id]
        if record.perimeter not in source.supported_perimeters and "ALL" not in source.supported_perimeters:
            raise ResearchSourceRegistryError(
                f"coverage perimeter is not supported by {record.source_id}: {record.perimeter}"
            )

    qualification_ids: set[str] = set()
    for record in qualifications:
        if record.source_id not in sources:
            raise ResearchSourceRegistryError(
                f"qualification references unknown source: {record.source_id}"
            )
        if record.source_id in qualification_ids:
            raise ResearchSourceRegistryError(f"duplicate qualification: {record.source_id}")
        qualification_ids.add(record.source_id)
        source = sources[record.source_id]
        if record.qualification_status != source.qualification_status:
            raise ResearchSourceRegistryError(
                f"qualification status mismatch for {record.source_id}"
            )
        if record.qualification_status == "QUALIFIED" and not source.evidence_eligible():
            raise ResearchSourceRegistryError(
                f"QUALIFIED source is not evidence-eligible: {record.source_id}"
            )

    independence_ids: set[str] = set()
    for record in independence:
        if record.source_id not in sources:
            raise ResearchSourceRegistryError(
                f"independence references unknown source: {record.source_id}"
            )
        if record.source_id in independence_ids:
            raise ResearchSourceRegistryError(f"duplicate independence: {record.source_id}")
        independence_ids.add(record.source_id)
        if record.independence_group != sources[record.source_id].independence_group:
            raise ResearchSourceRegistryError(
                f"independence group mismatch for {record.source_id}"
            )

    for gap in gaps:
        if not gap.gap_id or not gap.field_name or not gap.perimeter:
            raise ResearchSourceRegistryError("gap row is incomplete")


def _coverage_status(
    source_id: str,
    competition_id: str,
    season_id: str,
    perimeter: str,
    coverage: Iterable[CoverageRecord],
) -> str:
    specific = None
    general = None
    for record in coverage:
        if record.source_id != source_id or record.perimeter != perimeter:
            continue
        if record.competition_id == competition_id and record.season_id == season_id:
            specific = record.coverage_status
        elif record.competition_id == "ALL" and record.season_id == "ALL":
            general = record.coverage_status
    return specific or general or "NOT_ASSESSED"


def select_research_sources(
    request: ResearchRequest,
    *,
    registry: Iterable[ResearchSource] | None = None,
    coverage: Iterable[CoverageRecord] = (),
) -> tuple[ResearchSource, ...]:
    perimeter = request.resolved_perimeter()
    coverage = tuple(coverage)
    candidates = []
    for source in registry if registry is not None else load_source_registry():
        if not source.supports(perimeter) or not source.covers_competition(request.competition_id):
            continue
        status = _coverage_status(
            source.source_id, request.competition_id, request.season_id, perimeter, coverage,
        )
        if status == "UNAVAILABLE":
            continue
        candidates.append(source)
    return tuple(sorted(candidates, key=lambda source: (
        _ROLE_ORDER.get(source.evidence_role, 9),
        _STATUS_ORDER.get(source.qualification_status, 9),
        _TYPE_ORDER.get(source.source_type, 9),
        source.source_id,
    )))


def _matching_gaps(
    request: ResearchRequest,
    gaps: Iterable[SourceGap],
) -> tuple[SourceGap, ...]:
    perimeter = request.resolved_perimeter()
    matches = []
    for gap in gaps:
        if gap.status != "OPEN":
            continue
        if gap.perimeter not in {perimeter, "ALL"}:
            continue
        if gap.competition_id not in {request.competition_id, "ALL"}:
            continue
        if gap.season_id not in {request.season_id, "ALL"}:
            continue
        if gap.field_name not in {request.field_name, "ALL"}:
            continue
        matches.append(gap)
    return tuple(matches)


def plan_research(
    request: ResearchRequest,
    *,
    registry: Iterable[ResearchSource] | None = None,
    coverage: Iterable[CoverageRecord] = (),
    gaps: Iterable[SourceGap] = (),
) -> ResearchPlan:
    if request.evidence_standard not in EVIDENCE_STANDARDS:
        raise ResearchSourceRegistryError(f"invalid evidence_standard: {request.evidence_standard}")
    selected = select_research_sources(request, registry=registry, coverage=coverage)
    eligible = tuple(source for source in selected if source.evidence_eligible())
    research_only = tuple(source for source in selected if not source.evidence_eligible())
    groups = tuple(dict.fromkeys(source.independence_group for source in eligible))
    warnings: list[str] = []

    if not selected:
        return ResearchPlan(
            request, "NO_SOURCE_REGISTERED", (), (), (), (),
            ("NO_REGISTERED_SOURCE_FOR_PERIMETER",), "NO_REGISTERED_SOURCE_FOR_PERIMETER",
        )

    known_gaps = _matching_gaps(request, gaps)
    if known_gaps:
        warnings.extend(f"KNOWN_GAP:{gap.gap_id}" for gap in known_gaps)
        return ResearchPlan(
            request, "KNOWN_GAP_UNRESOLVED", selected, eligible, research_only, groups,
            tuple(warnings), "KNOWN_SOURCE_GAP",
        )

    if request.evidence_standard == "RESEARCH_ONLY":
        return ResearchPlan(
            request, "RESEARCH_ONLY", selected, eligible, research_only, groups, (),
        )

    if not eligible:
        return ResearchPlan(
            request, "NO_EVIDENCE_ELIGIBLE_SOURCE", selected, eligible, research_only, groups,
            ("NO_EVIDENCE_ELIGIBLE_SOURCE",), "NO_EVIDENCE_ELIGIBLE_SOURCE",
        )

    if request.evidence_standard == "PRIMARY_OR_INDEPENDENT" and len(groups) < 2:
        warnings.append("ONLY_ONE_INDEPENDENCE_GROUP")
        return ResearchPlan(
            request, "NEEDS_INDEPENDENT_SOURCE", selected, eligible, research_only, groups,
            tuple(warnings), "ONLY_ONE_INDEPENDENCE_GROUP",
        )

    statuses = {
        _coverage_status(
            source.source_id, request.competition_id, request.season_id,
            request.resolved_perimeter(), coverage,
        )
        for source in eligible
    }
    if "VERIFIED" not in statuses:
        warnings.append(
            "COVERAGE_PARTIAL" if "PARTIAL" in statuses else "COVERAGE_NOT_ASSESSED"
        )
        return ResearchPlan(
            request, "COVERAGE_NOT_VERIFIED", selected, eligible, research_only, groups,
            tuple(warnings), "COVERAGE_NOT_VERIFIED",
        )

    return ResearchPlan(
        request, "READY", selected, eligible, research_only, groups, tuple(warnings),
    )


def discover_candidate_source(
    *,
    source_id: str,
    source_name: str,
    source_url: str,
    source_type: str,
    supported_perimeters: Iterable[str],
    supported_metrics: Iterable[str],
    competition_coverage: Iterable[str] = ("NOT_ASSESSED",),
    season_coverage: Iterable[str] = ("NOT_ASSESSED",),
    independence_group: str = "",
    known_limitations: str = "",
    evidence_role: str = "RESEARCH_ONLY",
) -> ResearchSource:
    """Return an unqualified candidate record; never writes or qualifies it."""
    if not _SOURCE_ID.fullmatch(source_id):
        raise ResearchSourceRegistryError(f"invalid source_id: {source_id}")
    perimeters = tuple(dict.fromkeys(part for part in supported_perimeters if part))
    metrics = tuple(dict.fromkeys(part for part in supported_metrics if part))
    if not perimeters or not metrics:
        raise ResearchSourceRegistryError(
            "supported_perimeters and supported_metrics are required"
        )
    return ResearchSource(
        source_id=source_id,
        source_name=source_name or source_id,
        source_url=_https_url(source_url, "source_url"),
        source_type=_enum(source_type, SOURCE_TYPES, "source_type"),
        supported_perimeters=perimeters,
        supported_metrics=metrics,
        competition_coverage=tuple(competition_coverage),
        season_coverage=tuple(season_coverage),
        historical_coverage="NOT_ASSESSED",
        access_method="MANUAL_RESEARCH",
        cost_status="UNKNOWN",
        last_checked_at="",
        qualification_status="CANDIDATE",
        known_limitations=known_limitations,
        independence_group=independence_group or source_id,
        evidence_role=_enum(evidence_role, EVIDENCE_ROLES, "evidence_role"),
        source_origin="DISCOVERED",
    )
