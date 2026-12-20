from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from openfooty import cli

from openfooty.research_source_registry import (
    CoverageRecord,
    QualificationRecord,
    ResearchRequest,
    ResearchSourceRegistryError,
    discover_candidate_source,
    load_coverage,
    load_gaps,
    load_independence,
    load_qualifications,
    load_source_registry,
    plan_research,
    select_research_sources,
    validate_registry,
)

ROOT = Path(__file__).resolve().parents[1]


def _validated_registry():
    registry = load_source_registry()
    validate_registry(
        registry,
        coverage=load_coverage(),
        qualifications=load_qualifications(),
        independence=load_independence(),
        gaps=load_gaps(),
    )
    return registry


def test_registry_loads_and_is_internally_consistent():
    registry = _validated_registry()
    qualifications = load_qualifications()
    independence = load_independence()
    assert len(registry) >= 50
    assert len({source.source_id for source in registry}) == len(registry)
    assert {source.source_id for source in registry} == {
        record.source_id for record in qualifications
    }
    assert {source.source_id for source in registry} == {
        record.source_id for record in independence
    }


def test_existing_evidence_sources_are_registered_first():
    config = json.loads((ROOT / "config" / "evidence_sources.json").read_text(encoding="utf-8"))
    registry = {source.source_id: source for source in load_source_registry()}
    for source in config["sources"]:
        assert source["source_id"] in registry
        assert registry[source["source_id"]].source_origin == "EXISTING"


def test_qualified_sources_are_allowlisted_and_candidates_are_not_evidence_eligible():
    for source in load_source_registry():
        if source.qualification_status == "QUALIFIED":
            assert source.evidence_eligible()
        if source.qualification_status == "CANDIDATE":
            assert not source.evidence_eligible()


def test_approved_control_only_providers_are_registered():
    registry = {source.source_id: source for source in load_source_registry()}
    for source_id in ("espn", "pitchapi", "cornerflick"):
        source = registry[source_id]
        assert source.source_origin == "EXISTING"
        assert source.qualification_status == "TESTED"
        assert not source.evidence_eligible()


def test_new_sources_remain_research_candidates():
    new_sources = [
        source for source in load_source_registry() if source.source_origin == "NEW"
    ]
    assert new_sources
    assert all(source.qualification_status == "CANDIDATE" for source in new_sources)
    assert all(not source.evidence_eligible() for source in new_sources)


def test_epl_kickoff_plan_selects_official_and_cross_check_sources():
    plan = plan_research(
        ResearchRequest("kickoff_utc", "eng-premier-league", "2026-27"),
        registry=load_source_registry(),
    )
    eligible = {source.source_id for source in plan.evidence_eligible}
    assert {"premierleague", "premierleague-official", "openfootball"} <= eligible
    assert "barcelona" not in eligible
    assert "bundesliga" not in eligible
    assert plan.status == "COVERAGE_NOT_VERIFIED"


def test_laliga_venue_plan_honours_known_gap():
    plan = plan_research(
        ResearchRequest("venue_classification", "esp-laliga", "2026-27"),
        registry=load_source_registry(),
        gaps=load_gaps(),
    )
    assert plan.status == "KNOWN_GAP_UNRESOLVED"
    assert "KNOWN_GAP:GAP-001" in plan.warnings
    assert plan.unresolved_reason == "KNOWN_SOURCE_GAP"
    assert "openstreetmap" in {source.source_id for source in plan.research_only}


def test_tactical_plan_has_no_evidence_eligible_source():
    plan = plan_research(
        ResearchRequest("tactical_profiles", "esp-laliga", "2026-27"),
        registry=load_source_registry(),
    )
    assert plan.status == "NO_EVIDENCE_ELIGIBLE_SOURCE"
    assert plan.evidence_eligible == ()
    research_only = {source.source_id for source in plan.research_only}
    assert {"coaches-voice", "spielverlagerung", "statsbomb-open-data"} <= research_only


def test_statistics_plan_honours_shared_lineage_gap():
    plan = plan_research(
        ResearchRequest("possession", "eng-premier-league", "2026-27"),
        registry=load_source_registry(),
        gaps=load_gaps(),
    )
    assert plan.status == "KNOWN_GAP_UNRESOLVED"
    assert "KNOWN_GAP:GAP-005" in plan.warnings
    assert plan.evidence_eligible == ()
    research_only = {source.source_id for source in plan.research_only}
    assert {"fbref", "sofascore", "whoscored"} <= research_only


def test_unavailable_coverage_excludes_source():
    registry = load_source_registry()
    source = next(item for item in registry if item.source_id == "premierleague")
    other = replace(source, source_id="other", independence_group="other")
    coverage = (
        CoverageRecord(
            "premierleague", "eng-premier-league", "2026-27", "kickoff",
            "kickoff_utc", "UNAVAILABLE", "", "",
        ),
    )
    selected = select_research_sources(
        ResearchRequest("kickoff_utc", "eng-premier-league", "2026-27"),
        registry=(source, other),
        coverage=coverage,
    )
    assert {item.source_id for item in selected} == {"other"}


def test_plan_requires_two_independence_groups():
    base = next(
        source for source in load_source_registry() if source.source_id == "premierleague"
    )
    first = replace(base, source_id="a", independence_group="same")
    second = replace(base, source_id="b", independence_group="same")
    coverage = (
        CoverageRecord(
            "a", "eng-premier-league", "2026-27", "kickoff",
            "kickoff_utc", "VERIFIED", "", "2026-12-20",
        ),
        CoverageRecord(
            "b", "eng-premier-league", "2026-27", "kickoff",
            "kickoff_utc", "VERIFIED", "", "2026-12-20",
        ),
    )
    plan = plan_research(
        ResearchRequest("kickoff_utc", "eng-premier-league", "2026-27"),
        registry=(first, second),
        coverage=coverage,
    )
    assert plan.status == "NEEDS_INDEPENDENT_SOURCE"
    assert "ONLY_ONE_INDEPENDENCE_GROUP" in plan.warnings


def test_plan_ready_when_verified_and_independent():
    registry = load_source_registry()
    first = next(source for source in registry if source.source_id == "premierleague")
    second = next(source for source in registry if source.source_id == "openfootball")
    coverage = (
        CoverageRecord(
            "premierleague", "eng-premier-league", "2026-27", "kickoff",
            "kickoff_utc", "VERIFIED", "", "2026-12-20",
        ),
        CoverageRecord(
            "openfootball", "eng-premier-league", "2026-27", "kickoff",
            "kickoff_utc", "VERIFIED", "", "2026-12-20",
        ),
    )
    plan = plan_research(
        ResearchRequest("kickoff_utc", "eng-premier-league", "2026-27"),
        registry=(first, second),
        coverage=coverage,
    )
    assert plan.status == "READY"


def test_discover_candidate_source_never_qualifies():
    source = discover_candidate_source(
        source_id="new-source",
        source_name="New Source",
        source_url="https://example.com/",
        source_type="MEDIA",
        supported_perimeters=["fixtures"],
        supported_metrics=["fixture_id"],
    )
    assert source.qualification_status == "CANDIDATE"
    assert source.evidence_role == "RESEARCH_ONLY"
    assert source.source_origin == "DISCOVERED"
    assert not source.evidence_eligible()
    with pytest.raises(ResearchSourceRegistryError):
        discover_candidate_source(
            source_id="Bad ID",
            source_name="Bad",
            source_url="https://example.com/",
            source_type="MEDIA",
            supported_perimeters=["fixtures"],
            supported_metrics=["fixture_id"],
        )


def test_validate_registry_rejects_qualified_non_allowlisted_source():
    base = next(
        source for source in load_source_registry() if source.source_id == "premierleague"
    )
    source = replace(
        base,
        source_id="example",
        source_url="https://example.com/",
        qualification_status="QUALIFIED",
    )
    qualification = QualificationRecord(
        "example", "QUALIFIED", ("fixtures",), ("fixture_id",), "test", "", "", "test",
    )
    with pytest.raises(ResearchSourceRegistryError):
        validate_registry((source,), qualifications=(qualification,))


def test_gap_registry_documents_laliga_venue_limitation():
    gaps = {gap.gap_id: gap for gap in load_gaps()}
    gap = gaps["GAP-001"]
    assert gap.competition_id == "esp-laliga"
    assert gap.season_id == "2026-27"
    assert gap.perimeter == "venues"
    assert gap.field_name == "venue_classification"
    assert gap.status == "OPEN"


def test_coverage_has_one_row_per_source_scope_and_perimeter():
    keys = [
        (record.source_id, record.competition_id, record.season_id, record.perimeter)
        for record in load_coverage()
    ]
    assert len(keys) == len(set(keys))


def test_registry_urls_are_https():
    registry = load_source_registry()
    assert all(source.source_url.startswith("https://") for source in registry)


def test_cli_source_plan_reports_known_laliga_gap(tmp_path, monkeypatch):
    target = tmp_path / "plan.json"
    monkeypatch.setattr(sys, "argv", [
        "openfooty", "ande-source-plan",
        "--field", "venue_classification",
        "--competition", "esp-laliga",
        "--season", "2026-27",
        "--output", str(target),
    ])
    cli.main()
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["status"] == "KNOWN_GAP_UNRESOLVED"
    assert "KNOWN_GAP:GAP-001" in payload["warnings"]
    assert payload["selected_sources"]
    assert all(
        source["source_url"].startswith("https://")
        for source in payload["selected_sources"]
    )


def test_research_policy_document_states_integrity_rules():
    text = (ROOT / "docs" / "ande" / "ANDE_RESEARCH_POLICIES.md").read_text(encoding="utf-8")
    for phrase in (
        "must never invent",
        "independence_group",
        "prediction cutoff",
        "CANDIDATE",
        "KNOWN_GAP_UNRESOLVED",
    ):
        assert phrase in text
